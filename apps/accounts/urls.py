from django.urls import path
from .views import register_views, login_views, otp_views, password_views , profile_views

app_name = 'accounts'

urlpatterns = [
    # Mahyar
    path('register/', register_views.register_view, name='register'),
    path('login/', login_views.login_view, name='login'),
    path('logout/', login_views.logout_view, name='logout'),

    # Adrina
    path('otp/verify/', otp_views.verify_otp_view, name='verify_otp'),
    path('otp/resend/', otp_views.resend_otp_view, name='resend_otp'),
    
    # Sana
    path('password/forgot/', password_views.forgot_password_view, name='forgot_password'),
    # (Phase 2)
    path('profile/', profile_views.profile_view, name='profile'),
    ]
