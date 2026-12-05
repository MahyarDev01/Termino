from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from apps.accounts.models import CustomUser
import random

# ==============================================================================
# دستورالعمل برای تکمیل این فایل (مناسب برای هوش مصنوعی):
# این فایل مربوط به ورود با کد یکبار مصرف (OTP) در پروژه جنگو است.
# مدل کاربر ما CustomUser است و فیلد شماره موبایل آن `phone_number` نام دارد.
# قوانین مهم:
# 1. نام توابع (`send_otp_view` و `verify_otp_view`) و مسیر تمپلیت‌ها را تغییر نده.
# 2. برای تست، کد تولید شده را در ترمینال print کن و در request.session ذخیره کن.
# 3. از django.contrib.messages برای نمایش پیام خطا یا موفقیت به کاربر استفاده کن.
# ==============================================================================

def send_otp_view(request):
    """
    TODO (آدرینا - بخش ۱: ارسال کد تایید):
    - اگر متد درخواست GET بود، تمپلیت 'accounts/otp_request.html' را نمایش بده.
    - اگر متد درخواست POST بود:
      1. شماره موبایل (`phone_number`) را از فرم بگیر.
      2. بررسی کن کاربری با این `phone_number` در مدل CustomUser وجود دارد یا نه.
      3. اگر وجود نداشت، با messages.error پیام «کاربری با این شماره یافت نشد» بده و برگردان.
      4. اگر وجود داشت، یک کد رندوم ۶ رقمی بساز (مثلاً random.randint(100000, 999999)).
      5. کد و شماره موبایل را در request.session ذخیره کن و کد را در ترمینال print کن تا موقع تست ببینیم.
      6. کاربر را به صفحه تایید کد ('accounts:verify_otp') ریدایرکت کن.
    """
    return render(request, 'accounts/otp_request.html')


def verify_otp_view(request):
    """
    TODO (آدرینا - بخش ۲: بررسی و تایید کد OTP):
    - اگر متد درخواست GET بود، تمپلیت 'accounts/otp_verify.html' را نمایش بده.
    - اگر متد درخواست POST بود:
      1. کد وارد شده توسط کاربر (`otp_code`) را از فرم بگیر.
      2. آن را با کد ذخیره شده در request.session مقایسه کن.
      3. اگر اشتباه بود، پیام خطا (messages.error) نشان بده و دوباره همین صفحه را رندر کن.
      4. اگر درست بود، کاربر مربوط به آن شماره موبایل را پیدا کن، با تابع login(request, user) لاگین کن،
         مقادیر OTP را از session پاک کن و کاربر را به صفحه اصلی ('/') ریدایرکت کن.
    """
    return render(request, 'accounts/otp_verify.html')