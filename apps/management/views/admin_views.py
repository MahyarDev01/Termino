from django.db.models import Count, Q, Sum
from django.shortcuts import render

from apps.academics.models import CourseOffering, Term
from apps.enrollment.models import Enrollment
from apps.management.decorators import department_head_required
from apps.management.services import get_term_management_summary


def _fallback_term_summary(term, offerings):
    enrollments_qs = Enrollment.objects.filter(offering__term=term).exclude(status='dropped')
    total_students = enrollments_qs.values('student_id').distinct().count()
    total_registered_units = (
        enrollments_qs.aggregate(total=Sum('offering__course__credits'))['total'] or 0
    )
    return {
        'total_students': total_students,
        'total_offerings': len(offerings),
        'ungraded_offerings': sum(
            1 for item in offerings if item.registered_students > 0 and item.ungraded_students > 0
        ),
        'total_registered_units': total_registered_units,
        'no_professor_offerings': sum(1 for item in offerings if item.professor_id is None),
    }


@department_head_required
def department_dashboard_view(request):
    active_term = Term.objects.filter(is_active=True).first()

    offerings = []
    no_professor_offerings_list = []
    ungraded_offerings_list = []

    if active_term:
        offerings = list(
            CourseOffering.objects.filter(term=active_term)
            .select_related('course', 'professor')
            .annotate(
                active_students=Count(
                    'enrollments',
                    filter=~Q(enrollments__status='dropped'),
                ),
                registered_students=Count(
                    'enrollments',
                    filter=Q(enrollments__status='registered'),
                ),
                ungraded_students=Count(
                    'enrollments',
                    filter=Q(enrollments__status='registered') & Q(enrollments__grade__isnull=True),
                ),
            )
            .order_by('course__code', 'group_number')
        )
        no_professor_offerings_list = [item for item in offerings if item.professor_id is None]
        ungraded_offerings_list = [
            item for item in offerings if item.registered_students > 0 and item.ungraded_students > 0
        ]

    summary = get_term_management_summary(active_term) if active_term else {}
    if active_term and offerings and summary.get('total_offerings', 0) == 0:
        summary = _fallback_term_summary(active_term, offerings)

    return render(
        request,
        'management/department_dashboard.html',
        {
            'active_term': active_term,
            'summary': summary,
            'no_professor_offerings_list': no_professor_offerings_list,
            'ungraded_offerings_list': ungraded_offerings_list,
        },
    )
