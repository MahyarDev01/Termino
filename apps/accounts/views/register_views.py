from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from apps.accounts.models import CustomUser

# ==============================================================================
# دستورالعمل برای تکمیل این فایل (مناسب برای هوش مصنوعی):
# این فایل مربوط به ثبت‌نام (فعال‌سازی حساب) کاربران در پروژه جنگو است.
# مدل کاربر ما CustomUser است و فیلدهای زیر را دارد:
# username, password, first_name, last_name, role, national_code, phone_number, student_or_staff_id
# قوانین مهم:
# 1. نام تابع (`register_view`) و مسیر تمپلیت ('accounts/register.html') را تغییر نده.
# 2. برای ساخت کاربر حتماً از `CustomUser.objects.create_user(...)` استفاده کن تا رمز عبور هش (Hash) شود.
# ==============================================================================

def register_view(request):
    """
    TODO (مهیار - ثبت‌نام و ساخت حساب جدید):
    - اگر متد درخواست GET بود، تمپلیت 'accounts/register.html' را نمایش بده.
    - اگر متد درخواست POST بود:
      1. فیلدهای `first_name`، `last_name`، `student_or_staff_id`، `national_code`، `phone_number`، `role` و `password` و `confirm_password` را از فرم بگیر.
      2. بررسی کن `password` و `confirm_password` برابر باشند (در غیر این صورت پیام خطا بده).
      3. بررسی کن `student_or_staff_id`، `national_code` یا `phone_number` تکراری نباشد (اگر در دیتابیس بود پیام خطای مناسب با messages.error بده).
      4. کاربر را با `CustomUser.objects.create_user` بساز (مقدار `username` را همان `student_or_staff_id` قرار بده).
      5. با `login(request, user)` کاربر را وارد سیستم کن، پیام موفقیت بده و به صفحه اصلی ('/') ریدایرکت کن.
    """
    return render(request, 'accounts/register.html')