from django.urls import path
from .views import register_views, schedule_views

app_name = 'enrollment'

urlpatterns = [
    # Mahyar (Phase 3 - صفحه انتخاب واحد)
    path('', register_views.select_courses_view, name='select_courses'),

    # Sana (Phase 3 - برنامه هفتگی و کارت امتحان)
    path('schedule/', schedule_views.weekly_schedule_view, name='schedule'),
]