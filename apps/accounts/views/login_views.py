from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
import random

# ==============================================================================
# دستورالعمل برای تکمیل این فایل (مناسب برای هوش مصنوعی):
# این فایل مربوط به ورود (Login) و خروج (Logout) کاربران در سیستم آموزشیار است.
# قوانین مهم:
# 1. نام توابع (`login_view` و `logout_view`) و مسیر تمپلیت ('accounts/login.html') را تغییر نده.
# 2. از session برای ذخیره جواب کپچای عددی ساده (مثل جمع دو عدد تصادفی) استفاده کن.
# ==============================================================================

def login_view(request):
    """
    TODO (مهیار - بخش ۱: ورود با کپچای عددی):
    - اگر کاربر از قبل لاگین بود (`request.user.is_authenticated`)، مستقیم به '/' ریدایرکت کن.
    - برای جلوگیری از ربات (شبیه آموزشیار)، دو عدد تصادفی کوچک بساز (مثلاً بین 1 تا 9)، حاصل جمعشان را در `request.session['captcha_result']` ذخیره کن و متن سوال (مثلاً "حاصل ۳ + ۴ ؟") را به تمپلیت بفرست.
    - اگر متد درخواست POST بود:
      1. فیلدهای `username` (شماره دانشجویی/پرسنلی)، `password` و `captcha` را از فرم بگیر.
      2. اول چک کن مقدار `captcha` وارد شده با `request.session.get('captcha_result')` برابر باشد (اگر نبود پیام خطای کپچا بده و کپچای جدید بساز).
      3. با `authenticate(request, username=username, password=password)` اطلاعات را بررسی کن.
      4. اگر کاربر معتبر بود، `login(request, user)` را اجرا کن و به صفحه اصلی ('/') ریدایرکت کن.
      5. اگر نامعتبر بود، با `messages.error` پیام «شماره دانشجویی یا رمز عبور اشتباه است» نمایش بده.
    """
    return render(request, 'accounts/login.html')


def logout_view(request):
    """
    TODO (مهیار - بخش ۲: خروج از حساب):
    - با تابع `logout(request)` نشست کاربر را ببند.
    - یک پیام اطلاع‌رسانی (messages.info) مبنی بر خروج موفق نمایش بده.
    - کاربر را به صفحه ورود ('accounts:login') ریدایرکت کن.
    """
    return redirect('accounts:login')