from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.academics.models import Course, CourseOffering, Term
from apps.accounts.models import CustomUser
from apps.enrollment.services import enroll_student_in_offering
from .engine import (
    AdvisorPreferences,
    DAY_LABELS,
    build_schedule_suggestions,
    get_student_gpa_hint,
)

VALID_DAYS = set(DAY_LABELS.keys())
VALID_SLOTS = {'any', 'morning', 'afternoon'}


def _int_set(data, key: str) -> set[int]:
    return {int(v) for v in data.getlist(key) if str(v).isdigit()}


def _parse_preferences(data, default_credits: int) -> AdvisorPreferences:
    raw_credits = (data.get('target_credits') or str(default_credits)).strip()
    try:
        target_credits = int(raw_credits)
    except ValueError:
        target_credits = default_credits
    target_credits = max(3, min(24, target_credits))

    preferred_days = {d for d in data.getlist('preferred_days') if d in VALID_DAYS}
    time_slot = data.get('time_slot') if data.get('time_slot') in VALID_SLOTS else 'any'
    submitted = 'submitted' in data
    prioritize_prereqs = bool(data.get('prioritize_prereqs')) if submitted else True
    avoid_gaps = bool(data.get('avoid_gaps')) if submitted else True

    must_have = _int_set(data, 'must_have_courses')
    excluded_courses = _int_set(data, 'excluded_courses') - must_have
    excluded_professors = _int_set(data, 'excluded_professors')

    return AdvisorPreferences(
        target_credits=target_credits,
        preferred_days=preferred_days,
        time_slot=time_slot,
        prioritize_prereqs=prioritize_prereqs,
        avoid_gaps=avoid_gaps,
        must_have_course_ids=must_have,
        excluded_course_ids=excluded_courses,
        excluded_professor_ids=excluded_professors,
    )


@login_required
def advisor_view(request):
    role = getattr(request.user, 'role', None)
    if role not in ('student', None) and not request.user.is_superuser:
        messages.error(request, 'دستیار هوشمند انتخاب واحد مخصوص دانشجویان است.')
        if role == 'registrar':
            return redirect('management:registrar_desk')
        if role == 'department_head':
            return redirect('management:department_dashboard')
        return redirect('professor:my_courses')

    active_term = Term.objects.filter(is_active=True).first()
    gpa_hint, max_credits_hint = get_student_gpa_hint(request.user)

    if request.method == 'POST' and request.POST.get('action') == 'apply':
        if not active_term:
            messages.error(request, 'ترم فعالی برای ثبت انتخاب واحد وجود ندارد.')
            return redirect('advisor:home')
        if not active_term.registration_open:
            messages.error(request, 'بازه انتخاب واحد این ترم بسته است.')
            return redirect('advisor:home')

        raw_ids = request.POST.getlist('offering_ids')
        offering_ids = list(dict.fromkeys(int(pk) for pk in raw_ids if pk.isdigit()))
        offerings = list(
            CourseOffering.objects.filter(pk__in=offering_ids, term=active_term).select_related('course')
        )

        if not offerings:
            messages.warning(request, 'درسی برای اعمال انتخاب نشد.')
            return redirect('advisor:home')

        success_count = 0
        failed_items = []
        for offering in offerings:
            ok, msg = enroll_student_in_offering(request.user, offering)
            if ok:
                success_count += 1
            else:
                failed_items.append(f'{offering.course.title}: {msg}')

        if success_count:
            messages.success(request, f'{success_count} درس از برنامه پیشنهادی با موفقیت ثبت شد.')
        for err in failed_items:
            messages.warning(request, err)

        return redirect('enrollment:schedule' if success_count else 'advisor:home')

    source = request.GET
    default_credits = min(16, max_credits_hint)
    prefs = _parse_preferences(source, default_credits)
    has_submitted = 'submitted' in source

    suggestions = []
    courses = []
    professors = []

    if active_term:
        course_ids = (
            CourseOffering.objects.filter(term=active_term)
            .values_list('course_id', flat=True)
            .distinct()
        )
        courses = list(Course.objects.filter(pk__in=course_ids).order_by('code'))
        prof_ids = (
            CourseOffering.objects.filter(term=active_term, professor__isnull=False)
            .values_list('professor_id', flat=True)
            .distinct()
        )
        professors = list(CustomUser.objects.filter(pk__in=prof_ids).order_by('last_name', 'first_name'))

        if has_submitted:
            suggestions = build_schedule_suggestions(request.user, active_term, prefs, max_suggestions=3)

    day_options = [(code, label, code in prefs.preferred_days) for code, label in DAY_LABELS.items()]

    return render(
        request,
        'advisor/advisor_home.html',
        {
            'active_term': active_term,
            'prefs': prefs,
            'gpa_hint': gpa_hint,
            'max_credits_hint': max_credits_hint,
            'day_options': day_options,
            'courses': courses,
            'professors': professors,
            'has_submitted': has_submitted,
            'suggestions': suggestions,
        },
    )
