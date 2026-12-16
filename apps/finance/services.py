import uuid
from decimal import Decimal, InvalidOperation

from django.apps import apps
from django.db import transaction
from django.db.models import Sum


def get_student_term_financial_summary(student, term):
    """
    محاسبه وضعیت مالی دانشجو در یک ترم مشخص.
    """

    TermTuitionConfig = apps.get_model('finance', 'TermTuitionConfig')
    PaymentTransaction = apps.get_model('finance', 'PaymentTransaction')
    Enrollment = apps.get_model('enrollment', 'Enrollment')

    # دریافت تعرفه شهریه ترم
    tuition_config = TermTuitionConfig.objects.filter(
        term=term
    ).first()

    if tuition_config:
        fixed_fee = tuition_config.fixed_fee
        per_unit_fee = tuition_config.per_unit_fee
    else:
        fixed_fee = 0
        per_unit_fee = 0

    # محاسبه مجموع واحدهای ثبت‌شده دانشجو در ترم
    units_result = Enrollment.objects.filter(
        student=student,
        offering__term=term,
        status='registered'
    ).aggregate(
        total_units=Sum('offering__course__credits')
    )

    taken_units = units_result['total_units'] or 0

    # محاسبه شهریه متغیر
    variable_fee = taken_units * per_unit_fee

    # محاسبه کل شهریه
    total_tuition = fixed_fee + variable_fee

    # محاسبه مجموع پرداخت‌های موفق دانشجو در این ترم
    payments_result = PaymentTransaction.objects.filter(
        student=student,
        term=term,
        status='paid'
    ).aggregate(
        total_paid=Sum('amount')
    )

    total_paid = payments_result['total_paid'] or 0

    # محاسبه بدهی باقی‌مانده
    remaining_debt = max(total_tuition - total_paid, 0)

    return {
        'fixed_fee': fixed_fee,
        'variable_fee': variable_fee,
        'total_tuition': total_tuition,
        'total_paid': total_paid,
        'remaining_debt': remaining_debt,
        'taken_units': taken_units,
    }


@transaction.atomic
def create_simulated_payment(student, term, amount):
    """
    ثبت پرداخت آنلاین شبیه‌سازی‌شده برای دانشجو.
    """

    PaymentTransaction = apps.get_model('finance', 'PaymentTransaction')

    # بررسی معتبر بودن مبلغ پرداختی
    if isinstance(amount, bool):
        return False, 'مبلغ پرداختی معتبر نیست.'

    try:
        decimal_amount = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        return False, 'مبلغ پرداختی معتبر نیست.'

    if not decimal_amount.is_finite() or decimal_amount != decimal_amount.to_integral_value():
        return False, 'مبلغ پرداختی باید عدد صحیح باشد.'

    amount = int(decimal_amount)

    if amount < 10000:
        return False, 'حداقل مبلغ پرداخت ۱۰,۰۰۰ ریال است.'

    # تولید کد پیگیری یکتا
    tracking_code = uuid.uuid4().hex[:12].upper()

    while PaymentTransaction.objects.filter(
        tracking_code=tracking_code
    ).exists():
        tracking_code = uuid.uuid4().hex[:12].upper()

    # ثبت تراکنش موفق
    PaymentTransaction.objects.create(
        student=student,
        term=term,
        amount=amount,
        tracking_code=tracking_code,
        status='paid'
    )

    return True, f'پرداخت با موفقیت انجام شد. کد پیگیری: {tracking_code}'