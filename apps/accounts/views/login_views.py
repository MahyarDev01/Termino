import random
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.db.models import Q
from apps.accounts.models import CustomUser


def _to_english_digits(text):
    """تبدیل ارقام فارسی و عربی به انگلیسی"""
    persian_digits = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
    return text.translate(persian_digits)


def _generate_captcha(request):
    """تولید سوال ریاضی ساده و ذخیره پاسخ در سشن"""
    num1 = random.randint(1, 9)
    num2 = random.randint(1, 9)
    request.session['captcha_result'] = num1 + num2
    return f"{num1} + {num2}"


def login_view(request):
    # اگر کاربر از قبل وارد شده باشد، به صفحه اصلی هدایت شود
    if request.user.is_authenticated:
        return redirect('/')

    if request.method == 'POST':
        identifier = _to_english_digits(request.POST.get('username', '').strip())
        password = request.POST.get('password', '')
        captcha_input = _to_english_digits(request.POST.get('captcha', '').strip())

        expected_captcha = request.session.get('captcha_result')

        # ۱. بررسی صحت کپچای عددی
        if not captcha_input.isdigit() or int(captcha_input) != expected_captcha:
            messages.error(request, 'پاسخ کد امنیتی اشتباه است.')
            captcha_question = _generate_captcha(request)
            return render(request, 'accounts/login.html', {'captcha_question': captcha_question})

        # ۲. پیدا کردن کاربر بر اساس شماره دانشجویی/پرسنلی، کد ملی یا نام کاربری
        user_obj = CustomUser.objects.filter(
            Q(username=identifier) |
            Q(student_or_staff_id=identifier) |
            Q(national_code=identifier)
        ).first()

        # ۳. بررسی رمز عبور و لاگین کردن
        if user_obj is not None:
            user = authenticate(request, username=user_obj.username, password=password)
            if user is not None:
                login(request, user)
                request.session.pop('captcha_result', None)
                messages.success(request, f'خوش آمدید، {user.first_name or user.username}!')
                return render(request, 'accounts/login.html', {
                    'redirect_after_toast': True,
                    'redirect_url': '/',
                })

        messages.error(request, 'شماره دانشجویی / کد ملی یا رمز عبور اشتباه است.')

    # تولید کپچای جدید برای نمایش در فرم
    captcha_question = _generate_captcha(request)
    return render(request, 'accounts/login.html', {'captcha_question': captcha_question})


def logout_view(request):
    logout(request)
    messages.info(request, 'با موفقیت از حساب کاربری خود خارج شدید.')
    return redirect('accounts:login')