from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from apps.academics.models import CourseOffering
from apps.enrollment.models import Enrollment
from apps.professor.decorators import professor_required
from apps.professor.services import get_offering_grade_stats, submit_offering_grades

_PERSIAN_DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def _can_manage_offering(user, offering):
    return user.is_superuser or offering.professor_id == user.id


def _fallback_stats(enrollments):
    graded = [e.grade for e in enrollments if e.grade is not None]
    passed_count = sum(
        1 for e in enrollments if e.status == 'passed' or (e.grade is not None and e.grade >= Decimal('10.00'))
    )
    failed_count = sum(
        1 for e in enrollments if e.status == 'failed' or (e.grade is not None and e.grade < Decimal('10.00'))
    )
    avg_grade = (sum(graded) / len(graded)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if graded else None
    return {
        'total_students': len(enrollments),
        'graded_count': len(graded),
        'passed_count': passed_count,
        'failed_count': failed_count,
        'average_grade': avg_grade,
    }


def _fallback_submit_grades(professor, offering, grades_dict):
    if not _can_manage_offering(professor, offering):
        return False, 'شما مجوز ثبت نمره برای این کلاس را ندارید.'

    enrollments_map = {
        e.id: e for e in Enrollment.objects.filter(offering=offering).exclude(status='dropped')
    }
    parsed_updates = []

    for raw_id, raw_grade in grades_dict.items():
        try:
            enrollment_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        enrollment = enrollments_map.get(enrollment_id)
        if not enrollment:
            continue

        cleaned = str(raw_grade).strip().translate(_PERSIAN_DIGITS).replace('٬', '').replace(',', '.')
        if cleaned == '':
            parsed_updates.append((enrollment, None, 'registered'))
            continue

        try:
            grade_val = Decimal(cleaned)
        except InvalidOperation:
            return False, f'نمره واردشده برای «{enrollment.student}» معتبر نیست.'

        if not grade_val.is_finite() or grade_val < Decimal('0') or grade_val > Decimal('20'):
            return False, 'نمره باید عددی بین ۰ تا ۲۰ باشد.'

        grade_val = grade_val.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        new_status = 'passed' if grade_val >= Decimal('10.00') else 'failed'
        parsed_updates.append((enrollment, grade_val, new_status))

    with transaction.atomic():
        for enrollment, grade_val, new_status in parsed_updates:
            enrollment.grade = grade_val
            enrollment.status = new_status
            enrollment.save(update_fields=['grade', 'status', 'updated_at'])

    return True, 'نمرات دانشجویان با موفقیت ثبت و نهایی شد.'


@professor_required
def grade_offering_view(request, offering_id):
    offering = get_object_or_404(
        CourseOffering.objects.select_related('course', 'term', 'professor'),
        pk=offering_id,
    )

    if not _can_manage_offering(request.user, offering):
        messages.error(request, 'شما مجوز دسترسی به لیست نمرات این کلاس را ندارید.')
        return redirect('professor:my_courses')

    if request.method == 'POST':
        grades_dict = {
            key.removeprefix('grade_'): value
            for key, value in request.POST.items()
            if key.startswith('grade_')
        }

        success, msg = submit_offering_grades(request.user, offering, grades_dict)
        if msg == 'منطق ثبت نمرات در حال تکمیل است.':
            success, msg = _fallback_submit_grades(request.user, offering, grades_dict)

        if success:
            messages.success(request, msg)
        else:
            messages.error(request, msg)
        return redirect('professor:grade_offering', offering_id=offering.id)

    enrollments = list(
        Enrollment.objects.filter(offering=offering)
        .exclude(status='dropped')
        .select_related('student')
        .order_by('student__student_or_staff_id', 'student__last_name', 'student__username')
    )

    stats = get_offering_grade_stats(offering)
    if enrollments and stats.get('total_students', 0) == 0:
        stats = _fallback_stats(enrollments)

    return render(
        request,
        'professor/grade_students.html',
        {
            'offering': offering,
            'enrollments': enrollments,
            'stats': stats,
        },
    )
