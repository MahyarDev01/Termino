from decimal import Decimal, ROUND_HALF_UP
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from apps.enrollment.models import Enrollment


def _round_gpa(value):
    return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


@login_required
def transcript_view(request):
    role = getattr(request.user, 'role', None)
    if role not in ('student', None) and not request.user.is_superuser:
        messages.error(request, 'این بخش مخصوص دانشجویان است.')
        if role == 'registrar':
            return redirect('management:registrar_desk')
        if role == 'department_head':
            return redirect('management:department_dashboard')
        return redirect('professor:my_courses')

    enrollments = (
        Enrollment.objects.filter(student=request.user)
        .exclude(status='dropped')
        .select_related('offering', 'offering__term', 'offering__course', 'offering__professor')
        .order_by('-offering__term__code', 'offering__course__code')
    )

    terms_map = {}
    overall_weighted_sum = Decimal('0.00')
    overall_graded_units = 0
    overall_passed_units = 0
    overall_taken_units = 0

    for item in enrollments:
        term = item.offering.term
        course = item.offering.course
        credits = course.credits

        if term.id not in terms_map:
            terms_map[term.id] = {
                'term': term,
                'courses': [],
                'taken_units': 0,
                'passed_units': 0,
                'graded_units': 0,
                'weighted_sum': Decimal('0.00'),
                'gpa': None,
                'is_probation': False,
            }

        bucket = terms_map[term.id]
        bucket['courses'].append(item)
        bucket['taken_units'] += credits
        overall_taken_units += credits

        is_passed = item.status == 'passed' or (item.grade is not None and item.grade >= Decimal('10.00'))
        if is_passed:
            bucket['passed_units'] += credits
            overall_passed_units += credits

        if item.grade is not None:
            bucket['graded_units'] += credits
            bucket['weighted_sum'] += item.grade * credits
            overall_weighted_sum += item.grade * credits
            overall_graded_units += credits

    term_records = []
    for bucket in terms_map.values():
        if bucket['graded_units'] > 0:
            gpa = _round_gpa(bucket['weighted_sum'] / bucket['graded_units'])
            bucket['gpa'] = gpa
            bucket['is_probation'] = gpa < Decimal('12.00')
        term_records.append(bucket)

    overall_gpa = None
    if overall_graded_units > 0:
        overall_gpa = _round_gpa(overall_weighted_sum / overall_graded_units)

    context = {
        'term_records': term_records,
        'overall_gpa': overall_gpa,
        'overall_passed_units': overall_passed_units,
        'overall_taken_units': overall_taken_units,
    }
    return render(request, 'academics/transcript.html', context)
