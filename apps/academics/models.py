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
        verbose_name='ترم فعال (جاری)'
    )
    registration_open = models.BooleanField(
        default=True,
        verbose_name='مجاز به انتخاب واحد'
    )

    class Meta:
        ordering = ['-code']
        verbose_name = 'ترم تحصیلی'
        verbose_name_plural = 'ترم‌های تحصیلی'

    def save(self, *args, **kwargs):
        # تضمین اینکه همزمان فقط یک ترم فعال در سامانه وجود داشته باشد
        if self.is_active:
            Term.objects.exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.name} ({self.code})'


class Course(models.Model):
    COURSE_TYPE_CHOICES = [
        ('general', 'عمومی'),
        ('basic', 'پایه'),
        ('core', 'اصلی'),
        ('specialized', 'تخصصی'),
        ('lab', 'آزمایشگاهی / کارگاهی'),
    ]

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
    course_type = models.CharField(
        max_length=20,
        choices=COURSE_TYPE_CHOICES,
        default='specialized',
        verbose_name='نوع درس'
    )
    department = models.CharField(
        max_length=150,
        verbose_name='دانشکده / گروه آموزشی'
    )
    prerequisites = models.ManyToManyField(
        'self',
        symmetrical=False,
        blank=True,
        related_name='required_for',
        verbose_name='دروس پیش‌نیاز'
    )

    class Meta:
        ordering = ['code']
        verbose_name = 'درس'
        verbose_name_plural = 'درس‌ها'

    def __str__(self):
        return f'{self.title} ({self.code}) - {self.credits} واحد'


class CourseOffering(models.Model):
    DAY_CHOICES = [
        ('sat', 'شنبه'),
        ('sun', 'یکشنبه'),
        ('mon', 'دوشنبه'),
        ('tue', 'سه‌شنبه'),
        ('wed', 'چهارشنبه'),
        ('thu', 'پنج‌شنبه'),
        ('sat_mon', 'شنبه و دوشنبه'),
        ('sun_tue', 'یکشنبه و سه‌شنبه'),
    ]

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
        verbose_name='شماره گروه (کد ارائه)'
    )
    capacity = models.PositiveIntegerField(
        default=30,
        verbose_name='ظرفیت کل کلاس'
    )
    days = models.CharField(
        max_length=20,
        choices=DAY_CHOICES,
        default='sat_mon',
        verbose_name='روزهای برگزاری'
    )
    start_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name='ساعت شروع'
    )
    end_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name='ساعت پایان'
    )
    classroom = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='مکان / شماره کلاس'
    )
    exam_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='تاریخ امتحان'
    )
    exam_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name='ساعت امتحان'
    )

    class Meta:
        ordering = ['course__code', 'group_number']
        verbose_name = 'ارائه درس'
        verbose_name_plural = 'ارائه‌های درسی'
        unique_together = ('term', 'course', 'group_number')

    @property
    def schedule_display(self):
        day_label = self.get_days_display()
        if self.start_time and self.end_time:
            return f'{day_label} {self.start_time.strftime("%H:%M")} تا {self.end_time.strftime("%H:%M")}'
        return day_label

    def __str__(self):
        return f'{self.course.title} (گروه {self.group_number}) - {self.term.name}'