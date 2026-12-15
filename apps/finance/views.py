from django.apps import apps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from apps.academics.models import Term
from .services import create_simulated_payment, get_student_term_financial_summary

# ==============================================================================
# دستورالعمل صفحه امور مالی و پرداخت شهریه (ثنا - فاز چهارم):
# 1. نام تابع (`finance_portal_view`) و مسیر تمپلیت ('finance/wallet.html') را حفظ کن.
# 2. در درخواست POST مبلغ پرداختی را از فرم بگیر، تابع `create_simulated_payment` را صدا بزن
#    و نتیجه را با `messages.success` یا `messages.error` به صورت Toast نمایش بده.
# 3. سوابق تراکنش‌های دانشجو در ترم فعال را از `PaymentTransaction` بخوان و به تمپلیت بفرست.
# ==============================================================================


@login_required
def finance_portal_view(request):
    active_term = Term.objects.filter(is_active=True).first()

    if request.method == 'POST' and active_term:
        try:
            amount = int(request.POST.get('amount', 0))
        except ValueError:
            amount = 0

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
            transactions = PaymentTransaction.objects.filter(
                student=request.user,
                term=active_term,
            ).order_by('-created_at')
        except LookupError:
            transactions = []

    return render(request, 'finance/wallet.html', {
        'active_term': active_term,
        'summary': summary,
        'transactions': transactions,
    })