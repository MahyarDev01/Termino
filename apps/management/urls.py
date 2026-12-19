from django.urls import path
from .views import admin_views, registrar_views

app_name = 'management'

urlpatterns = [
    # Sana (Phase 6 - میز کار مسئول آموزش)
    path('registrar/', registrar_views.registrar_desk_view, name='registrar_desk'),

    # Mahyar (Phase 6 - داشبورد و کنترل کامل مدیرگروه/ادمین)
    path('department/', admin_views.department_dashboard_view, name='department_dashboard'),
]
