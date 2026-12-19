from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Count, Q, Avg

from apps.academics.models import CourseOffering
from apps.enrollment.models import Enrollment


# ==============================================================================
# منطق کلاس‌های استاد و نمره‌دهی - فاز پنجم
# ==============================================================================


def get_professor_term_offerings(professor, term):
    """
    دریافت کلاس‌های استاد در یک ترم مشخص
    همراه با تعداد دانشجویان هر کلاس بر اساس وضعیت ثبت‌نام.
    """

    offerings = CourseOffering.objects.filter(
        professor=professor,
        term=term
    ).select_related(
        'course',
        'term'
    ).annotate(
        registered_count=Count(
            'enrollments',
            filter=Q(enrollments__status='registered')
        ),
        passed_count=Count(
            'enrollments',
            filter=Q(enrollments__status='passed')
        ),
        failed_count=Count(
            'enrollments',
            filter=Q(enrollments__status='failed')
        )
    )

    return offerings


# ==============================================================================


def get_offering_grade_stats(offering):
    """
    محاسبه آمار نمرات دانشجویان یک کلاس.

    خروجی:
    total_students: تعداد کل دانشجویان فعال کلاس
    graded_count: تعداد دانشجویانی که نمره دارند
    passed_count: تعداد قبول‌شده‌ها
    failed_count: تعداد مردودشده‌ها
    average_grade: میانگین نمرات
    """

    enrollments = Enrollment.objects.filter(
        offering=offering
    ).exclude(
        status='dropped'
    )

    stats = enrollments.aggregate(
        total_students=Count('id'),
        graded_count=Count(
            'id',
            filter=Q(grade__isnull=False)
        ),
        passed_count=Count(
            'id',
            filter=Q(status='passed')
        ),
        failed_count=Count(
            'id',
            filter=Q(status='failed')
        ),
        average_grade=Avg('grade')
    )

    return {
        'total_students': stats['total_students'] or 0,
        'graded_count': stats['graded_count'] or 0,
        'passed_count': stats['passed_count'] or 0,
        'failed_count': stats['failed_count'] or 0,
        'average_grade': stats['average_grade']
    }


# ==============================================================================


@transaction.atomic
def submit_offering_grades(professor, offering, grades_dict):
    """
    ثبت گروهی نمرات دانشجویان یک کلاس.

    ورودی:
        grades_dict = {
            enrollment_id: raw_grade_str
        }

    قوانین:
        - فقط استاد همان کلاس یا مدیر سیستم اجازه ثبت نمره دارد.
        - نمره باید بین ۰ تا ۲۰ باشد.
        - حداکثر دو رقم اعشار مجاز است.
        - ارقام فارسی و عربی پشتیبانی می‌شوند.
        - نمره ۱۰ یا بیشتر: قبول
        - نمره کمتر از ۱۰: مردود
        - نمره خالی: وضعیت ثبت‌نام عادی
    """

    # بررسی مالکیت کلاس
    if (
        offering.professor != professor
        and not getattr(professor, 'is_superuser', False)
    ):
        return False, 'شما اجازه ثبت نمرات این کلاس را ندارید.'

    # تبدیل ارقام فارسی و عربی به انگلیسی
    digit_map = str.maketrans(
        '۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩',
        '01234567890123456789'
    )

    prepared_grades = []

    # دریافت ثبت‌نام‌های متعلق به همین کلاس
    enrollments = Enrollment.objects.filter(
        offering=offering,
        id__in=grades_dict.keys()
    )

    enrollment_map = {
        str(enrollment.id): enrollment
        for enrollment in enrollments
    }

    # اعتبارسنجی تمام نمرات قبل از ذخیره
    for enrollment_id, raw_grade in grades_dict.items():

        enrollment = enrollment_map.get(str(enrollment_id))

        # فقط ثبت‌نام‌های متعلق به همین کلاس بررسی می‌شوند
        if enrollment is None:
            continue

        raw_grade = str(raw_grade or '').strip()
        raw_grade = raw_grade.translate(digit_map)

        # اگر نمره خالی باشد
        if not raw_grade:
            prepared_grades.append(
                (enrollment, None, 'registered')
            )
            continue

        # تبدیل نمره به Decimal
        try:
            grade = Decimal(raw_grade)

        except (InvalidOperation, ValueError):
            return False, 'لطفاً نمره معتبر وارد کنید.'

        # جلوگیری از مقادیر نامعتبر مانند NaN و Infinity
        if not grade.is_finite():
            return False, 'نمره باید بین ۰ تا ۲۰ باشد.'

        # بررسی بازه نمره
        if grade < Decimal('0') or grade > Decimal('20'):
            return False, 'نمره باید بین ۰ تا ۲۰ باشد.'

        # بررسی تعداد رقم اعشار
        if grade.as_tuple().exponent < -2:
            return False, 'نمره باید حداکثر دو رقم اعشار داشته باشد.'

        # تعیین وضعیت دانشجو
        if grade >= Decimal('10.00'):
            status = 'passed'
        else:
            status = 'failed'

        prepared_grades.append(
            (enrollment, grade, status)
        )

    # ذخیره نمرات پس از اعتبارسنجی کامل
    for enrollment, grade, status in prepared_grades:

        enrollment.grade = grade
        enrollment.status = status

        enrollment.save(
            update_fields=['grade', 'status']
        )

    return True, 'نمرات دانشجویان با موفقیت ثبت و نهایی شد.'
