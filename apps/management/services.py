from django.db import transaction
from django.db.models import Sum, Q

from apps.academics.models import CourseOffering
from apps.enrollment.models import Enrollment


# نقش‌های مجاز برای عملیات مدیریتی
MANAGEMENT_ROLES = ('registrar', 'department_head')


def _has_management_access(actor):
    """
    بررسی دسترسی مسئول آموزش، مدیرگروه یا سوپریوزر.
    """

    if actor is None:
        return False

    if not getattr(actor, 'is_authenticated', True):
        return False

    return (
        getattr(actor, 'is_superuser', False)
        or getattr(actor, 'role', None) in MANAGEMENT_ROLES
    )


def _get_days_set(days):
    """
    تبدیل مقدار روزهای کلاس به مجموعه‌ای از روزهای هفته.

    مثال:
    sat_mon -> {'sat', 'mon'}
    wed     -> {'wed'}
    """

    day_mapping = {
        'sat_mon': {'sat', 'mon'},
        'sun_tue': {'sun', 'tue'},
        'sat': {'sat'},
        'sun': {'sun'},
        'mon': {'mon'},
        'tue': {'tue'},
        'wed': {'wed'},
        'thu': {'thu'},
    }

    return day_mapping.get(days, {days})


def _has_schedule_conflict(student, offering):
    """
    بررسی تداخل زمانی کلاس با درس‌های فعال دانشجو.
    """

    if not offering.start_time or not offering.end_time:
        return False

    current_days = _get_days_set(offering.days)

    other_enrollments = Enrollment.objects.filter(
        student=student,
        offering__term=offering.term,
        status='registered',
    ).exclude(
        offering=offering
    ).select_related('offering')

    for enrollment in other_enrollments:
        other = enrollment.offering

        if not other.start_time or not other.end_time:
            continue

        other_days = _get_days_set(other.days)

        if not current_days.intersection(other_days):
            continue

        if (
            offering.start_time < other.end_time
            and other.start_time < offering.end_time
        ):
            return True

    return False


def _has_exam_conflict(student, offering):
    """
    بررسی تداخل تاریخ و ساعت امتحان.
    """

    if not offering.exam_date:
        return False

    other_enrollments = Enrollment.objects.filter(
        student=student,
        offering__term=offering.term,
        status='registered',
        offering__exam_date=offering.exam_date,
    ).exclude(
        offering=offering
    ).select_related('offering')

    for enrollment in other_enrollments:
        other = enrollment.offering

        if (
            offering.exam_time is None
            or other.exam_time is None
            or offering.exam_time == other.exam_time
        ):
            return True

    return False


def _has_missing_prerequisites(student, course):
    """
    بررسی گذراندن تمام پیش‌نیازهای درس.

    قبولی در پیش‌نیاز با یکی از دو شرط پذیرفته می‌شود:
    1. وضعیت Enrollment برابر passed باشد.
    2. نمره حداقل 10 باشد.
    """

    prerequisites = course.prerequisites.all()

    if not prerequisites.exists():
        return False

    passed_courses = Enrollment.objects.filter(
        student=student,
        offering__course__in=prerequisites,
    ).filter(
        Q(status='passed') | Q(grade__gte=10)
    ).values_list(
        'offering__course_id',
        flat=True
    ).distinct()

    passed_course_ids = set(passed_courses)

    required_course_ids = set(
        prerequisites.values_list('id', flat=True)
    )

    return not required_course_ids.issubset(passed_course_ids)


def get_term_management_summary(term):
    """
    محاسبه آمار کلی ترم برای داشبورد آموزش.

    خروجی شامل کلیدهای:
    total_students
    total_offerings
    ungraded_offerings
    total_registered_units
    no_professor_offerings
    """

    empty_result = {
        'total_students': 0,
        'total_offerings': 0,
        'ungraded_offerings': 0,
        'total_registered_units': 0,
        'no_professor_offerings': 0,
    }

    if term is None:
        return empty_result

    offerings_qs = CourseOffering.objects.filter(
        term=term
    )

    enrollments_qs = Enrollment.objects.filter(
        offering__term=term
    ).exclude(
        status='dropped'
    )

    # تعداد دانشجویان یکتا با ثبت‌نام غیرحذف‌شده
    total_students = enrollments_qs.values(
        'student_id'
    ).distinct().count()

    # تعداد کلاس‌هایی که حداقل یک دانشجوی ثبت‌نام‌شده بدون نمره دارند
    ungraded_offerings = offerings_qs.filter(
        enrollments__status='registered',
        enrollments__grade__isnull=True,
    ).distinct().count()

    # مجموع واحدهای ثبت‌نام‌شده غیرحذف‌شده
    total_units = enrollments_qs.aggregate(
        total=Sum('offering__course__credits')
    )['total'] or 0

    return {
        'total_students': total_students,
        'total_offerings': offerings_qs.count(),
        'ungraded_offerings': ungraded_offerings,
        'total_registered_units': total_units,
        'no_professor_offerings': offerings_qs.filter(
            professor__isnull=True
        ).count(),
    }


