from dataclasses import dataclass, field
from datetime import date, time

from django.db.models import Count, Q

from apps.academics.models import CourseOffering
from apps.enrollment.models import Enrollment

DAY_SETS = {
    'sat_mon': {'sat', 'mon'},
    'sun_tue': {'sun', 'tue'},
    'sat': {'sat'},
    'sun': {'sun'},
    'mon': {'mon'},
    'tue': {'tue'},
    'wed': {'wed'},
    'thu': {'thu'},
}

DAY_LABELS = {
    'sat': 'شنبه',
    'sun': 'یک‌شنبه',
    'mon': 'دوشنبه',
    'tue': 'سه‌شنبه',
    'wed': 'چهارشنبه',
    'thu': 'پنج‌شنبه',
}

DAY_ORDER = ['sat', 'sun', 'mon', 'tue', 'wed', 'thu']


@dataclass
class AdvisorPreferences:
    target_credits: int = 16
    preferred_days: set[str] = field(default_factory=set)
    time_slot: str = 'any'  # 'any' | 'morning' | 'afternoon'
    prioritize_prereqs: bool = True
    avoid_gaps: bool = True
    must_have_course_ids: set[int] = field(default_factory=set)
    excluded_course_ids: set[int] = field(default_factory=set)
    excluded_professor_ids: set[int] = field(default_factory=set)


def _days_of(offering) -> set[str]:
    return DAY_SETS.get(offering.days, {offering.days} if offering.days else set())


def _times_overlap(a_start, a_end, b_start, b_end) -> bool:
    if not a_start or not a_end or not b_start or not b_end:
        return False
    return a_start < b_end and b_start < a_end


def _offerings_conflict(a, b) -> bool:
    if a.course_id == b.course_id:
        return True
    if _days_of(a) & _days_of(b) and _times_overlap(a.start_time, a.end_time, b.start_time, b.end_time):
        return True
    if a.exam_date and b.exam_date and a.exam_date == b.exam_date:
        if a.exam_time is None or b.exam_time is None or a.exam_time == b.exam_time:
            return True
    return False


def _missing_prereq_ids(course, passed_course_ids: set[int]) -> set[int]:
    prereqs = getattr(course, '_prefetched_prereq_ids', None)
    if prereqs is None:
        prereqs = set(course.prerequisites.values_list('id', flat=True))
    return prereqs - passed_course_ids


def _slot_match_ratio(offering, time_slot: str) -> float:
    if time_slot == 'any' or not offering.start_time:
        return 0.6
    if time_slot == 'morning':
        return 1.0 if offering.start_time < time(12, 30) else 0.2
    if time_slot == 'afternoon':
        return 1.0 if offering.start_time >= time(12, 30) else 0.2
    return 0.6


def _estimate_gap_penalty(combo) -> float:
    by_day: dict[str, list[tuple[time, time]]] = {}
    for item in combo:
        if not item.start_time or not item.end_time:
            continue
        for d in _days_of(item):
            by_day.setdefault(d, []).append((item.start_time, item.end_time))

    penalty = 0.0
    for slots in by_day.values():
        if len(slots) < 2:
            continue
        slots.sort(key=lambda x: x[0])
        for i in range(len(slots) - 1):
            prev_end = slots[i][1]
            next_start = slots[i + 1][0]
            gap_mins = (next_start.hour * 60 + next_start.minute) - (prev_end.hour * 60 + prev_end.minute)
            if gap_mins > 90:
                penalty += min((gap_mins - 90) / 180.0, 1.0)
    return min(penalty, 1.0)


def _exam_spacing_score(all_offerings) -> tuple[float, int]:
    """امتیاز ۰ تا ۱۰ برای فاصله بین تاریخ امتحانات و تعداد جفت‌های نزدیک."""
    dates: list[date] = sorted({o.exam_date for o in all_offerings if o.exam_date})
    if len(dates) < 2:
        return 10.0, 0
    close_pairs = 0
    for i in range(len(dates) - 1):
        delta = (dates[i + 1] - dates[i]).days
        if delta <= 1:
            close_pairs += 1
    return max(0.0, 10.0 - close_pairs * 3.5), close_pairs


