from django.urls import path
from .views import courses_views, grading_views

app_name = 'professor'

urlpatterns = [
    # Sana (Phase 5 - لیست کلاس‌های استاد)
    path('courses/', courses_views.professor_courses_view, name='my_courses'),

    # Mahyar (Phase 5 - صفحه ثبت نمرات هر درس)
    path('courses/<int:offering_id>/grades/', grading_views.grade_offering_view, name='grade_offering'),
]
