from urllib.parse import urlencode

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.urls import reverse

from apps.academics.models import CourseOffering, Term
from apps.accounts.models import CustomUser
from apps.enrollment.models import Enrollment
from apps.management.decorators import registrar_required
from apps.management.services import (
    get_term_management_summary,
    manual_drop_enrollment,
    manual_enroll_student,
    update_offering_settings,
)

_DIGITS_MAP = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def _to_int(value):
    """تبدیل ورودی فرم (با ارقام فارسی/انگلیسی) به عدد صحیح؛ در صورت نامعتبر بودن None."""
    cleaned = (value or '').strip().translate(_DIGITS_MAP)
    return int(cleaned) if cleaned.isdigit() else None


def _desk_redirect(request):
    """
    بازگشت به میز کار (الگوی PRG) با حفظ جست‌وجو و دانشجوی انتخاب‌شده،
    تا بعد از هر عملیات، دانشجو دوباره انتخاب نشود.
    """
    params = {}
    query = request.POST.get('q', '').strip()
    student_id = request.POST.get('student_id', '').strip()
    if query:
        params['q'] = query
    if student_id.isdigit():
        params['student_id'] = student_id

    url = reverse('management:registrar_desk')
    return redirect(f'{url}?{urlencode(params)}' if params else url)


def _handle_toggle_registration(request, active_term):
    """باز/بسته کردن بازه انتخاب واحد ترم فعال."""
    active_term.registration_open = not active_term.registration_open
    active_term.save(update_fields=['registration_open'])

    if active_term.registration_open:
        messages.success(request, f'انتخاب واحد ترم «{active_term.name}» باز شد.')
    else:
        messages.success(request, f'انتخاب واحد ترم «{active_term.name}» بسته شد.')


def _handle_manual_enroll(request, active_term):
    """اخذ دستی درس برای دانشجو (با امکان نادیده گرفتن قوانین به همراه دلیل)."""
    student_id = _to_int(request.POST.get('student_id'))
    offering_id = _to_int(request.POST.get('offering_id'))
    override_rules = bool(request.POST.get('override_rules'))
    reason = request.POST.get('reason', '').strip()

    student = CustomUser.objects.filter(pk=student_id, role='student').first() if student_id else None
    if student is None:
        messages.error(request, 'ابتدا یک دانشجو را جست‌وجو و انتخاب کنید.')
        return

    offering = (
        CourseOffering.objects.select_related('course', 'term')
        .filter(pk=offering_id, term=active_term).first()
        if offering_id else None
    )
    if offering is None:
        messages.error(request, 'ارائه درسی انتخاب‌شده در ترم فعال پیدا نشد.')
        return

    if override_rules and len(reason) < 5:
        messages.error(request, 'برای ثبت استثنا (نادیده گرفتن قوانین)، نوشتن دلیل حداقل ۵ کاراکتری الزامی است.')
        return


    success, message = manual_enroll_student(
        request.user, student, offering,
        override_rules=override_rules, reason=reason,
    )
    (messages.success if success else messages.error)(request, message)


def _handle_manual_drop(request, active_term):
    """حذف دستی یک درس اخذشده دانشجو (با ثبت دلیل)."""
    enrollment_id = _to_int(request.POST.get('enrollment_id'))
    reason = request.POST.get('reason', '').strip()

    if not enrollment_id or not Enrollment.objects.filter(pk=enrollment_id, offering__term=active_term).exists():
        messages.error(request, 'درس انتخاب‌شده در ترم فعال پیدا نشد.')
        return

    if not reason:
        messages.error(request, 'برای حذف دستی درس، نوشتن دلیل الزامی است.')
        return

    success, message = manual_drop_enrollment(request.user, enrollment_id, reason=reason)
    (messages.success if success else messages.error)(request, message)


def _handle_update_offering(request, active_term):
    """تغییر سریع ظرفیت و استاد یک ارائه درسی."""
    offering_id = _to_int(request.POST.get('offering_id'))
    offering = (
        CourseOffering.objects.filter(pk=offering_id, term=active_term).first()
        if offering_id else None
    )
    if offering is None:
        messages.error(request, 'ارائه درسی موردنظر در ترم فعال پیدا نشد.')
        return

    capacity = None
    capacity_raw = request.POST.get('capacity', '').strip()
    if capacity_raw:
        capacity = _to_int(capacity_raw)
        if capacity is None:
            messages.error(request, 'ظرفیت باید یک عدد صحیح و غیرمنفی باشد.')
            return

    professor = None
    professor_raw = request.POST.get('professor_id', '').strip()
    if professor_raw:
        professor_id = _to_int(professor_raw)
        professor = CustomUser.objects.filter(pk=professor_id, role='professor').first() if professor_id else None
        if professor is None:
            messages.error(request, 'استاد انتخاب‌شده معتبر نیست.')
            return

    if capacity is None and professor is None:
        messages.info(request, 'تغییری برای ذخیره وارد نشده است.')
        return

    success, message = update_offering_settings(
        request.user, offering, professor=professor, capacity=capacity,
    )
    (messages.success if success else messages.error)(request, message)


_ACTION_HANDLERS = {
    'toggle_registration': _handle_toggle_registration,
    'manual_enroll': _handle_manual_enroll,
    'manual_drop': _handle_manual_drop,
    'update_offering': _handle_update_offering,
}


@registrar_required
def registrar_desk_view(request):
    active_term = Term.objects.filter(is_active=True).first()
    student_query = request.GET.get('q', '').strip()
    selected_student_id = request.GET.get('student_id', '').strip()

    if request.method == 'POST':
        if not active_term:
            messages.error(request, 'ترم فعالی وجود ندارد؛ عملیاتی انجام نشد.')
            return _desk_redirect(request)

        handler = _ACTION_HANDLERS.get(request.POST.get('action', ''))
        if handler is None:
            messages.error(request, 'عملیات درخواستی نامعتبر است.')
        else:
            handler(request, active_term)
        return _desk_redirect(request)

    students = []
    if student_query:
        students_qs = CustomUser.objects.filter(role='student')
        for term in student_query.translate(_DIGITS_MAP).split():
            students_qs = students_qs.filter(
                Q(username__icontains=term)
                | Q(student_or_staff_id__icontains=term)
                | Q(first_name__icontains=term)
                | Q(last_name__icontains=term)
            )
        students = list(students_qs.order_by('last_name', 'first_name')[:25])

    selected_student = None
    student_enrollments = []
    offerings = []
    professors = []

    if active_term:
        offerings = list(
            CourseOffering.objects.filter(term=active_term)
            .select_related('course', 'professor')
            .annotate(registered_count=Count('enrollments', filter=Q(enrollments__status='registered')))
            .order_by('course__code', 'group_number')
        )
        professors = list(CustomUser.objects.filter(role='professor').order_by('last_name', 'first_name'))

        student_pk = _to_int(selected_student_id)
        if student_pk:
            selected_student = CustomUser.objects.filter(pk=student_pk, role='student').first()
            if selected_student:
                student_enrollments = list(
                    Enrollment.objects.filter(
                        student=selected_student,
                        offering__term=active_term,
                    )
                    .exclude(status='dropped')
                    .select_related('offering', 'offering__course', 'offering__professor')
                    .order_by('offering__course__code')
                )

    return render(request, 'management/registrar_desk.html', {
        'active_term': active_term,
        'summary': get_term_management_summary(active_term),
        'student_query': student_query,
        'students': students,
        'selected_student': selected_student,
        'student_enrollments': student_enrollments,
        'offerings': offerings,
        'professors': professors,
    })