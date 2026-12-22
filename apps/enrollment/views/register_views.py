from django.apps import apps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.academics.models import CourseOffering, Term
from apps.enrollment.services import (
    drop_student_enrollment,
    enroll_student_in_offering,
)
from .schedule_views import jalali_date_str


def _get_enrollment_model():
    try:
        return apps.get_model('enrollment', 'Enrollment')
    except LookupError:
        return None


def _student_required_redirect(request):
    role = getattr(request.user, 'role', None)
    if role not in ('student', None) and not request.user.is_superuser:
        messages.error(request, 'این بخش مخصوص دانشجویان است.')
        if role == 'registrar':
            return redirect('management:registrar_desk')
        if role == 'department_head':
            return redirect('management:department_dashboard')
        return redirect('professor:my_courses')
    return None


@login_required
def select_courses_view(request):
    guard = _student_required_redirect(request)
    if guard:
        return guard

    active_term = Term.objects.filter(is_active=True).first()
    search_query = request.GET.get('q', '').strip()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'enroll':
            offering_id = request.POST.get('offering_id')
            offering = get_object_or_404(CourseOffering, pk=offering_id)
            success, msg = enroll_student_in_offering(request.user, offering)
            if success:
                messages.success(request, msg)
            else:
                messages.error(request, msg)

        elif action == 'drop':
            enrollment_id = request.POST.get('enrollment_id')
            success, msg = drop_student_enrollment(request.user, enrollment_id)
            if success:
                messages.success(request, msg)
            else:
                messages.error(request, msg)

        redirect_url = request.path
        if search_query:
            redirect_url = f'{redirect_url}?q={search_query}'
        return redirect(redirect_url)

    offerings = []
    student_enrollments = []
    enrolled_offering_ids = set()
    enrolled_course_ids = set()
    total_units = 0

    if active_term:
        Enrollment = _get_enrollment_model()

        if Enrollment is not None:
            student_enrollments = list(
                Enrollment.objects.filter(
                    student=request.user,
                    offering__term=active_term,
                    status='registered',
                )
                .select_related('offering', 'offering__course', 'offering__professor')
                .order_by('offering__course__code')
            )
            for en in student_enrollments:
                en.exam_date_jalali = jalali_date_str(en.offering.exam_date)

            enrolled_offering_ids = {item.offering_id for item in student_enrollments}
            enrolled_course_ids = {item.offering.course_id for item in student_enrollments}
            total_units = sum(item.offering.course.credits for item in student_enrollments)

        offerings_qs = (
            CourseOffering.objects.filter(term=active_term)
            .select_related('course', 'professor')
            .prefetch_related('course__prerequisites')
        )

        if Enrollment is not None:
            offerings_qs = offerings_qs.annotate(
                registered_count=Count(
                    'enrollments',
                    filter=Q(enrollments__status='registered'),
                )
            )

        if search_query:
            offerings_qs = offerings_qs.filter(
                Q(course__title__icontains=search_query)
                | Q(course__code__icontains=search_query)
                | Q(course__department__icontains=search_query)
                | Q(professor__first_name__icontains=search_query)
                | Q(professor__last_name__icontains=search_query)
            )

        for item in offerings_qs:
            reg_count = getattr(item, 'registered_count', 0)
            item.remaining_capacity = max(item.capacity - reg_count, 0)
            item.is_enrolled_offering = item.id in enrolled_offering_ids
            item.is_enrolled_course = item.course_id in enrolled_course_ids
            item.exam_date_jalali = jalali_date_str(item.exam_date)
            offerings.append(item)

    context = {
        'active_term': active_term,
        'offerings': offerings,
        'student_enrollments': student_enrollments,
        'total_units': total_units,
        'search_query': search_query,
    }
    return render(request, 'enrollment/select_courses.html', context)
