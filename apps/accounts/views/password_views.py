from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from apps.accounts.models import CustomUser

# کلید نگهداری اطلاعات بازیابی رمز در session (تا پایان تأیید کد OTP)
RESET_SESSION_KEY = 'password_reset'

_DIGITS_MAP = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def _to_english_digits(value):
    """تبدیل ارقام فارسی/عربی به انگلیسی (برای شماره موبایل)."""
    return value.strip().translate(_DIGITS_MAP)


def forgot_password_view(request):
    """
    بازیابی رمز عبور (فراموشی رمز).
    1. شماره موبایل + رمز جدید + تکرار رمز از فرم گرفته می‌شود.
    2. اگر کاربری با این شماره موبایل وجود داشت، رمز جدید (به‌صورت هش‌شده)
       در session نگهداری می‌شود و کاربر برای دریافت و تأیید کد OTP هدایت می‌شود.
    3. رمز فقط بعد از تأیید موفق OTP، با complete_password_reset اعمال می‌شود.
    """
    if request.method == 'POST':
        phone_number = _to_english_digits(request.POST.get('phone_number', ''))
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not (phone_number and new_password and confirm_password):
            messages.error(request, 'لطفاً همه فیلدها را پر کنید.')
            return render(request, 'accounts/forgot_password.html')

        if new_password != confirm_password:
            messages.error(request, 'رمز عبور جدید و تکرار آن یکسان نیستند.')
            return render(request, 'accounts/forgot_password.html')

        user = CustomUser.objects.filter(phone_number=phone_number).first()

        if user is None:
            messages.error(request, 'اطلاعات وارد شده مطابقت ندارد.')
            return render(request, 'accounts/forgot_password.html')

        # رمز جدید هنوز اعمال نمی‌شود؛ هش آن تا تأیید کد OTP در session می‌ماند
        request.session[RESET_SESSION_KEY] = {
            'user_id': user.pk,
            'phone_number': phone_number,
            'new_password_hash': make_password(new_password),
        }

        # ارسال کد به موبایل کاربر و رفتن به صفحه تأیید در بخش OTP انجام می‌شود
        return redirect('accounts:send_otp')

    return render(request, 'accounts/forgot_password.html')


def complete_password_reset(request):
    """
    اعمال رمز جدید پس از تأیید موفق OTP.
    ویوی تأیید OTP باید بعد از درست بودن کد، این تابع را صدا بزند.
    اگر رمز با موفقیت تغییر کرد True، در غیر این صورت False برمی‌گرداند.
    """
    data = request.session.get(RESET_SESSION_KEY)
    if not data:
        return False

    user = CustomUser.objects.filter(pk=data['user_id']).first()
    if user is None:
        return False

    # معادل set_password: هش از قبل ساخته شده است
    user.password = data['new_password_hash']
    user.save(update_fields=['password'])

    del request.session[RESET_SESSION_KEY]
    messages.success(request, 'رمز عبور شما با موفقیت تغییر کرد. اکنون وارد شوید.')
    return True