from django.db import transaction
from django.db.models import Count, Q, Sum

from apps.academics.models import CourseOffering, Term
from apps.enrollment.models import Enrollment

# ==============================================================================
# راهنمای تکمیل سرویس‌های مدیریتی - فاز ۶ (آدرینا)
# برنچ: adrina/06-roles-and-registrar-services
#
# امضای توابع و کلیدهای خروجی را تغییر نده تا ویوهای ثنا و مهیار بدون کانفلیکت
# به آن‌ها وصل شوند. در عملیات‌های نوشتاری از @transaction.atomic استفاده کن.
# ==============================================================================


def get_term_management_summary(term):
    """
    محاسبه آمار کلی ترم برای داشبورد مدیرگروه و میز کار آموزش.

    ورودی:
        term: نمونه Term (در صورت None بودن، مقادیر صفر برگردان).

    خروجی (dict با کلیدهای دقیق):
        - total_students         : تعداد دانشجویان یکتای دارای ثبت‌نام غیرحذف‌شده در ترم
        - total_offerings        : تعداد کل ارائه‌های درسی ترم
        - ungraded_offerings     : تعداد کلاس‌هایی که حداقل یک دانشجوی ثبت‌نام‌شده بدون نمره دارند
        - total_registered_units : مجموع واحدهای ثبت‌نام‌شده/پاس‌شده/مردودشده در ترم
        - no_professor_offerings : تعداد کلاس‌های بدون استاد (professor__isnull=True)
    """
    if term is None:
        return {
            'total_students': 0,
            'total_offerings': 0,
            'ungraded_offerings': 0,
            'total_registered_units': 0,
            'no_professor_offerings': 0,
        }

    # TODO (آدرینا): کوئری‌های تجمیعی را با Count/Sum/Q بهینه و دقیق تکمیل کن.
    offerings_qs = CourseOffering.objects.filter(term=term)
    enrollments_qs = Enrollment.objects.filter(offering__term=term).exclude(status='dropped')

    return {
        'total_students': enrollments_qs.values('student_id').distinct().count(),
        'total_offerings': offerings_qs.count(),
        'ungraded_offerings': offerings_qs.filter(
            enrollments__grade__isnull=True,
        ).exclude(enrollments__status='dropped').distinct().count(),
        'total_registered_units': enrollments_qs.aggregate(
            total=Sum('offering__course__credits')
        )['total'] or 0,
        'no_professor_offerings': offerings_qs.filter(professor__isnull=True).count(),
    }


@transaction.atomic
def manual_enroll_student(actor, student, offering, override_rules=False, reason=''):
    """
    اخذ دستی درس برای دانشجو توسط مسئول آموزش یا مدیرگروه.

    قوانین الزامی:
    1. فقط کاربران با نقش 'registrar'، 'department_head' یا is_superuser مجازند.
    2. اگر override_rules=False باشد، باید قوانین استاندارد (عدم تکرار درس، ظرفیت،
       تداخل زمانی و پیش‌نیاز) رعایت شود.
    3. اگر override_rules=True باشد، حتماً reason (حداقل چند کاراکتر غیرخالی) را چک کن
       تا استثنا بدون دلیل ثبت نشود.
    4. اگر رکورد قبلی با status='dropped' وجود داشت، آن را به 'registered' برگردان.

    خروجی: (success: bool, message: str)
    """
    # TODO (آدرینا): اعتبارسنجی نقش actor، بررسی reason هنگام override و ذخیره Enrollment.
    return False, 'منطق اخذ دستی درس در حال تکمیل است.'


@transaction.atomic
def manual_drop_enrollment(actor, enrollment_id, reason=''):
    """
    حذف دستی درس برای دانشجو توسط مسئول آموزش یا مدیرگروه.

    قوانین الزامی:
    1. کنترل دسترسی actor (registrar / department_head / superuser).
    2. پیدا کردن Enrollment با select_for_update و بررسی اینکه قبلاً 'dropped' نباشد.
    3. تغییر status به 'dropped' و ذخیره با update_fields=['status', 'updated_at'].

    خروجی: (success: bool, message: str)
    """
    # TODO (آدرینا): پیاده‌سازی حذف دستی ایمن با قفل تراکنشی.
    return False, 'منطق حذف دستی درس در حال تکمیل است.'


@transaction.atomic
def update_offering_settings(actor, offering, professor=None, capacity=None):
    """
    تغییر سریع استاد ارائه‌دهنده یا ظرفیت کلاس.

    قوانین الزامی:
    1. کنترل دسترسی actor (registrar / department_head / superuser).
    2. اگر capacity داده شد، باید عدد صحیح >= تعداد دانشجویان فعال فعلی باشد.
    3. ذخیره تغییرات با update_fields مناسب.

    خروجی: (success: bool, message: str)
    """
    # TODO (آدرینا): پیاده‌سازی اعتبارسنجی ظرفیت و ذخیره تغییرات ارائه درس.
    return False, 'منطق ویرایش کلاس در حال تکمیل است.'
