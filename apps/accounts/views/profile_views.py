from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from apps.accounts.models import CustomUser
from .register_views import normalize_phone

MIN_PASSWORD_LENGTH = 6


def _render_profile(request, phone_value=None, email_value=None):
    """
    نمایش صفحه پروفایل.
    مقادیر phone_value و email_value (در صورت خطا) همان ورودی کاربر هستند
    تا فرم خالی نشود؛ در غیر این صورت مقادیر فعلی کاربر نمایش داده می‌شود.
    """
    user = request.user
    context = {
        'phone_value': user.phone_number or '' if phone_value is None else phone_value,
        'email_value': user.email or '' if email_value is None else email_value,
    }
    return render(request, 'accounts/profile.html', context)


def _handle_update_info(request):
    """ویرایش اطلاعات تماس (شماره موبایل و ایمیل)."""
    phone_raw = request.POST.get('phone_number', '').strip()
    email = request.POST.get('email', '').strip()

    if not phone_raw:
        messages.error(request, 'شماره همراه نمی‌تواند خالی باشد.')
        return _render_profile(request, phone_raw, email)
    
    phone_number = normalize_phone(phone_raw)
    if not phone_number:
        messages.error(request, 'فرمت شماره همراه وارد شده معتبر نیست.')
        return _render_profile(request, phone_raw, email)

    if CustomUser.objects.filter(phone_number=phone_number).exclude(pk=request.user.pk).exists():
        messages.error(request, 'این شماره همراه قبلاً برای کاربر دیگری ثبت شده است.')
        return _render_profile(request, phone_raw, email)

    if email:
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'فرمت ایمیل وارد شده معتبر نیست.')
            return _render_profile(request, phone_raw, email)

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

    if not (old_password and new_password and confirm_password):
        messages.error(request, 'لطفاً همه فیلدهای تغییر رمز را پر کنید.')
        return _render_profile(request)

    if not request.user.check_password(old_password):
        messages.error(request, 'رمز عبور فعلی نادرست است.')
        return _render_profile(request)

    if len(new_password) < MIN_PASSWORD_LENGTH:
        messages.error(request, f'رمز عبور جدید باید حداقل {MIN_PASSWORD_LENGTH} کاراکتر باشد.')
        return _render_profile(request)

    if new_password != confirm_password:
        messages.error(request, 'رمز عبور جدید و تکرار آن یکسان نیستند.')
        return _render_profile(request)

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