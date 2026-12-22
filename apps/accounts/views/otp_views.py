import random
import time
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from apps.accounts.models import CustomUser

OTP_EXPIRY_SECONDS = 120
MAX_OTP_ATTEMPTS = 5
OTP_SESSION_KEY = 'otp_verification'
REGISTER_SESSION_KEY = 'pending_registration'
RESET_SESSION_KEY = 'password_reset'

_DIGITS_MAP = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def start_otp_verification(request, phone_number, purpose):
    """تولید کد ۶ رقمی، ذخیره در سشن و چاپ در ترمینال"""
    code = f"{random.randint(100000, 999999)}"
    request.session[OTP_SESSION_KEY] = {
        'code': code,
        'phone_number': phone_number,
        'purpose': purpose,
        'created_at': time.time(),
        'attempts': 0,
    }
    print("\n" + "=" * 45)
    print(f"📱 [SMS MOCK] شماره همراه: {phone_number}")
    print(f"🔐 کد تأیید ترمینو ({purpose}): {code}")
    print("=" * 45 + "\n")


def _generate_unique_student_id():
    while True:
        student_id = f"405{random.randint(100000, 999999)}"
        if not CustomUser.objects.filter(student_or_staff_id=student_id).exists():
            return student_id


def resend_otp_view(request):
    """ارسال مجدد کد تأیید پس از اتمام زمان تایمر"""
    otp_data = request.session.get(OTP_SESSION_KEY)
    if not otp_data:
        messages.error(request, 'نشست تأیید منقضی شده است. لطفاً مجدداً اقدام کنید.')
        return redirect('accounts:login')

    elapsed_time = time.time() - float(otp_data['created_at'])
    if elapsed_time < OTP_EXPIRY_SECONDS:
        messages.warning(request, 'هنوز زمان کد قبلی به پایان نرسیده است.')
        return redirect('accounts:verify_otp')

    purpose = otp_data.get('purpose')
    phone_number = otp_data.get('phone_number')

    # بررسی اینکه اطلاعات مرحله قبل (ثبت‌نام یا بازیابی رمز) هنوز در سشن باشد
    if purpose == 'register' and REGISTER_SESSION_KEY not in request.session:
        return redirect('accounts:register')
    if purpose == 'password_reset' and RESET_SESSION_KEY not in request.session:
        return redirect('accounts:forgot_password')

    start_otp_verification(request, phone_number=phone_number, purpose=purpose)
    messages.success(request, 'کد تأیید جدید ارسال شد.')
    return redirect('accounts:verify_otp')


def verify_otp_view(request):
    otp_data = request.session.get(OTP_SESSION_KEY)

    if not otp_data:
        messages.error(request, 'نشست تأیید کد یافت نشد. لطفاً دوباره تلاش کنید.')
        return redirect('accounts:login')

    elapsed_time = time.time() - float(otp_data['created_at'])
    remaining_time = max(0, OTP_EXPIRY_SECONDS - int(elapsed_time))
    is_expired = elapsed_time > OTP_EXPIRY_SECONDS

    if request.method == 'POST':
        if is_expired:
            messages.error(request, 'زمان اعتبار این کد به پایان رسیده است. روی «ارسال مجدد کد» کلیک کنید.')
            return render(request, 'accounts/otp_verify.html', {
                'remaining_time': 0,
                'phone_number': otp_data['phone_number'],
            })

        entered_code = request.POST.get('otp_code', '').strip().translate(_DIGITS_MAP)

        if not (entered_code.isdigit() and len(entered_code) == 6):
            messages.error(request, 'کد تأیید باید شامل ۶ رقم عددی باشد.')
            return render(request, 'accounts/otp_verify.html', {
                'remaining_time': remaining_time,
                'phone_number': otp_data['phone_number'],
            })

        if entered_code != str(otp_data['code']):
            otp_data['attempts'] = otp_data.get('attempts', 0) + 1
            if otp_data['attempts'] >= MAX_OTP_ATTEMPTS:
                purpose = otp_data.get('purpose')
                request.session.pop(OTP_SESSION_KEY, None)
                messages.error(request, 'تعداد تلاش‌های ناموفق بیش از حد مجاز بود. لطفاً دوباره اقدام کنید.')
                return redirect('accounts:register' if purpose == 'register' else 'accounts:forgot_password')

            request.session[OTP_SESSION_KEY] = otp_data
            messages.error(request, 'کد تأیید واردشده اشتباه است.')
            return render(request, 'accounts/otp_verify.html', {
                'remaining_time': remaining_time,
                'phone_number': otp_data['phone_number'],
            })

        # کد صحیح است
        purpose = otp_data.get('purpose')
        request.session.pop(OTP_SESSION_KEY, None)

        if purpose == 'register':
            reg_data = request.session.pop(REGISTER_SESSION_KEY, None)
            if not reg_data:
                messages.error(request, 'اطلاعات ثبت‌نام منقضی شده است. لطفاً دوباره ثبت‌نام کنید.')
                return redirect('accounts:register')

            if CustomUser.objects.filter(national_code=reg_data['national_code']).exists() or \
               CustomUser.objects.filter(phone_number=reg_data['phone_number']).exists():
                messages.error(request, 'این کد ملی یا شماره همراه قبلاً ثبت شده است.')
                return redirect('accounts:login')

            student_id = _generate_unique_student_id()
            user = CustomUser(
                username=student_id,
                password=reg_data['password_hash'],
                first_name=reg_data['first_name'],
                last_name=reg_data['last_name'],
                student_or_staff_id=student_id,
                national_code=reg_data['national_code'],
                phone_number=reg_data['phone_number'],
                role='student',
            )
            user.save()
            login(request, user)
            messages.success(request, f'حساب شما فعال شد! شماره دانشجویی شما: {student_id}')
            return render(request, 'accounts/otp_verify.html', {
                'remaining_time': 0,
                'phone_number': otp_data['phone_number'],
                'redirect_after_toast': True,
                'redirect_url': '/',
            })

        elif purpose == 'password_reset':
            reset_data = request.session.pop(RESET_SESSION_KEY, None)
            if not reset_data:
                messages.error(request, 'اطلاعات بازیابی رمز منقضی شده است.')
                return redirect('accounts:forgot_password')

            user = CustomUser.objects.filter(pk=reset_data['user_id']).first()
            if user is None:
                messages.error(request, 'کاربر یافت نشد.')
                return redirect('accounts:forgot_password')

            user.password = reset_data['new_password_hash']
            user.save(update_fields=['password'])
            messages.success(request, 'رمز عبور شما با موفقیت تغییر کرد. اکنون وارد شوید.')
            return redirect('accounts:login')

    return render(request, 'accounts/otp_verify.html', {
        'remaining_time': remaining_time,
        'phone_number': otp_data['phone_number'],
    })