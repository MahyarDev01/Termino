from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def home_view(request):
    # مقادیر وضعیت واقعی (در فازهای ۳ و ۴ به جداول ترم، انتخاب واحد و امور مالی متصل می‌شوند)
    context = {
        'current_term': None,
        'taken_units': 0,
        'financial_balance': 0,
        'announcements': [
            {
                'title': 'آغاز زمان‌بندی انتخاب واحد نیمسال اول ۱۴۰۵-۱۴۰۶',
                'date': '۱۴۰۵/۰۹/۲۲',
                'tag': 'آموزشی',
                'summary': 'دانشجویان گرامی می‌توانند طبق جدول زمان‌بندی ورودی خود نسبت به اخذ دروس اقدام نمایند.',
            },
            {
                'title': 'تکمیل و بررسی اطلاعات هویتی و شماره تماس',
                'date': '۱۴۰۵/۰۹/۲۰',
                'tag': 'اطلاع‌رسانی',
                'summary': 'پیش از شروع انتخاب واحد، از صحت شماره همراه ثبت‌شده در بخش پروفایل کاربری اطمینان حاصل کنید.',
            },
            {
                'title': 'فعال‌سازی سامانه احراز هویت دو مرحله‌ای ترمینو',
                'date': '۱۴۰۵/۰۹/۱۸',
                'tag': 'فنی',
                'summary': 'تمامی عملیات ثبت‌نام و بازیابی رمز عبور از طریق کد یکبار مصرف پیامکی ایمن‌سازی شد.',
            },
        ],
    }
    return render(request, 'dashboard/home.html', context)