def _compute_prereq_depths(course_prereqs: dict[int, set[int]]) -> dict[int, int]:
    """محاسبه عمق وابستگی (تعداد دروس زنجیره‌ای که به این درس وابسته‌اند)."""
    dependents: dict[int, list[int]] = {}
    for cid, prereqs in course_prereqs.items():
        for pid in prereqs:
            dependents.setdefault(pid, []).append(cid)

    memo: dict[int, int] = {}

    def dfs(cid: int, visiting: set[int]) -> int:
        if cid in memo:
            return memo[cid]
        if cid in visiting:
            return 0
        visiting.add(cid)
        total = 0
        for child in dependents.get(cid, []):
            total += 1 + dfs(child, visiting)
        visiting.remove(cid)
        memo[cid] = total
        return total

    for cid in list(course_prereqs.keys()) + list(dependents.keys()):
        dfs(cid, set())
    return memo


def _build_mini_grid(all_offerings) -> list[dict]:
    """ساخت ماتریس کوتاه هفتگی برای نمایش سریع در کارت پیشنهاد."""
    rows = []
    for d in DAY_ORDER:
        items = []
        for o in all_offerings:
            if d in _days_of(o):
                time_txt = ''
                if o.start_time and o.end_time:
                    time_txt = f'{o.start_time.strftime("%H:%M")}-{o.end_time.strftime("%H:%M")}'
                items.append({
                    'code': o.course.code,
                    'title': o.course.title,
                    'group': o.group_number,
                    'time': time_txt,
                    'start': o.start_time or time.max,
                })
        items.sort(key=lambda x: x['start'])
        if items:
            rows.append({'day': DAY_LABELS[d], 'items': items})
    return rows


def _score_combo(
    combo,
    existing_offerings,
    prefs: AdvisorPreferences,
    existing_credits: int,
    prereq_depths: dict[int, int],
) -> tuple[int, str, dict]:
    combo_credits = sum(item.course.credits for item in combo)
    total_credits = existing_credits + combo_credits
    all_offerings = list(existing_offerings) + list(combo)

    # 1. نزدیکی به تعداد واحد هدف (۳۰)
    diff = abs(total_credits - prefs.target_credits)
    credit_pts = max(0.0, 1.0 - diff / 8.0) * 30.0

    # 2. تطابق با روزهای محبوب (۲۵)
    combo_days = set()
    for item in combo:
        combo_days |= _days_of(item)
    if prefs.preferred_days and combo_days:
        day_pts = (len(combo_days & prefs.preferred_days) / len(combo_days)) * 25.0
    else:
        day_pts = 15.0

    # 3. تطابق با بازه صبح/عصر (۱۵)
    if combo:
        slot_pts = (sum(_slot_match_ratio(item, prefs.time_slot) for item in combo) / len(combo)) * 15.0
    else:
        slot_pts = 0.0

    # 4. اولویت پیش‌نیازهای کلیدی (۱۲)
    if prefs.prioritize_prereqs and combo:
        depth_sum = sum(prereq_depths.get(item.course_id, 0) for item in combo)
        prereq_pts = min(depth_sum / 4.0, 1.0) * 12.0
    else:
        prereq_pts = 6.0

    # 5. کاهش فاصله بین کلاس‌ها (۸)
    gap_penalty = _estimate_gap_penalty(all_offerings) if prefs.avoid_gaps else 0.35
    gap_pts = (1.0 - gap_penalty) * 8.0

    # 6. فاصله امتحانات (۱۰)
    exam_pts, close_exam_pairs = _exam_spacing_score(all_offerings)

    score = int(round(min(100.0, max(0.0, credit_pts + day_pts + slot_pts + prereq_pts + gap_pts + exam_pts))))

    breakdown = {
        'credits': int(round(credit_pts)),
        'days': int(round(day_pts)),
        'slot': int(round(slot_pts)),
        'prereqs': int(round(prereq_pts)),
        'gaps': int(round(gap_pts)),
        'exams': int(round(exam_pts)),
        'close_exam_pairs': close_exam_pairs,
    }

    reasons = [f'مجموع {total_credits} واحد (هدف {prefs.target_credits})']
    if prefs.preferred_days:
        matched = [DAY_LABELS[d] for d in DAY_ORDER if d in (combo_days & prefs.preferred_days)]
        if matched:
            reasons.append(f'تطابق با {", ".join(matched)}')
    if prefs.time_slot == 'morning':
        reasons.append('اولویت صبح')
    elif prefs.time_slot == 'afternoon':
        reasons.append('اولویت عصر')
    if prefs.avoid_gaps and gap_penalty < 0.25:
        reasons.append('فاصله کلاس‌ها کمینه')
    if close_exam_pairs == 0:
        reasons.append('بدون امتحانات فشرده')
    else:
        reasons.append(f'{close_exam_pairs} جفت امتحان نزدیک')

    return score, ' • '.join(reasons), breakdown


