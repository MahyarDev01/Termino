from django.shortcuts import render
from django.db.models import Count
from apps.academics.models import Term
from apps.enrollment.models import Enrollment
from apps.professor.decorators import professor_required
from apps.professor.services import get_professor_term_offerings




@professor_required
def professor_courses_view(request):
    """
    صفحه کلاس‌های استاد در ترم فعال:
    - کارت‌های آمار: ترم فعال، تعداد کلاس‌ها، مجموع دانشجویان، مجموع واحدهای تدریس
    - جدول کلاس‌ها با تعداد دانشجویان ثبت‌نامی و لینک ثبت و مدیریت نمرات
    """
    active_term = Term.objects.filter(is_active=True).first()
    offerings = list(get_professor_term_offerings(request.user, active_term)) if active_term else []

    student_counts = {}
    if offerings:
        rows = (
            Enrollment.objects
            .filter(offering__in=[offering.pk for offering in offerings], status='registered')
            .values('offering')
            .annotate(total=Count('pk'))
        )
        student_counts = {row['offering']: row['total'] for row in rows}

    for offering in offerings:
        offering.student_count = student_counts.get(offering.pk, 0)

    return render(request, 'professor/my_courses.html', {
        'active_term': active_term,
        'offerings': offerings,
        'total_classes': len(offerings),
        'total_students': sum(offering.student_count for offering in offerings),
        'total_units': sum(offering.course.credits for offering in offerings),
    })
