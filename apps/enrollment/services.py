# ==============================================================================
# دستورالعمل منطق انتخاب واحد (آدرینا - فاز سوم):
# پس از ساخت مدل Enrollment، این دو تابع را تکمیل کن تا هنگام اخذ و حذف درس فراخوانی شوند:
# ==============================================================================

def enroll_student_in_offering(student, offering):
    """
    ثبت‌نام دانشجو در یک ارائه درس (`CourseOffering`).
    خروجی باید یک تاپل `(success: bool, message: str)` باشد.

    بررسی‌های الزامی به ترتیب:
    1. باز بودن ترم و انتخاب واحد: `offering.term.is_active` و `offering.term.registration_open` باید True باشد.
    2. تکراری نبودن: دانشجو قبلاً همین درس (`offering.course`) را در این ترم با وضعیت `'registered'` اخذ نکرده باشد.
    3. ظرفیت کلاس: تعداد رکوردهای `Enrollment` با `offering=offering` و `status='registered'` کمتر از `offering.capacity` باشد.
    4. پیش‌نیازها: اگر `offering.course.prerequisites.exists()` بود، چک کن دانشجو همه دروس پیش‌نیاز را با `status='passed'` گذرانده باشد.
    5. تداخل زمانی کلاس: با سایر دروس `'registered'` دانشجو در این ترم، روز و ساعت (`days`, `start_time`, `end_time`) هم‌پوشانی نداشته باشد.
    6. تداخل امتحان: اگر `offering.exam_date` مقدار دارد، با تاریخ و ساعت امتحان سایر دروس اخذشده در این ترم تداخل نداشته باشد.
    7. در صورت تأیید همه موارد، رکورد `Enrollment` را با `status='registered'` ایجاد (یا اگر قبلاً `'dropped'` بوده، وضعیتش را به `'registered'` برگردان) و `(True, 'درس با موفقیت اخذ شد.')` برگردان.
    """
    return False, 'منطق انتخاب واحد در حال تکمیل است.'


def drop_student_enrollment(student, enrollment_id):
    """
    حذف درس اخذشده توسط دانشجو.
    خروجی: `(success: bool, message: str)`
    - رکورد Enrollment متعلق به `student` با شناسه `enrollment_id` را پیدا کن.
    - چک کن انتخاب واحد ترم هنوز باز باشد (`enrollment.offering.term.registration_open`).
    - وضعیت را به `'dropped'` تغییر بده (یا رکورد را حذف کن) و `(True, 'درس با موفقیت حذف شد.')` برگردان.
    """
    return False, 'منطق حذف درس در حال تکمیل است.'