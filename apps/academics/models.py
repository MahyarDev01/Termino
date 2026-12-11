from django.db import models
from django.conf import settings

# ==============================================================================
# دستورالعمل برای تکمیل این فایل (آدرینا - فاز دوم: مدل‌های هسته آموزشی):
# سه مدل اصلی زیر را در این فایل پیاده‌سازی کن تا در فاز انتخاب واحد استفاده شوند:
#
# 1. مدل Term (ترم تحصیلی):
#    - name: CharField (مثلاً "نیمسال اول ۱۴۰۵-۱۴۰۶")
#    - code: CharField یکتا (مثلاً "4051")
#    - is_active: BooleanField (پیش‌فرض False - مشخص می‌کند کدام ترم برای انتخاب واحد باز است)
#
# 2. مدل Course (درس):
#    - code: CharField یکتا (کد درس مثل "11024")
#    - title: CharField (نام درس مثل "معماری کامپیوتر")
#    - credits: PositiveSmallIntegerField (تعداد واحد، پیش‌فرض 3)
#    - department: CharField (نام دانشکده/گروه آموزشی، مثلاً "مهندسی کامپیوتر")
#
# 3. مدل CourseOffering (ارائه درس / گروه درسی در یک ترم):
#    - term: ForeignKey به Term
#    - course: ForeignKey به Course
#    - professor: ForeignKey به `settings.AUTH_USER_MODEL` (با `limit_choices_to={'role': 'professor'}` و `null=True, blank=True`)
#    - group_number: PositiveSmallIntegerField (شماره گروه، پیش‌فرض 1)
#    - capacity: PositiveIntegerField (ظرفیت کلاس، پیش‌فرض 30)
#    - schedule_text: CharField (زمان برگزاری، مثلاً "شنبه و دوشنبه ۱۰:۰۰ تا ۱۱:۳۰")
#    - exam_date: DateField (تاریخ امتحان، اختیاری `null=True, blank=True`)
#    - در Meta از `unique_together = ('term', 'course', 'group_number')` استفاده کن.
# ==============================================================================