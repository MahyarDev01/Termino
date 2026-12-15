from django.db import models
from django.conf import settings
from apps.academics.models import Term

# ==============================================================================
# دستورالعمل تکمیل مدل‌های امور مالی (آدرینا - فاز چهارم):
# 1. مدل `TermTuitionConfig` برای تعرفه شهریه هر ترم:
#    - term: OneToOneField به `Term` (با `related_name='tuition_config'`)
#    - fixed_fee: PositiveBigIntegerField(default=0, verbose_name='شهریه ثابت (ریال)')
#    - per_unit_fee: PositiveBigIntegerField(default=0, verbose_name='شهریه هر واحد (ریال)')
#
# 2. مدل `PaymentTransaction` برای تراکنش‌های پرداخت دانشجو:
#    - STATUS_CHOICES = [('pending', 'در انتظار'), ('paid', 'موفق'), ('failed', 'ناموفق')]
#    - student: ForeignKey به `settings.AUTH_USER_MODEL` (با `related_name='transactions'`)
#    - term: ForeignKey به `Term` (با `related_name='transactions'`)
#    - amount: PositiveBigIntegerField(verbose_name='مبلغ پرداختی (ریال)')
#    - tracking_code: CharField(max_length=32, unique=True, verbose_name='کد پیگیری')
#    - status: CharField(max_length=15, choices=STATUS_CHOICES, default='paid')
#    - created_at: DateTimeField(auto_now_add=True)
#
# 3. هر دو مدل را در `apps/finance/admin.py` ثبت کن و `makemigrations finance` و `migrate` بزن.
# ==============================================================================