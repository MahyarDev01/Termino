from django.db import models
from django.conf import settings
from apps.academics.models import CourseOffering


class Enrollment(models.Model):

    STATUS_CHOICES = [
        ('registered', 'اخذ شده'),
        ('dropped', 'حذف شده'),
        ('passed', 'پاس شده'),
        ('failed', 'مردود'),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrollments',
        verbose_name='دانشجو'
    )

    offering = models.ForeignKey(
        CourseOffering,
        on_delete=models.CASCADE,
        related_name='enrollments',
        verbose_name='درس ارائه شده'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='registered',
        verbose_name='وضعیت انتخاب واحد'
    )

    grade = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='نمره'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاریخ ثبت'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخرین تغییر'
    )

    class Meta:
        verbose_name = 'انتخاب واحد'
        verbose_name_plural = 'انتخاب واحدها'
        unique_together = ('student', 'offering')

    def __str__(self):
        return f'{self.student} - {self.offering}'