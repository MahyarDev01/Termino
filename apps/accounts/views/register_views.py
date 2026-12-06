import random
import re
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from apps.accounts.models import CustomUser


def _generate_unique_student_id():
    """تولید شماره دانشجویی رندوم و یکتا (مثلاً 405XXXXXX)"""
    while True:
        student_id = f"405{random.randint(100000, 999999)}"
        if not CustomUser.objects.filter(student_or_staff_id=student_id).exists():
            return student_id


def _normalize_phone(phone_raw):
    """
    تبدیل فرمت‌های مختلف شماره موبایل (+98912..., 0098912..., 912..., 0912...)
    به فرمت استاندارد 11 رقمی 09123456789
    """
    # تبدیل اعداد فارسی و عربی به انگلیسی و حذف فاصله‌ها
    persian_digits = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
    cleaned = phone_raw.translate(persian_digits).replace(' ', '').replace('-', '')

    # تطبیق با الگوی شماره موبایل ایران
    match = re.match(r'^(?:\+98|0098|98|0)?(9\d{9})$', cleaned)
    if match:
        return f"0{match.group(1)}"
    return None


def register_view(request):
    if request.user.is_authenticated:
        return redirect('/')

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        national_code = request.POST.get('national_code', '').strip()
        phone_raw = request.POST.get('phone_number', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        # ۱. بررسی پر بودن فیلدها
        if not all([first_name, last_name, national_code, phone_raw, password, confirm_password]):
            messages.error(request, 'لطفاً تمام فیلدها را تکمیل کنید.')
            return render(request, 'accounts/register.html')

        # ۲. اعتبارسنجی کد ملی (تبدیل ارقام فارسی احتمالی)
        persian_digits = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
        national_code = national_code.translate(persian_digits)
        if not (national_code.isdigit() and len(national_code) == 10):
            messages.error(request, 'کد ملی باید دقیقاً ۱۰ رقم عددی باشد.')
            return render(request, 'accounts/register.html')

        # ۳. اعتبارسنجی و استانداردسازی شماره همراه
        phone_number = _normalize_phone(phone_raw)
        if not phone_number:
            messages.error(request, 'فرمت شماره همراه وارد شده معتبر نیست.')
            return render(request, 'accounts/register.html')

        # ۴. اعتبارسنجی رمز عبور
        if len(password) < 6:
            messages.error(request, 'رمز عبور باید حداقل ۶ کاراکتر باشد.')
            return render(request, 'accounts/register.html')

        if password != confirm_password:
            messages.error(request, 'رمز عبور و تکرار آن یکسان نیستند.')
            return render(request, 'accounts/register.html')

        # ۵. جلوگیری از ثبت کد ملی یا شماره همراه تکراری
        if CustomUser.objects.filter(national_code=national_code).exists():
            messages.error(request, 'این کد ملی قبلاً ثبت شده است.')
            return render(request, 'accounts/register.html')

        if CustomUser.objects.filter(phone_number=phone_number).exists():
            messages.error(request, 'این شماره همراه قبلاً ثبت شده است.')
            return render(request, 'accounts/register.html')

        # ۶. تولید شماره دانشجویی رندوم و ساخت کاربر
        student_id = _generate_unique_student_id()
        user = CustomUser.objects.create_user(
            username=student_id,
            password=password,
            first_name=first_name,
            last_name=last_name,
            student_or_staff_id=student_id,
            national_code=national_code,
            phone_number=phone_number,
            role='student',
        )

        login(request, user)
        messages.success(request, f'ثبت‌نام انجام شد! شماره دانشجویی شما: {student_id}')
        return redirect('/')

    return render(request, 'accounts/register.html')