def get_student_passed_course_ids(student) -> set[int]:
    return set(
        Enrollment.objects.filter(student=student)
        .filter(Q(status='passed') | Q(grade__gte=10))
        .values_list('offering__course_id', flat=True)
    )


def get_student_gpa_hint(student) -> tuple[float | None, int]:
    """برآورد ساده معدل کل از روی نمرات ثبت‌شده و سقف واحد پیشنهادی."""
    graded = list(
        Enrollment.objects.filter(student=student, grade__isnull=False)
        .exclude(status='dropped')
        .select_related('offering__course')
    )
    if not graded:
        return None, 20
    total_units = sum(e.offering.course.credits for e in graded)
    if total_units == 0:
        return None, 20
    gpa = sum(float(e.grade) * e.offering.course.credits for e in graded) / total_units
    if gpa < 12.0:
        return round(gpa, 2), 14
    if gpa >= 17.0:
        return round(gpa, 2), 24
    return round(gpa, 2), 20


def build_schedule_suggestions(student, term, prefs: AdvisorPreferences, max_suggestions: int = 3) -> list[dict]:
    if term is None:
        return []

    active_enrollments = list(
        Enrollment.objects.filter(student=student, offering__term=term, status='registered')
        .select_related('offering', 'offering__course')
    )
    existing_offerings = [e.offering for e in active_enrollments]
    existing_course_ids = {o.course_id for o in existing_offerings}
    existing_credits = sum(o.course.credits for o in existing_offerings)

    passed_course_ids = get_student_passed_course_ids(student)

    offerings_qs = (
        CourseOffering.objects.filter(term=term)
        .select_related('course', 'professor')
        .prefetch_related('course__prerequisites')
        .annotate(registered_count=Count('enrollments', filter=Q(enrollments__status='registered')))
    )

    course_prereqs: dict[int, set[int]] = {}
    groups_by_course: dict[int, list[CourseOffering]] = {}

    for offering in offerings_qs:
        course = offering.course
        prereq_ids = set(course.prerequisites.values_list('id', flat=True))
        course._prefetched_prereq_ids = prereq_ids
        course_prereqs[course.id] = prereq_ids

        if course.id in prefs.excluded_course_ids:
            continue
        if offering.professor_id and offering.professor_id in prefs.excluded_professor_ids:
            continue
        if course.id in existing_course_ids or course.id in passed_course_ids:
            continue
        if offering.capacity - getattr(offering, 'registered_count', 0) <= 0:
            continue
        if _missing_prereq_ids(course, passed_course_ids):
            continue
        if any(_offerings_conflict(offering, ex) for ex in existing_offerings):
            continue

        groups_by_course.setdefault(course.id, []).append(offering)

    # اگر هر کدام از دروس اجباری در گزینه‌های معتبر نباشد، سریع برگرد
    if not prefs.must_have_course_ids.issubset(set(groups_by_course.keys())):
        return []

    prereq_depths = _compute_prereq_depths(course_prereqs)

    # مرتب‌سازی دروس: ابتدا دروس اجباری (must_have)، سپس عمق پیش‌نیاز
    course_ids = sorted(
        groups_by_course.keys(),
        key=lambda cid: (
            0 if cid in prefs.must_have_course_ids else 1,
            -prereq_depths.get(cid, 0),
            groups_by_course[cid][0].course.code,
        ),
    )[:12]

    for cid in course_ids:
        groups_by_course[cid].sort(
            key=lambda o: (-_slot_match_ratio(o, prefs.time_slot), o.group_number)
        )

    needed_credits = max(0, prefs.target_credits - existing_credits)
    max_combo_credits = needed_credits + 3 if needed_credits > 0 else 6
    required_must_have = prefs.must_have_course_ids & set(course_ids)

    candidates_scored: list[tuple[int, int, str, dict, list[CourseOffering]]] = []

    def backtrack(idx: int, chosen: list[CourseOffering], chosen_courses: set[int], credits_sum: int):
        if len(candidates_scored) >= 600 and len(chosen) >= 2:
            return
        if chosen and required_must_have.issubset(chosen_courses):
            if needed_credits == 0 or credits_sum >= max(1, needed_credits - 4):
                score, reason, breakdown = _score_combo(
                    chosen, existing_offerings, prefs, existing_credits, prereq_depths
                )
                candidates_scored.append((score, existing_credits + credits_sum, reason, breakdown, list(chosen)))

        if idx >= len(course_ids):
            return

        cid = course_ids[idx]
        course_credits = groups_by_course[cid][0].course.credits
        remaining_must_have = required_must_have - chosen_courses

        # شاخه‌زنی برای درس فعلی (حفظ همه گروه‌های معتبر)
        if credits_sum + course_credits <= max_combo_credits:
            for offering in groups_by_course[cid]:
                if any(_offerings_conflict(offering, c) for c in chosen):
                    continue
                chosen.append(offering)
                chosen_courses.add(cid)
                backtrack(idx + 1, chosen, chosen_courses, credits_sum + course_credits)
                chosen_courses.remove(cid)
                chosen.pop()

        # رد کردن درس فقط اگر جزو دروس اجباری باقی‌مانده نباشد
        if cid not in remaining_must_have:
            backtrack(idx + 1, chosen, chosen_courses, credits_sum)

    backtrack(0, [], set(), 0)

    if not candidates_scored:
        return []

    candidates_scored.sort(key=lambda x: (-x[0], abs(x[1] - prefs.target_credits), -len(x[4])))

    titles = [
        'برنامه پیشنهادی اول (بهینه‌ترین)',
        'برنامه جایگزین متعادل',
        'برنامه مکمل کم‌تداخل',
    ]
    results: list[dict] = []
    seen_sets: list[set[int]] = []

    for score, total_credits, reason, breakdown, combo in candidates_scored:
        combo_ids = {o.id for o in combo}
        if any(len(combo_ids & s) / max(len(combo_ids | s), 1) > 0.8 for s in seen_sets):
            continue
        seen_sets.append(combo_ids)
        idx = len(results)
        all_plan = existing_offerings + combo
        results.append({
            'title': titles[idx] if idx < len(titles) else f'پیشنهاد {idx + 1}',
            'score': score,
            'reason': reason,
            'breakdown': breakdown,
            'offerings': combo,
            'mini_grid': _build_mini_grid(all_plan),
            'combo_credits': sum(o.course.credits for o in combo),
            'total_credits': total_credits,
        })
        if len(results) >= max_suggestions:
            break

    return results
