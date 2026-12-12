from django.db import models
from django.conf import settings


class Term(models.Model):
    name = models.CharField(
        max_length=100,
        verbose_name='نام ترم'
    )

    code = models.CharField(
        max_length=10,
        unique=True,
        verbose_name='کد ترم'
    )

    is_active = models.BooleanField(
        default=False,
        verbose_name='ترم فعال'
    )

    class Meta:
        verbose_name = 'ترم تحصیلی'
        verbose_name_plural = 'ترم‌های تحصیلی'

    def __str__(self):
        return self.name


class Course(models.Model):
    code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='کد درس'
    )

    title = models.CharField(
        max_length=200,
        verbose_name='نام درس'
    )

    credits = models.PositiveSmallIntegerField(
        default=3,
        verbose_name='تعداد واحد'
    )

    department = models.CharField(
        max_length=150,
        verbose_name='دانشکده / گروه آموزشی'
    )

    class Meta:
        verbose_name = 'درس'
        verbose_name_plural = 'درس‌ها'

    def __str__(self):
        return f'{self.title} ({self.code})'


class CourseOffering(models.Model):
    term = models.ForeignKey(
        Term,
        on_delete=models.PROTECT,
        related_name='course_offerings',
        verbose_name='ترم تحصیلی'
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name='offerings',
        verbose_name='درس'
    )

    professor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        limit_choices_to={'role': 'professor'},
        null=True,
        blank=True,
        related_name='teaching_offerings',
        verbose_name='استاد'
    )

    group_number = models.PositiveSmallIntegerField(
        default=1,
        verbose_name='شماره گروه'
    )

    capacity = models.PositiveIntegerField(
        default=30,
        verbose_name='ظرفیت کلاس'
    )

    schedule_text = models.CharField(
        max_length=255,
        verbose_name='زمان برگزاری'
    )

    exam_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='تاریخ امتحان'
    )

    class Meta:
        verbose_name = 'ارائه درس'
        verbose_name_plural = 'ارائه‌های درسی'

        unique_together = ('term', 'course', 'group_number')

    def __str__(self):
        return f'{self.course.title} - گروه {self.group_number} - {self.term.name}'