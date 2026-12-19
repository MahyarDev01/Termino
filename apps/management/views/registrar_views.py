from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect, render

from apps.academics.models import CourseOffering, Term
from apps.accounts.models import CustomUser
from apps.enrollment.models import Enrollment
from apps.management.decorators import registrar_required
from apps.management.services import (
    manual_drop_enrollment,
    manual_enroll_student,
    update_offering_settings,
)

# ==============================================================================
# راهنمای تکمیل میز کار مسئول آموزش - فاز ۶ (ثنا)
# برنچ: sana/06-registrar-portal-ui
#
# سناریوهای POST مورد انتظار از فرم‌های registrar_desk.html:
# - action='toggle_registration' : تغییر Term.registration_open و ذخیره آن.
# - action='manual_enroll'       : خواندن student_id، offering_id، override_rules،
#                                  reason و فراخوانی manual_enroll_student.
# - action='manual_drop'         : خواندن enrollment_id، reason و فراخوانی
#                                  manual_drop_enrollment.
# - action='update_offering'     : خواندن offering_id، capacity، professor_id و
#                                  فراخوانی update_offering_settings.
#
# نکته: بعد از هر POST موفق یا ناموفق، messages.success/error بزن و redirect کن
# تا با رفرش صفحه فرم دوباره ارسال نشود.
# ==============================================================================


@registrar_required
def registrar_desk_view(request):
    active_term = Term.objects.filter(is_active=True).first()
    student_query = request.GET.get('q', '').strip()
    selected_student_id = request.GET.get('student_id', '').strip()

    if request.method == 'POST':
        action = request.POST.get('action', '')
        # TODO (ثنا): مدیریت اکشن‌های toggle_registration، manual_enroll،
        # manual_drop و update_offering با پیام‌های Toast.
        messages.info(request, 'عملیات میز کار آموزش در حال تکمیل است.')
        return redirect('management:registrar_desk')

    students = []
    if student_query:
        students = list(
            CustomUser.objects.filter(role='student')
            .filter(
                Q(username__icontains=student_query)
                | Q(student_or_staff_id__icontains=student_query)
                | Q(first_name__icontains=student_query)
                | Q(last_name__icontains=student_query)
            )
            .order_by('last_name', 'first_name')[:25]
        )

    selected_student = None
    student_enrollments = []
    offerings = []

    if active_term:
        offerings = list(
            CourseOffering.objects.filter(term=active_term)
            .select_related('course', 'professor')
            .order_by('course__code', 'group_number')
        )
        if selected_student_id.isdigit():
            selected_student = CustomUser.objects.filter(
                pk=int(selected_student_id),
                role='student',
            ).first()
            if selected_student:
                student_enrollments = list(
                    Enrollment.objects.filter(
                        student=selected_student,
                        offering__term=active_term,
                    )
                    .exclude(status='dropped')
                    .select_related('offering', 'offering__course', 'offering__professor')
                )

    return render(request, 'management/registrar_desk.html', {
        'active_term': active_term,
        'student_query': student_query,
        'students': students,
        'selected_student': selected_student,
        'student_enrollments': student_enrollments,
        'offerings': offerings,
    })
