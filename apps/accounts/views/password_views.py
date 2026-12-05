from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from apps.accounts.models import CustomUser

# ==============================================================================
# دستورالعمل برای تکمیل این فایل (مناسب برای هوش مصنوعی):
# این فایل مربوط به بازیابی رمز عبور (فراموشی رمز) و تغییر رمز عبور در جنگو است.
# مدل کاربر ما CustomUser است و فیلدهای `national_code` (کد ملی) و `phone_number` (موبایل) دارد.
# قوانین مهم:
# 1. نام توابع (`forgot_password_view` و `change_password_view`) و مسیر تمپلیت‌ها را تغییر نده.
# 2. برای تغییر رمز حتماً از متد استاندارد `user.set_password(new_password)` و `user.save()` استفاده کن.
# 3. از django.contrib.messages برای نمایش پیام‌های خطا و موفقیت استفاده کن.
# ==============================================================================

def forgot_password_view(request):
    """
    TODO (ثنا - بخش ۱: فراموشی رمز عبور):
    - اگر متد درخواست GET بود، تمپلیت 'accounts/forgot_password.html' را نمایش بده.
    - اگر متد درخواست POST بود:
      1. فیلدهای `national_code`، `phone_number` و `new_password` و `confirm_password` را از فرم بگیر.
      2. بررسی کن `new_password` و `confirm_password` برابر باشند (اگر نبود پیام خطا بده).
      3. کاربری که هم `national_code` و هم `phone_number` وارد شده را دارد در CustomUser پیدا کن.
      4. اگر کاربر پیدا نشد، پیام خطا بده که «اطلاعات وارد شده مطابقت ندارد».
      5. اگر پیدا شد، رمز جدید را با `user.set_password(new_password)` تنظیم و ذخیره کن،
         پیام موفقیت (messages.success) بده و کاربر را به صفحه ورود ('accounts:login') ریدایرکت کن.
    """
    return render(request, 'accounts/forgot_password.html')


@login_required
def change_password_view(request):
    """
    TODO (ثنا - بخش ۲: تغییر رمز عبور کاربر لاگین شده):
    - اگر متد درخواست GET بود، تمپلیت 'accounts/change_password.html' را نمایش بده.
    - اگر متد درخواست POST بود:
      1. فیلدهای `old_password`، `new_password` و `confirm_password` را از فرم بگیر.
      2. با `request.user.check_password(old_password)` چک کن رمز فعلی درست باشد (اگر نبود پیام خطا بده).
      3. بررسی کن `new_password` و `confirm_password` یکی باشند.
      4. رمز جدید را با `request.user.set_password(new_password)` ذخیره کن.
      5. حتماً تابع `update_session_auth_hash(request, request.user)` را صدا بزن تا کاربر از حساب خارج نشود.
      6. پیام موفقیت بده و به همان صفحه یا داشبورد ریدایرکت کن.
    """
    return render(request, 'accounts/change_password.html')