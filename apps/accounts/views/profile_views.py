from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from apps.accounts.models import CustomUser
from .register_views import normalize_phone

# ==============================================================================
# دستورالعمل برای تکمیل این فایل (ثنا - فاز دوم: پروفایل و تنظیمات امنیتی):
# 1. نام تابع (`profile_view`) و مسیر تمپلیت ('accounts/profile.html') را تغییر نده.
# 2. از دکوراتور `@login_required` استفاده شده تا فقط کاربران واردشده دسترسی داشته باشند.
# ==============================================================================

@login_required
def profile_view(request):
    """
    TODO (ثنا - بخش پروفایل کاربری):
    - در این صفحه دو فرم مجزا (مثلاً با تشخیص `action = request.POST.get('action')`) مدیریت کن:
      ۱) فرم ویرایش اطلاعات تماس (`action == 'update_info'`):
         - فیلدهای `phone_number` و `email` را از فرم بگیر.
         - شماره موبایل را با `normalize_phone` استانداردسازی کن و چک کن تکراری نباشد (به جز خود کاربر فعلی: `.exclude(pk=request.user.pk)`).
         - ذخیره کن و پیام `messages.success` بده.
      ۲) فرم تغییر رمز عبور (`action == 'change_password'`):
         - فیلدهای `old_password`، `new_password` و `confirm_password` را بگیر.
         - با `request.user.check_password(old_password)` صحت رمز فعلی را بررسی کن.
         - حداقل ۶ کاراکتر و یکسان بودن رمز جدید و تکرارش را چک کن.
         - با `request.user.set_password(new_password)` رمز را تغییر بده و حتماً `update_session_auth_hash(request, request.user)` را صدا بزن تا کاربر از حساب خارج نشود!
    """
    return render(request, 'accounts/profile.html')