from django.db import models
from django.conf import settings
from apps.academics.models import CourseOffering

# ==============================================================================
# دستورالعمل تکمیل مدل انتخاب واحد (آدرینا - فاز سوم):
# 1. نام کلاس (`Enrollment`) و نام فیلدهای زیر را دقیقاً حفظ کن چون ویوها و برنامه هفتگی
#    بر اساس همین نام‌ها نوشته می‌شوند:
#    - student: ForeignKey به `settings.AUTH_USER_MODEL` (با `related_name='enrollments'`)
#    - offering: ForeignKey به `CourseOffering` (با `related_name='enrollments'`)
#    - status: CharField با گزینه‌های:
#         ('registered', 'اخذ شده')
#         ('dropped', 'حذف شده')
#         ('passed', 'پاس شده')
#         ('failed', 'مردود')
#      (مقدار پیش‌فرض: 'registered')
#    - grade: DecimalField(max_digits=4, decimal_places=2, null=True, blank=True) برای ثبت نمره در فاز ۴
#    - created_at: DateTimeField(auto_now_add=True)
#    - updated_at: DateTimeField(auto_now=True)
# 2. در Meta حتماً `unique_together = ('student', 'offering')` بگذار تا دانشجو نتواند
#    یک گروه درسی را دو بار در دیتابیس ثبت کند.
# 3. بعد از تکمیل، دستورات `makemigrations enrollment` و `migrate` را اجرا کن و مدل را در
#    `apps/enrollment/admin.py` ثبت کن.
# ==============================================================================