from datetime import date, time

from django.apps import apps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from apps.academics.models import Term


def gregorian_to_jalali(gy, gm, gd):
    """تبدیل تاریخ میلادی به شمسی (بدون نیاز به کتابخانه خارجی)."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621
    gy2 = gy + 1 if gm > 2 else gy
    days = (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100) + ((gy2 + 399) // 400) - 80 + gd + g_d_m[gm - 1]
    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return jy, jm, jd


def jalali_date_str(value):
    """تاریخ میلادی (date) را به رشته شمسی مثل 1405/03/12 تبدیل می‌کند؛ برای مقدار خالی رشته خالی برمی‌گرداند."""
    if not value:
        return ''
    jy, jm, jd = gregorian_to_jalali(value.year, value.month, value.day)
    return f'{jy:04d}/{jm:02d}/{jd:02d}'


DAY_ORDER = {
    'sat': 0, 'sun': 1, 'mon': 2, 'tue': 3, 'wed': 4, 'thu': 5,
    'sat_mon': 0, 'sun_tue': 1,
}


def _class_sort_key(enrollment):
    """مرتب‌سازی بر اساس روز هفته، سپس ساعت شروع، سپس کد درس."""
    offering = enrollment.offering
    return (
        DAY_ORDER.get(offering.days, 99),
        offering.start_time or time.max,
        offering.course.code,
        offering.group_number,
    )


def _exam_sort_key(enrollment):
    """مرتب‌سازی امتحانات بر اساس تاریخ و ساعت (امتحان‌های بدون تاریخ آخر لیست)."""
    offering = enrollment.offering
    return (
        offering.exam_date is None,
        offering.exam_date or date.max,
        offering.exam_time or time.max,
    )


@login_required
def weekly_schedule_view(request):
    role = getattr(request.user, 'role', None)
    if role not in ('student', None) and not request.user.is_superuser:
        messages.error(request, 'این بخش مخصوص دانشجویان است.')
        if role == 'registrar':
            return redirect('management:registrar_desk')
        if role == 'department_head':
            return redirect('management:department_dashboard')
        return redirect('professor:my_courses')

    active_term = Term.objects.filter(is_active=True).first()
    enrollments = []
    exam_enrollments = []

    if active_term:
        try:
            Enrollment = apps.get_model('enrollment', 'Enrollment')
            queryset = Enrollment.objects.filter(
                student=request.user,
                offering__term=active_term,
                status='registered',
            ).select_related('offering', 'offering__course', 'offering__professor')

            enrollments = sorted(queryset, key=_class_sort_key)
            exam_enrollments = sorted(enrollments, key=_exam_sort_key)

            for enrollment in exam_enrollments:
                enrollment.exam_date_jalali = jalali_date_str(enrollment.offering.exam_date)
        except LookupError:
            enrollments = []
            exam_enrollments = []

    return render(request, 'enrollment/schedule.html', {
        'active_term': active_term,
        'enrollments': enrollments,
        'exam_enrollments': exam_enrollments,
    })
