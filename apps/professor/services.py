from decimal import Decimal, InvalidOperation
from django.db import transaction
from apps.academics.models import CourseOffering
from apps.enrollment.models import Enrollment

# ==============================================================================
# دستورالعمل منطق نمره‌دهی و کلاس‌های استاد (آدرینا - فاز پنجم):
# نام توابع و خروجی‌های زیر را حفظ کن تا صفحات ثنا و مهیار بدون تغییر به آن‌ها وصل شوند:
# ==============================================================================


def get_professor_term_offerings(professor, term):
    """
    لیست دروس ارائه‌شده استاد در ترم مشخص را برمی‌گرداند.
    خروجی: کوئری‌ست یا لیستی از CourseOffering که برای هر آیتم تعداد دانشجویان
    ('registered', 'passed', 'failed') محاسبه شده است.
    """
    return CourseOffering.objects.filter(professor=professor, term=term).select_related('course')


def get_offering_grade_stats(offering):
    """
    محاسبه آمار نمرات یک کلاس برای نمایش در بالای صفحه نمره‌دهی.
    خروجی دیکشنری با کلیدهای دقیق:
    {
        'total_students': int,
        'graded_count': int,
        'passed_count': int,
        'failed_count': int,
        'average_grade': Decimal | None,
    }
    """
    return {
        'total_students': 0,
        'graded_count': 0,
        'passed_count': 0,
        'failed_count': 0,
        'average_grade': None,
    }


@transaction.atomic
def submit_offering_grades(professor, offering, grades_dict):
    """
    ثبت گروهی نمرات دانشجویان یک کلاس.
    ورودی `grades_dict`: دیکشنری از `{enrollment_id: raw_grade_str}`
    خروجی: `(success: bool, message: str)`

    قوانین الزامی:
    1. بررسی کن `offering.professor == professor` (یا `professor.is_superuser`) باشد.
    2. برای هر `enrollment_id` متعلق به همین `offering`:
       - اگر مقدار رشته خالی (`''`) بود، نمره را `None` و وضعیت را `'registered'` بگذار.
       - در غیر این صورت عدد را به `Decimal` تبدیل کن (با پشتیبانی از ارقام فارسی).
       - چک کن نمره بین `0` تا `20` (با حداکثر دو رقم اعشار) باشد؛ در غیر این صورت `(False, 'نمره باید بین ۰ تا ۲۰ باشد.')` برگردان.
       - اگر `grade >= Decimal('10.00')` بود، `status = 'passed'` و اگر کمتر از ۱۰ بود، `status = 'failed'` تنظیم و ذخیره کن.
    3. در پایان `(True, 'نمرات دانشجویان با موفقیت ثبت و نهایی شد.')` برگردان.
    """
    return False, 'منطق ثبت نمرات در حال تکمیل است.'
