from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):

    ROLE_CHOICES = (
        ('student', 'دانشجو'),
        ('professor', 'استاد'),
        ('staff', 'مسئول آموزش'),
        ('president', 'رئیس دانشگاه'),
        ('registrar', 'مسئول آموزش'),
        ('department_head', 'مدیرگروه'),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='student',
        verbose_name='نقش کاربری'
    )

    national_code = models.CharField(
        max_length=10,
        unique=True,
        null=True,
        blank=True,
        verbose_name='کد ملی'
    )

    phone_number = models.CharField(
        max_length=11,
        unique=True,
        null=True,
        blank=True,
        verbose_name='شماره موبایل'
    )

    student_or_staff_id = models.CharField(
        max_length=15,
        unique=True,
        null=True,
        blank=True,
        verbose_name='شماره دانشجویی / پرسنلی'
    )

    class Meta:
        verbose_name = 'کاربر'
        verbose_name_plural = 'کاربران'

    def __str__(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        display_name = full_name if full_name else self.username

        return f"{display_name} ({self.get_role_display()})"