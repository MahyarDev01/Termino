import re
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from apps.accounts.models import CustomUser
from .otp_views import start_otp_verification, REGISTER_SESSION_KEY

_DIGITS_MAP = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def normalize_phone(phone_raw):
    """تبدیل فرمت‌های +98912... و 912... به 09123456789"""
    cleaned = phone_raw.strip().translate(_DIGITS_MAP).replace(' ', '').replace('-', '')
    match = re.match(r'^(?:\+98|0098|98|0)?(9\d{9})$', cleaned)
    return f"0{match.group(1)}" if match else None


def register_view(request):
    if request.user.is_authenticated:
        return redirect('/')

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        national_code = request.POST.get('national_code', '').strip().translate(_DIGITS_MAP)
        phone_raw = request.POST.get('phone_number', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not all([first_name, last_name, national_code, phone_raw, password, confirm_password]):
            messages.error(request, 'لطفاً تمام فیلدها را تکمیل کنید.')
            return render(request, 'accounts/register.html')

        if not (national_code.isdigit() and len(national_code) == 10):
            messages.error(request, 'کد ملی باید دقیقاً ۱۰ رقم عددی باشد.')
            return render(request, 'accounts/register.html')

        phone_number = normalize_phone(phone_raw)
        if not phone_number:
            messages.error(request, 'فرمت شماره همراه وارد شده معتبر نیست.')
            return render(request, 'accounts/register.html')

        if len(password) < 6:
            messages.error(request, 'رمز عبور باید حداقل ۶ کاراکتر باشد.')
            return render(request, 'accounts/register.html')

        if password != confirm_password:
            messages.error(request, 'رمز عبور و تکرار آن یکسان نیستند.')
            return render(request, 'accounts/register.html')

        if CustomUser.objects.filter(national_code=national_code).exists():
            messages.error(request, 'این کد ملی قبلاً ثبت شده است.')
            return render(request, 'accounts/register.html')

        if CustomUser.objects.filter(phone_number=phone_number).exists():
            messages.error(request, 'این شماره همراه قبلاً ثبت شده است.')
            return render(request, 'accounts/register.html')

        # ذخیره موقت اطلاعات و رمز هش‌شده در سشن تا زمان تأیید کد OTP
        request.session[REGISTER_SESSION_KEY] = {
            'first_name': first_name,
            'last_name': last_name,
            'national_code': national_code,
            'phone_number': phone_number,
            'password_hash': make_password(password),
        }

        start_otp_verification(request, phone_number=phone_number, purpose='register')
        messages.info(request, f'کد تأیید ۶ رقمی به شماره {phone_number} ارسال شد.')
        return redirect('accounts:verify_otp')

    return render(request, 'accounts/register.html')