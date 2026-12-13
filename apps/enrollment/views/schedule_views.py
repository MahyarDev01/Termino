from django.apps import apps
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from apps.academics.models import Term

# ==============================================================================
# دستورالعمل صفحه برنامه هفتگی و کارت امتحان (ثنا - فاز سوم):
# 1. نام تابع (`weekly_schedule_view`) و مسیر تمپلیت ('enrollment/schedule.html') را تغییر نده.
# 2. ترم فعال (`Term.objects.filter(is_active=True).first()`) را بگیر.
# 3. دروس اخذشده دانشجو در ترم فعال را از مدل `Enrollment` (با `status='registered'`) بخوان
#    و به صورت مرتب‌شده بر اساس روزهای هفته و ساعت شروع به تمپلیت بفرست.
#    (نکته: تا قبل از مرج شدن مدل Enrollment آدرینا، می‌توانی با `apps.get_model('enrollment', 'Enrollment')`
#     یا بعد از ساخت موقت مدل در لوکال، صفحه را کامل طراحی و تست کنی).
# ==============================================================================


@login_required
def weekly_schedule_view(request):
    active_term = Term.objects.filter(is_active=True).first()
    enrollments = []

    if active_term:
        try:
            Enrollment = apps.get_model('enrollment', 'Enrollment')
            enrollments = (
                Enrollment.objects.filter(
                    student=request.user,
                    offering__term=active_term,
                    status='registered',
                )
                .select_related('offering', 'offering__course', 'offering__professor')
                .order_by('offering__days', 'offering__start_time')
            )
        except LookupError:
            enrollments = []

    return render(request, 'enrollment/schedule.html', {
        'active_term': active_term,
        'enrollments': enrollments,
    })