@transaction.atomic
def manual_enroll_student(
    actor,
    student,
    offering,
    override_rules=False,
    reason=''
):
    """
    اخذ دستی درس برای دانشجو توسط مسئول آموزش یا مدیرگروه.

    در حالت عادی:
    - بررسی فعال بودن ترم و باز بودن انتخاب واحد
    - بررسی درس تکراری
    - بررسی ظرفیت
    - بررسی پیش‌نیاز
    - بررسی تداخل زمانی
    - بررسی تداخل امتحان

    در حالت override:
    - ثبت دلیل اجباری است.
    - قوانین عادی قابل چشم‌پوشی هستند.
    - رکورد حذف‌شده قبلی دوباره فعال می‌شود.
    """

    # بررسی دسترسی کاربر
    if not _has_management_access(actor):
        return False, 'شما مجوز انجام این عملیات را ندارید.'

    # دلیل برای ثبت استثنا اجباری است.
    if override_rules:
        if not isinstance(reason, str) or len(reason.strip()) < 5:
            return False, (
                'برای ثبت اخذ استثنایی، وارد کردن دلیل '
                'حداقل ۵ کاراکتری الزامی است.'
            )

    # قفل ارائه درس برای جلوگیری از ثبت هم‌زمان بیش از ظرفیت
    try:
        offering = CourseOffering.objects.select_for_update().get(
            pk=offering.pk
        )
    except (CourseOffering.DoesNotExist, AttributeError):
        return False, 'ارائه درس موردنظر پیدا نشد.'

    # پیدا کردن سابقه همین دانشجو در همین ارائه
    enrollment = Enrollment.objects.select_for_update().filter(
        student=student,
        offering=offering,
    ).first()

    # اگر همین ارائه قبلاً فعال بوده، ثبت دوباره مجاز نیست.
    if enrollment and enrollment.status != 'dropped':
        return False, 'این دانشجو قبلاً این درس را اخذ کرده است.'

    # قوانین عادی فقط وقتی override خاموش است اجرا می‌شوند.
    if not override_rules:

        # بررسی باز بودن ترم
        if not offering.term.is_active or not offering.term.registration_open:
            return False, 'انتخاب واحد این ترم بسته است.'

        # بررسی اخذ درس مشابه در همین ترم
        duplicate_course = Enrollment.objects.filter(
            student=student,
            offering__term=offering.term,
            offering__course=offering.course,
            status='registered',
        ).exclude(
            offering=offering
        ).exists()

        if duplicate_course:
            return False, (
                'این دانشجو قبلاً این درس را در همین ترم اخذ کرده است.'
            )

        # بررسی ظرفیت کلاس
        registered_count = Enrollment.objects.filter(
            offering=offering,
            status='registered',
        ).count()

        if registered_count >= offering.capacity:
            return False, 'ظرفیت این کلاس تکمیل شده است.'

        # بررسی پیش‌نیازها
        if _has_missing_prerequisites(student, offering.course):
            return False, 'دانشجو پیش‌نیازهای این درس را نگذرانده است.'

        # بررسی تداخل زمانی کلاس
        if _has_schedule_conflict(student, offering):
            return False, 'زمان برگزاری این کلاس با درس دیگری تداخل دارد.'

        # بررسی تداخل امتحان
        if _has_exam_conflict(student, offering):
            return False, 'زمان امتحان این درس با امتحان درس دیگری تداخل دارد.'

    # اگر قبلاً رکورد حذف‌شده وجود داشته، دوباره فعالش می‌کنیم.
    if enrollment:
        enrollment.status = 'registered'
        enrollment.grade = None

        enrollment.save(
            update_fields=['status', 'grade', 'updated_at']
        )

    else:
        Enrollment.objects.create(
            student=student,
            offering=offering,
            status='registered',
        )

    return True, 'درس با موفقیت برای دانشجو ثبت شد.'


@transaction.atomic
def manual_drop_enrollment(actor, enrollment_id, reason=''):
    """
    حذف دستی درس توسط مسئول آموزش یا مدیرگروه.
    """

    # بررسی دسترسی
    if not _has_management_access(actor):
        return False, 'شما مجوز انجام این عملیات را ندارید.'

    try:
        enrollment = Enrollment.objects.select_for_update().get(
            pk=enrollment_id
        )

    except Enrollment.DoesNotExist:
        return False, 'رکورد انتخاب واحد پیدا نشد.'

    # جلوگیری از حذف دوباره
    if enrollment.status == 'dropped':
        return False, 'این درس قبلاً حذف شده است.'

    enrollment.status = 'dropped'

    enrollment.save(
        update_fields=['status', 'updated_at']
    )

    return True, 'درس با موفقیت حذف شد.'


@transaction.atomic
def update_offering_settings(
    actor,
    offering,
    professor=None,
    capacity=None
):
    """
    تغییر سریع استاد یا ظرفیت یک کلاس.
    """

    # بررسی دسترسی
    if not _has_management_access(actor):
        return False, 'شما مجوز انجام این عملیات را ندارید.'

    try:
        offering = CourseOffering.objects.select_for_update().get(
            pk=offering.pk
        )

    except (CourseOffering.DoesNotExist, AttributeError):
        return False, 'ارائه درس موردنظر پیدا نشد.'

    update_fields = []

    # تغییر استاد
    if professor is not None:

        if getattr(professor, 'role', None) != 'professor':
            return False, 'کاربر انتخاب‌شده نقش استاد ندارد.'

        offering.professor = professor
        update_fields.append('professor')

    # تغییر ظرفیت
    if capacity is not None:

        if isinstance(capacity, bool) or not isinstance(capacity, int):
            return False, 'ظرفیت کلاس باید عدد صحیح باشد.'

        if capacity < 0:
            return False, 'ظرفیت کلاس نمی‌تواند منفی باشد.'

        # تعداد دانشجویان فعال کلاس
        active_students = Enrollment.objects.filter(
            offering=offering,
            status='registered',
        ).count()

        if capacity < active_students:
            return False, (
                'ظرفیت جدید نمی‌تواند کمتر از تعداد '
                'دانشجویان ثبت‌نام‌شده باشد.'
            )

        offering.capacity = capacity
        update_fields.append('capacity')

    if not update_fields:
        return False, 'هیچ تغییری برای ذخیره ارسال نشده است.'

    offering.save(
        update_fields=update_fields
    )

    return True, 'اطلاعات کلاس با موفقیت به‌روزرسانی شد.'