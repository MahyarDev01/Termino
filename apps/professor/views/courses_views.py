from django.shortcuts import render
from apps.academics.models import Term
from apps.professor.decorators import professor_required
from apps.professor.services import get_professor_term_offerings

# ==============================================================================
# دستورالعمل صفحه کلاس‌های استاد (ثنا - فاز پنجم):
# 1. نام تابع (`professor_courses_view`) و مسیر تمپلیت ('professor/my_courses.html') را حفظ کن.
# 2. ترم فعال را بگیر و دروس استاد را با `get_professor_term_offerings` دریافت کن.
# 3. آمار کلی (تعداد کلاس‌های ترم استاد، مجموع کل دانشجویان کلاس‌ها) را حساب کرده و به تمپلیت بفرست.
# ==============================================================================


@professor_required
def professor_courses_view(request):
    active_term = Term.objects.filter(is_active=True).first()
    offerings = get_professor_term_offerings(request.user, active_term) if active_term else []

    return render(request, 'professor/my_courses.html', {
        'active_term': active_term,
        'offerings': offerings,
    })
