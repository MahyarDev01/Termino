from django.db.models import Count, Q
from django.shortcuts import render

from apps.academics.models import CourseOffering, Term
from apps.management.decorators import department_head_required
from apps.management.services import get_term_management_summary

# ==============================================================================
# راهنمای تکمیل داشبورد مدیرگروه/ادمین - فاز ۶ (مهیار)
# برنچ: mahyar/07-department-admin-portal
#
# وظایف این ویو:
# 1. دریافت ترم فعال و محاسبه summary با get_term_management_summary.
# 2. استخراج لیست کلاس‌های بدون استاد (no_professor_offerings_list) و کلاس‌های
#    دارای دانشجوی نمره‌نشده (ungraded_offerings_list) برای نمایش هشدار و لینک
#    مستقیم به professor:grade_offering.
# 3. هماهنگی منوی سایدبار و نوار موبایل در base_portal.html برای registrar و department_head.
# ==============================================================================


@department_head_required
def department_dashboard_view(request):
    active_term = Term.objects.filter(is_active=True).first()
    summary = get_term_management_summary(active_term) if active_term else {}

    no_professor_offerings_list = []
    ungraded_offerings_list = []

    if active_term:
        base_qs = (
            CourseOffering.objects.filter(term=active_term)
            .select_related('course', 'professor')
            .annotate(
                active_students=Count(
                    'enrollments',
                    filter=~Q(enrollments__status='dropped'),
                ),
                ungraded_students=Count(
                    'enrollments',
                    filter=~Q(enrollments__status='dropped') & Q(enrollments__grade__isnull=True),
                ),
            )
            .order_by('course__code', 'group_number')
        )
        no_professor_offerings_list = [item for item in base_qs if item.professor_id is None]
        ungraded_offerings_list = [
            item for item in base_qs if item.active_students > 0 and item.ungraded_students > 0
        ]

    return render(request, 'management/department_dashboard.html', {
        'active_term': active_term,
        'summary': summary,
        'no_professor_offerings_list': no_professor_offerings_list,
        'ungraded_offerings_list': ungraded_offerings_list,
    })
