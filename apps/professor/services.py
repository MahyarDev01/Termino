from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.db import transaction
from django.db.models import Avg, Count, Q

from apps.academics.models import CourseOffering
from apps.enrollment.models import Enrollment

_DIGIT_MAP = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def get_professor_term_offerings(professor, term):
    """دریافت کلاس‌های استاد در ترم مشخص همراه با آمار وضعیت ثبت‌نام."""
    return (
        CourseOffering.objects.filter(professor=professor, term=term)
        .select_related('course', 'term')
        .annotate(
            registered_count=Count('enrollments', filter=Q(enrollments__status='registered')),
            passed_count=Count('enrollments', filter=Q(enrollments__status='passed')),
            failed_count=Count('enrollments', filter=Q(enrollments__status='failed')),
        )
    )


def get_offering_grade_stats(offering):
    """محاسبه آمار نمرات دانشجویان یک کلاس با میانگین گردشده دو رقمی."""
    enrollments = Enrollment.objects.filter(offering=offering).exclude(status='dropped')

    stats = enrollments.aggregate(
        total_students=Count('id'),
        graded_count=Count('id', filter=Q(grade__isnull=False)),
        passed_count=Count('id', filter=Q(status='passed')),
        failed_count=Count('id', filter=Q(status='failed')),
        average_grade=Avg('grade'),
    )

    avg_raw = stats['average_grade']
    avg_decimal = (
        Decimal(str(avg_raw)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        if avg_raw is not None
        else None
    )

    return {
        'total_students': stats['total_students'] or 0,
        'graded_count': stats['graded_count'] or 0,
        'passed_count': stats['passed_count'] or 0,
        'failed_count': stats['failed_count'] or 0,
        'average_grade': avg_decimal,
    }


@transaction.atomic
def submit_offering_grades(professor, offering, grades_dict):
    """ثبت گروهی نمرات دانشجویان یک کلاس پس از اعتبارسنجی کامل."""
    if offering.professor != professor and not getattr(professor, 'is_superuser', False):
        return False, 'شما اجازه ثبت نمرات این کلاس را ندارید.'

    enrollments = Enrollment.objects.filter(
        offering=offering,
        id__in=grades_dict.keys(),
    ).exclude(status='dropped')
    enrollment_map = {str(enrollment.id): enrollment for enrollment in enrollments}

    prepared_grades = []

    for enrollment_id, raw_grade in grades_dict.items():
        enrollment = enrollment_map.get(str(enrollment_id))
        if enrollment is None:
            continue

        cleaned = str(raw_grade or '').strip().translate(_DIGIT_MAP).replace('٬', '').replace(',', '.')

        if not cleaned:
            prepared_grades.append((enrollment, None, 'registered'))
            continue

        try:
            grade = Decimal(cleaned)
        except (InvalidOperation, ValueError):
            return False, 'لطفاً نمره معتبر وارد کنید.'

        if not grade.is_finite() or grade < Decimal('0') or grade > Decimal('20'):
            return False, 'نمره باید بین ۰ تا ۲۰ باشد.'

        if grade.as_tuple().exponent < -2:
            return False, 'نمره باید حداکثر دو رقم اعشار داشته باشد.'

        status = 'passed' if grade >= Decimal('10.00') else 'failed'
        prepared_grades.append((enrollment, grade.quantize(Decimal('0.01')), status))

    for enrollment, grade, status in prepared_grades:
        enrollment.grade = grade
        enrollment.status = status
        enrollment.save(update_fields=['grade', 'status', 'updated_at'])

    return True, 'نمرات دانشجویان با موفقیت ثبت و نهایی شد.'
