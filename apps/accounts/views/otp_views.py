import time

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from apps.accounts.models import CustomUser


OTP_EXPIRY_SECONDS = 120


def verify_otp_view(request):
    # دریافت اطلاعات OTP از Session
    otp_code = request.session.get('otp_code')
    otp_phone = request.session.get('otp_phone')
    otp_created_at = request.session.get('otp_created_at')

    # بررسی وجود اطلاعات لازم
    if not all([otp_code, otp_phone, otp_created_at]):
        messages.error(
            request,
            'اطلاعات تأیید کد معتبر نیست. لطفاً فرایند ثبت‌نام را دوباره انجام دهید.'
        )
        return render(request, 'accounts/otp_verify.html')

    # بررسی انقضای کد
    elapsed_time = time.time() - float(otp_created_at)

    if elapsed_time > OTP_EXPIRY_SECONDS:
        request.session.pop('otp_code', None)
        request.session.pop('otp_phone', None)
        request.session.pop('otp_created_at', None)

        messages.error(
            request,
            'مهلت استفاده از کد به پایان رسیده است. لطفاً دوباره ثبت‌نام کنید.'
        )
        return render(request, 'accounts/otp_verify.html')

    if request.method == 'POST':
        entered_code = request.POST.get('otp_code', '').strip()

        # تبدیل اعداد فارسی و عربی به انگلیسی
        persian_digits = str.maketrans(
            '۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩',
            '01234567890123456789'
        )
        entered_code = entered_code.translate(persian_digits)

        # بررسی فرمت کد واردشده
        if not (entered_code.isdigit() and len(entered_code) == 6):
            messages.error(request, 'کد تأیید باید شامل ۶ رقم باشد.')
            return render(request, 'accounts/otp_verify.html')

        # مقایسه کد واردشده با کد ذخیره‌شده
        if entered_code != str(otp_code):
            messages.error(request, 'کد تأیید واردشده اشتباه است.')
            return render(request, 'accounts/otp_verify.html')

        # پیدا کردن کاربر با شماره موبایل
        try:
            user = CustomUser.objects.get(phone_number=otp_phone)
        except CustomUser.DoesNotExist:
            messages.error(request, 'کاربری با این شماره همراه پیدا نشد.')
            return render(request, 'accounts/otp_verify.html')

        # ورود کاربر پس از تأیید موفق
        login(request, user)

        # پاک کردن اطلاعات OTP از Session
        request.session.pop('otp_code', None)
        request.session.pop('otp_phone', None)
        request.session.pop('otp_created_at', None)

        messages.success(request, 'شماره همراه شما با موفقیت تأیید شد.')
        return redirect('/')

    # نمایش صفحه تأیید کد
    remaining_time = max(
        0,
        OTP_EXPIRY_SECONDS - int(elapsed_time)
    )

    return render(
        request,
        'accounts/otp_verify.html',
        {'remaining_time': remaining_time}
    )