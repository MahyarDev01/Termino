from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.shortcuts import render

from apps.academics.models import CourseOffering, Term
from apps.enrollment.models import Enrollment
from apps.finance.services import get_student_term_financial_summary


@login_required
def home_view(request):
    active_term = Term.objects.filter(is_active=True).first()
    is_professor = getattr(request.user, 'role', None) == 'professor'

    context = {
        'current_term': active_term.name if active_term else None,
        'is_professor': is_professor,
        'taken_units': 0,
        'financial_balance': 0,
        'professor_courses_count': 0,
        'professor_students_count': 0,
        'professor_offerings': [],
    }

    if not active_term:
        return render(request, 'dashboard/home.html', context)

    if is_professor:
        offerings = list(
            CourseOffering.objects.filter(term=active_term, professor=request.user)
            .select_related('course')
            .annotate(
                students_count=Count(
                    'enrollments',
                    filter=~Q(enrollments__status='dropped'),
                )
            )
            .order_by('course__code', 'group_number')
        )
        context['professor_offerings'] = offerings
        context['professor_courses_count'] = len(offerings)
        context['professor_students_count'] = sum(item.students_count for item in offerings)
    else:
        units_result = Enrollment.objects.filter(
            student=request.user,
            offering__term=active_term,
            status='registered',
        ).aggregate(total=Sum('offering__course__credits'))
        context['taken_units'] = units_result['total'] or 0

        finance_summary = get_student_term_financial_summary(request.user, active_term)
        context['financial_balance'] = finance_summary.get('remaining_debt', 0)

    return render(request, 'dashboard/home.html', context)
