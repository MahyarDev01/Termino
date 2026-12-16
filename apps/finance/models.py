from django.db import models
from django.conf import settings
from apps.academics.models import Term


class TermTuitionConfig(models.Model):
    term = models.OneToOneField(
        Term,
        on_delete=models.CASCADE,
        related_name='tuition_config',
        verbose_name='ترم'
    )

    fixed_fee = models.PositiveBigIntegerField(
        default=0,
        verbose_name='شهریه ثابت (ریال)'
    )

    per_unit_fee = models.PositiveBigIntegerField(
        default=0,
        verbose_name='شهریه هر واحد (ریال)'
    )

    class Meta:
        verbose_name = 'تعرفه شهریه ترم'
        verbose_name_plural = 'تعرفه‌های شهریه ترم'

    def __str__(self):
        return f'تعرفه شهریه {self.term}'


class PaymentTransaction(models.Model):

    STATUS_CHOICES = [
        ('pending', 'در انتظار'),
        ('paid', 'موفق'),
        ('failed', 'ناموفق'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='دانشجو'
    )

    term = models.ForeignKey(
        Term,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='ترم'
    )

    amount = models.PositiveBigIntegerField(
        verbose_name='مبلغ پرداختی (ریال)'
    )

    tracking_code = models.CharField(
        max_length=32,
        unique=True,
        verbose_name='کد پیگیری'
    )

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default='paid',
        verbose_name='وضعیت پرداخت'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ پرداخت'
    )

    class Meta:
        verbose_name = 'تراکنش پرداخت'
        verbose_name_plural = 'تراکنش‌های پرداخت'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student} - {self.amount} ریال'