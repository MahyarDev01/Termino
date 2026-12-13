from django.db import transaction
from .models import Enrollment


def _get_offering_days(offering):
    """
    تبدیل روزهای کلاس به مجموعه‌ای از روزها.
    برای مثال sat_mon یعنی شنبه و دوشنبه.
    """
    day_groups = {
        'sat_mon': {'sat', 'mon'},
        'sun_tue': {'sun', 'tue'},
    }

    return day_groups.get(offering.days, {offering.days})


def _has_class_overlap(student, offering):
    """
    بررسی تداخل روز و ساعت کلاس با درس‌های اخذشده دانشجو.
    """
    if not offering.start_time or not offering.end_time:
        return False

    new_days = _get_offering_days(offering)

    enrollments = Enrollment.objects.filter(
        student=student,
        status='registered',
        offering__term=offering.term
    ).select_related('offering')

    for enrollment in enrollments:
        existing = enrollment.offering

        if existing.pk == offering.pk:
            continue

        if not existing.start_time or not existing.end_time:
            continue

        existing_days = _get_offering_days(existing)

        # بررسی مشترک بودن روزهای کلاس
        if not new_days.intersection(existing_days):
            continue

        # بررسی تداخل ساعت کلاس‌ها
        if (
            offering.start_time < existing.end_time
            and existing.start_time < offering.end_time
        ):
            return True

    return False


def _has_exam_overlap(student, offering):
    """
    بررسی تداخل تاریخ و ساعت امتحان.
    """
    if not offering.exam_date:
        return False

    enrollments = Enrollment.objects.filter(
        student=student,
        status='registered',
        offering__term=offering.term
    ).select_related('offering')

    for enrollment in enrollments:
        existing = enrollment.offering

        if existing.pk == offering.pk:
            continue

        if existing.exam_date != offering.exam_date:
            continue

        # اگر ساعت یکی از امتحان‌ها مشخص نباشد،
        # برای جلوگیری از تداخل احتمالی، همان تاریخ را تداخل در نظر می‌گیریم.
        if not offering.exam_time or not existing.exam_time:
            return True

        if offering.exam_time == existing.exam_time:
            return True

    return False


@transaction.atomic
def enroll_student_in_offering(student, offering):
    """
    ثبت‌نام دانشجو در یک درس ارائه‌شده.
    """

    # 1. بررسی فعال بودن ترم و باز بودن انتخاب واحد
    if not offering.term.is_active:
        return False, 'ترم موردنظر فعال نیست.'

    if not offering.term.registration_open:
        return False, 'مهلت انتخاب واحد به پایان رسیده است.'

    # 2. جلوگیری از اخذ تکراری یک درس در همان ترم
    duplicate = Enrollment.objects.filter(
        student=student,
        offering__course=offering.course,
        offering__term=offering.term,
        status='registered'
    ).exists()

    if duplicate:
        return False, 'این درس را قبلاً در این ترم اخذ کرده‌اید.'

    # پیدا کردن انتخاب واحد قبلی همین گروه برای فعال‌سازی مجدد
    previous_enrollment = Enrollment.objects.filter(
        student=student,
        offering=offering
    ).first()

    # 3. بررسی ظرفیت کلاس
    registered_count = Enrollment.objects.filter(
        offering=offering,
        status='registered'
    ).count()

    if registered_count >= offering.capacity:
        return False, 'ظرفیت این کلاس تکمیل شده است.'

    # 4. بررسی پیش‌نیازهای درس
    prerequisites = offering.course.prerequisites.all()

    for prerequisite in prerequisites:
        passed = Enrollment.objects.filter(
            student=student,
            offering__course=prerequisite,
            status='passed'
        ).exists()

        if not passed:
            return False, (
                f'ابتدا باید درس پیش‌نیاز «{prerequisite.title}» را پاس کنید.'
            )

    # 5. بررسی تداخل برنامه کلاسی
    if _has_class_overlap(student, offering):
        return False, 'برنامه کلاسی این درس با درس دیگری تداخل دارد.'

    # 6. بررسی تداخل امتحان
    if _has_exam_overlap(student, offering):
        return False, 'تاریخ یا ساعت امتحان این درس با درس دیگری تداخل دارد.'

    # 7. ثبت انتخاب واحد یا فعال‌سازی مجدد انتخاب واحد قبلی
    if previous_enrollment:
        previous_enrollment.status = 'registered'
        previous_enrollment.save(update_fields=['status', 'updated_at'])
    else:
        Enrollment.objects.create(
            student=student,
            offering=offering,
            status='registered'
        )

    return True, 'درس با موفقیت اخذ شد.'


def drop_student_enrollment(student, enrollment_id):
    """
    حذف انتخاب واحد دانشجو.
    """

    # پیدا کردن انتخاب واحد متعلق به همین دانشجو
    enrollment = Enrollment.objects.filter(
        student=student,
        pk=enrollment_id
    ).select_related('offering__term').first()

    if not enrollment:
        return False, 'درس انتخاب‌شده پیدا نشد.'

    # بررسی باز بودن مهلت حذف و اضافه
    if not enrollment.offering.term.registration_open:
        return False, 'مهلت حذف و اضافه به پایان رسیده است.'

    if enrollment.status == 'dropped':
        return False, 'این درس قبلاً حذف شده است.'

    # تغییر وضعیت درس به حذف‌شده
    enrollment.status = 'dropped'
    enrollment.save(update_fields=['status', 'updated_at'])

    return True, 'درس با موفقیت حذف شد.'