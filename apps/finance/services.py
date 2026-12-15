import uuid
from django.apps import apps
from django.db.models import Sum

# ==============================================================================
# دستورالعمل منطق محاسبه شهریه و پرداخت (آدرینا - فاز چهارم):
# نام توابع و ساختار خروجی زیر را حفظ کن تا صفحه مالی ثنا و داشبورد مهیار
# بدون تغییر به آن‌ها متصل شوند:
# ==============================================================================


def get_student_term_financial_summary(student, term):
    """
    محاسبه وضعیت مالی دانشجو در یک ترم مشخص.
    خروجی باید یک دیکشنری با کلیدهای دقیق زیر باشد:
    {
        'fixed_fee': int,          # شهریه ثابت ترم
        'variable_fee': int,       # شهریه متغیر (تعداد واحدهای registered * نرخ هر واحد)
        'total_tuition': int,      # جمع کل شهریه ترم
        'total_paid': int,         # مجموع تراکنش‌های با وضعیت 'paid' دانشجو در این ترم
        'remaining_debt': int,     # بدهی باقی‌مانده (max(total_tuition - total_paid, 0))
        'taken_units': int,        # مجموع واحدهای اخذشده در این ترم
    }
    """
    return {
        'fixed_fee': 0,
        'variable_fee': 0,
        'total_tuition': 0,
        'total_paid': 0,
        'remaining_debt': 0,
        'taken_units': 0,
    }


def create_simulated_payment(student, term, amount):
    """
    ثبت پرداخت آنلاین شبیه‌سازی‌شده برای دانشجو.
    خروجی: `(success: bool, message: str)`
    - بررسی کن `amount` عدد مثبت و معتبر باشد (مثلاً حداقل ۱۰,۰۰۰ ریال).
    - یک رکورد `PaymentTransaction` با `status='paid'` و `tracking_code` یکتا بساز
      (مثلاً `uuid.uuid4().hex[:12].upper()`).
    - `(True, f'پرداخت با موفقیت انجام شد. کد پیگیری: {tracking_code}')` را برگردان.
    """
    return False, 'سیستم پرداخت در حال تکمیل است.'