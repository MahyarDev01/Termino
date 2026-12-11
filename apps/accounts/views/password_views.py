from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from apps.accounts.models import CustomUser
from .register_views import normalize_phone
from .otp_views import start_otp_verification, RESET_SESSION_KEY


def forgot_password_view(request):
    if request.user.is_authenticated:
        return redirect('/')

    if request.method == 'POST':
        phone_raw = request.POST.get('phone_number', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not (phone_raw and new_password and confirm_password):
            messages.error(request, 'لطفاً همه فیلدها را پر کنید.')
            return render(request, 'accounts/forgot_password.html')

        phone_number = normalize_phone(phone_raw)
        if not phone_number:
            messages.error(request, 'فرمت شماره همراه وارد شده معتبر نیست.')
            return render(request, 'accounts/forgot_password.html')

        if len(new_password) < 6:
            messages.error(request, 'رمز عبور جدید باید حداقل ۶ کاراکتر باشد.')
            return render(request, 'accounts/forgot_password.html')

        if new_password != confirm_password:
            messages.error(request, 'رمز عبور جدید و تکرار آن یکسان نیستند.')
            return render(request, 'accounts/forgot_password.html')

        user = CustomUser.objects.filter(phone_number=phone_number).first()
        if user is None:
            messages.error(request, 'کاربری با این شماره همراه یافت نشد.')
            return render(request, 'accounts/forgot_password.html')

        request.session[RESET_SESSION_KEY] = {
            'user_id': user.pk,
            'phone_number': phone_number,
            'new_password_hash': make_password(new_password),
        }

        start_otp_verification(request, phone_number=phone_number, purpose='password_reset')
        messages.info(request, f'کد تأیید تغییر رمز به شماره {phone_number} ارسال شد.')
        return redirect('accounts:verify_otp')

    return render(request, 'accounts/forgot_password.html')