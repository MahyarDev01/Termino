import time
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from apps.accounts.models import CustomUser
from .register_views import normalize_phone
from .otp_views import (
    start_otp_verification,
    OTP_SESSION_KEY,
    OTP_EXPIRY_SECONDS,
    MAX_OTP_ATTEMPTS,
)

MIN_PASSWORD_LENGTH = 6
PHONE_CHANGE_PURPOSE = 'change_phone'

_DIGITS_MAP = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def _render_profile(request, phone_value=None, email_value=None,
                    editing_info=False, editing_password=False):
    """
    نمایش صفحه پروفایل.
    - phone_value / email_value: ورودی کاربر (در صورت خطا) تا فرم خالی نشود.
    - editing_info / editing_password: اگر True باشد، فرم مربوطه در حالت ویرایش باز می‌ماند.
    - show_otp: اگر برای شماره‌ی درحال ویرایش، کد تأیید ارسال شده باشد، فیلد کد نمایش داده می‌شود.
    """
    user = request.user
    phone_display = (user.phone_number or '') if phone_value is None else phone_value
    email_display = (user.email or '') if email_value is None else email_value

    show_otp = False
    if editing_info:
        otp_data = request.session.get(OTP_SESSION_KEY)
        normalized = normalize_phone(phone_display) if phone_display else None
        show_otp = bool(
            otp_data
            and normalized
            and otp_data.get('purpose') == PHONE_CHANGE_PURPOSE
            and otp_data.get('phone_number') == normalized
        )

    return render(request, 'accounts/profile.html', {
        'phone_value': phone_display,
        'email_value': email_display,
        'editing_info': editing_info,
        'editing_password': editing_password,
        'show_otp': show_otp,
    })


def _check_phone_otp(request, phone_number, entered_code):
    """
    بررسی کد تأیید تغییر شماره (از همان سشن OTP فاز اول استفاده می‌شود).
    خروجی: (موفق بودن، پیام خطا)
    """
    otp_data = request.session.get(OTP_SESSION_KEY)

    if (not otp_data
            or otp_data.get('purpose') != PHONE_CHANGE_PURPOSE
            or otp_data.get('phone_number') != phone_number):
        return False, 'ابتدا با دکمه «ارسال کد»، کد تأیید شماره جدید را دریافت کنید.'

    if time.time() - float(otp_data['created_at']) > OTP_EXPIRY_SECONDS:
        return False, 'زمان اعتبار کد به پایان رسیده است. دوباره کد دریافت کنید.'

    code = entered_code.strip().translate(_DIGITS_MAP)
    if not (code.isdigit() and len(code) == 6):
        return False, 'کد تأیید باید شامل ۶ رقم عددی باشد.'

    if code != str(otp_data['code']):
        otp_data['attempts'] = otp_data.get('attempts', 0) + 1
        if otp_data['attempts'] >= MAX_OTP_ATTEMPTS:
            request.session.pop(OTP_SESSION_KEY, None)
            return False, 'تعداد تلاش‌های ناموفق بیش از حد مجاز بود. دوباره کد دریافت کنید.'
        request.session[OTP_SESSION_KEY] = otp_data
        return False, 'کد تأیید واردشده اشتباه است.'

    request.session.pop(OTP_SESSION_KEY, None)
    return True, None


def _handle_update_info(request):
    """
    ویرایش اطلاعات تماس.
    - اگر دکمه «ارسال کد» زده شده باشد (send_code=1)، فقط کد تأیید به شماره جدید ارسال می‌شود.
    - اگر شماره تغییر کرده باشد، ذخیره فقط با کد تأیید درست انجام می‌شود.
    - تغییر ایمیل به‌تنهایی نیاز به کد ندارد.
    """
    phone_raw = request.POST.get('phone_number', '').strip()
    email = request.POST.get('email', '').strip()
    otp_code = request.POST.get('otp_code', '')
    send_code = request.POST.get('send_code') == '1'

    def fail(message):
        messages.error(request, message)
        return _render_profile(request, phone_raw, email, editing_info=True)

    if not phone_raw:
        return fail('شماره همراه نمی‌تواند خالی باشد.')

    phone_number = normalize_phone(phone_raw)
    if not phone_number:
        return fail('فرمت شماره همراه وارد شده معتبر نیست.')

    if CustomUser.objects.filter(phone_number=phone_number).exclude(pk=request.user.pk).exists():
        return fail('این شماره همراه قبلاً برای کاربر دیگری ثبت شده است.')

    phone_changed = phone_number != request.user.phone_number

    if send_code:
        if not phone_changed:
            return fail('شماره واردشده با شماره فعلی شما یکسان است؛ برای دریافت کد، شماره جدید را وارد کنید.')
        start_otp_verification(request, phone_number=phone_number, purpose=PHONE_CHANGE_PURPOSE)
        messages.info(request, f'کد تأیید به شماره {phone_number} ارسال شد.')
        return _render_profile(request, phone_raw, email, editing_info=True)

    if email:
        try:
            validate_email(email)
        except ValidationError:
            return fail('فرمت ایمیل وارد شده معتبر نیست.')

    if phone_changed:
        ok, error = _check_phone_otp(request, phone_number, otp_code)
        if not ok:
            return fail(error)

    request.user.phone_number = phone_number
    request.user.email = email
    request.user.save(update_fields=['phone_number', 'email'])

    messages.success(request, 'اطلاعات تماس شما با موفقیت ذخیره شد.')
    return redirect('accounts:profile')


def _handle_change_password(request):
    """تغییر رمز عبور کاربر واردشده."""
    old_password = request.POST.get('old_password', '')
    new_password = request.POST.get('new_password', '')
    confirm_password = request.POST.get('confirm_password', '')

    def fail(message):
        messages.error(request, message)
        return _render_profile(request, editing_password=True)

    if not (old_password and new_password and confirm_password):
        return fail('لطفاً همه فیلدهای تغییر رمز را پر کنید.')

    if not request.user.check_password(old_password):
        return fail('رمز عبور فعلی نادرست است.')

    if len(new_password) < MIN_PASSWORD_LENGTH:
        return fail(f'رمز عبور جدید باید حداقل {MIN_PASSWORD_LENGTH} کاراکتر باشد.')

    if new_password != confirm_password:
        return fail('رمز عبور جدید و تکرار آن یکسان نیستند.')

    request.user.set_password(new_password)
    request.user.save()

    update_session_auth_hash(request, request.user)

    messages.success(request, 'رمز عبور شما با موفقیت تغییر کرد.')
    return redirect('accounts:profile')


@login_required
def profile_view(request):
    """
    صفحه پروفایل کاربری:
    - نمایش مشخصات ثابت (نام، شماره دانشجویی/پرسنلی، کد ملی، نقش)
    - فرم ویرایش اطلاعات تماس  (action = update_info)
    - فرم تغییر رمز عبور       (action = change_password)
    """
    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_info':
            return _handle_update_info(request)
        if action == 'change_password':
            return _handle_change_password(request)

        messages.error(request, 'درخواست نامعتبر است.')

    return _render_profile(request)