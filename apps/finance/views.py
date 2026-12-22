import re

from django.apps import apps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from apps.academics.models import Term
from .services import create_simulated_payment, get_student_term_financial_summary

_DIGITS_MAP = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def gregorian_to_jalali(gy, gm, gd):
    """تبدیل تاریخ میلادی به شمسی (بدون نیاز به کتابخانه خارجی)."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621
    gy2 = gy + 1 if gm > 2 else gy
    days = (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100) + ((gy2 + 399) // 400) - 80 + gd + g_d_m[gm - 1]
    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return jy, jm, jd


def jalali_datetime_str(value):
    """تبدیل datetime به رشته شمسی مثل 1405/09/29 - 14:35 (به وقت محلی)."""
    if not value:
        return ''
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    jy, jm, jd = gregorian_to_jalali(value.year, value.month, value.day)
    return f'{jy:04d}/{jm:02d}/{jd:02d} - {value.strftime("%H:%M")}'


def _parse_amount(raw):
    """تبدیل مبلغ واردشده (با ارقام فارسی، ویرگول یا فاصله) به عدد صحیح؛ در صورت نامعتبر بودن 0."""
    cleaned = re.sub(r'[,\s٬،]', '', raw.strip().translate(_DIGITS_MAP))
    return int(cleaned) if cleaned.isdigit() else 0


def _remaining_debt(summary):
    """مانده بدهی (هیچ‌وقت منفی نیست)."""
    try:
        return max(int(summary.get('remaining_debt', 0) or 0), 0)
    except (TypeError, ValueError):
        return 0


@login_required
def finance_portal_view(request):
    role = getattr(request.user, 'role', None)
    if role not in ('student', None) and not request.user.is_superuser:
        messages.error(request, 'این بخش مخصوص دانشجویان است.')
        if role == 'registrar':
            return redirect('management:registrar_desk')
        if role == 'department_head':
            return redirect('management:department_dashboard')
        return redirect('professor:my_courses')

    active_term = Term.objects.filter(is_active=True).first()

    if request.method == 'POST':
        if not active_term:
            messages.error(request, 'ترم فعالی برای پرداخت وجود ندارد.')
            return redirect('finance:wallet')

        summary = get_student_term_financial_summary(request.user, active_term)
        remaining_debt = _remaining_debt(summary)

        if remaining_debt <= 0:
            messages.info(request, 'شما بدهی باقی‌مانده‌ای برای این ترم ندارید.')
            return redirect('finance:wallet')

        if request.POST.get('settle_all'):
            amount = remaining_debt
        else:
            amount = _parse_amount(request.POST.get('amount', ''))
            if amount <= 0:
                messages.error(request, 'لطفاً مبلغ معتبر (عدد مثبت) وارد کنید.')
                return redirect('finance:wallet')
            if amount > remaining_debt:
                messages.error(request, 'مبلغ واردشده بیشتر از بدهی باقی‌مانده است.')
                return redirect('finance:wallet')

        success, msg = create_simulated_payment(request.user, active_term, amount)
        if success:
            messages.success(request, msg)
        else:
            messages.error(request, msg)
        return redirect('finance:wallet')

    summary = get_student_term_financial_summary(request.user, active_term) if active_term else {}
    transactions = []

    if active_term:
        try:
            PaymentTransaction = apps.get_model('finance', 'PaymentTransaction')
            transactions = list(
                PaymentTransaction.objects.filter(
                    student=request.user,
                    term=active_term,
                ).order_by('-created_at')
            )
            for transaction in transactions:
                transaction.jalali_date = jalali_datetime_str(transaction.created_at)
        except LookupError:
            transactions = []

    return render(request, 'finance/wallet.html', {
        'active_term': active_term,
        'summary': summary,
        'remaining_debt': _remaining_debt(summary),
        'transactions': transactions,
    })
