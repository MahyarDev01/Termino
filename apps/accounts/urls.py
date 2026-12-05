from django.urls import path
from .views import register_views, login_views, otp_views, password_views

app_name = 'accounts'

urlpatterns = [
    # Mahyar
    path('register/', register_views.register_view, name='register'),

    # Melika
    path('login/', login_views.login_view, name='login'),
    path('logout/', login_views.logout_view, name='logout'),

    # Adrina
    path('otp/send/', otp_views.send_otp_view, name='send_otp'),
    path('otp/verify/', otp_views.verify_otp_view, name='verify_otp'),

    # Sana
    path('password/forgot/', password_views.forgot_password_view, name='forgot_password'),
    path('password/change/', password_views.change_password_view, name='change_password'),
]