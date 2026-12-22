from datetime import date, time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.academics.models import Course, CourseOffering, Term
from apps.enrollment.models import Enrollment
from apps.enrollment.services import enroll_student_in_offering, drop_student_enrollment
from apps.finance.models import PaymentTransaction, TermTuitionConfig
from apps.finance.services import (
    create_simulated_payment,
    get_student_term_financial_summary,
)
from apps.management.services import (
    manual_drop_enrollment,
    manual_enroll_student,
    update_offering_settings,
)
from apps.professor.services import (
    get_offering_grade_stats,
    submit_offering_grades,
)

User = get_user_model()


class CoreTestDataMixin:
    """داده‌های پایه مشترک تست‌ها."""

    def setUp(self):
        super().setUp()
        self.term = Term.objects.create(
            name='ترم تست فاز ۷',
            code='T701',
            is_active=True,
            registration_open=True,
        )
        self.student = User.objects.create_user(
            username='phase7_student',
            password='test-pass-123',
            role='student',
        )
        self.professor = User.objects.create_user(
            username='phase7_professor',
            password='test-pass-123',
            role='professor',
        )
        self.registrar = User.objects.create_user(
            username='phase7_registrar',
            password='test-pass-123',
            role='registrar',
        )
        self._course_number = 0

    def make_course(self, title=None, credits=3, prerequisites=None):
        self._course_number += 1
        course = Course.objects.create(
            code=f'P7-{self._course_number:03d}',
            title=title or f'درس تست {self._course_number}',
            credits=credits,
            department='مهندسی کامپیوتر',
        )
        if prerequisites:
            course.prerequisites.set(prerequisites)
        return course

    def make_offering(
        self,
        course=None,
        group_number=1,
        capacity=30,
        days='sat_mon',
        start_time=None,
        end_time=None,
        exam_date=None,
        exam_time=None,
    ):
        course = course or self.make_course()
        return CourseOffering.objects.create(
            term=self.term,
            course=course,
            professor=self.professor,
            group_number=group_number,
            capacity=capacity,
            days=days,
            start_time=start_time,
            end_time=end_time,
            exam_date=exam_date,
            exam_time=exam_time,
        )


class EnrollmentServiceTests(CoreTestDataMixin, TestCase):
    def test_rejects_full_capacity(self):
        offering = self.make_offering(capacity=1)
        other_student = User.objects.create_user(
            username='phase7_other_student', role='student'
        )
        Enrollment.objects.create(student=other_student, offering=offering)

        success, message = enroll_student_in_offering(self.student, offering)

        self.assertFalse(success)
        self.assertIn('ظرفیت', message)
        self.assertFalse(
            Enrollment.objects.filter(student=self.student, offering=offering).exists()
        )

    def test_rejects_class_schedule_conflict(self):
        existing = self.make_offering(
            days='sat_mon',
            start_time=time(8, 0),
            end_time=time(10, 0),
        )
        Enrollment.objects.create(student=self.student, offering=existing)
        conflicting = self.make_offering(
            group_number=2,
            days='sat',
            start_time=time(9, 0),
            end_time=time(11, 0),
        )

        success, message = enroll_student_in_offering(self.student, conflicting)

        self.assertFalse(success)
        self.assertIn('تداخل', message)

    def test_rejects_exam_conflict(self):
        exam_day = date(2027, 2, 10)
        existing = self.make_offering(
            exam_date=exam_day, exam_time=time(9, 0)
        )
        Enrollment.objects.create(student=self.student, offering=existing)
        conflicting = self.make_offering(
            group_number=2, exam_date=exam_day, exam_time=time(9, 0)
        )

        success, message = enroll_student_in_offering(self.student, conflicting)

        self.assertFalse(success)
        self.assertIn('امتحان', message)

    def test_rejects_missing_prerequisite(self):
        prerequisite = self.make_course(title='پیش‌نیاز')
        advanced = self.make_course(
            title='درس پیشرفته', prerequisites=[prerequisite]
        )
        offering = self.make_offering(course=advanced)

        success, message = enroll_student_in_offering(self.student, offering)

        self.assertFalse(success)
        self.assertIn('پیش‌نیاز', message)

class FinanceServiceTests(CoreTestDataMixin, TestCase):
    def test_tuition_calculation_and_partial_then_full_payment(self):
        offering = self.make_offering()
        Enrollment.objects.create(student=self.student, offering=offering)
        TermTuitionConfig.objects.create(
            term=self.term,
            fixed_fee=100000,
            per_unit_fee=20000,
        )

        summary = get_student_term_financial_summary(self.student, self.term)
        self.assertEqual(summary['taken_units'], 3)
        self.assertEqual(summary['fixed_fee'], 100000)
        self.assertEqual(summary['variable_fee'], 60000)
        self.assertEqual(summary['total_tuition'], 160000)
        self.assertEqual(summary['remaining_debt'], 160000)

        success, _ = create_simulated_payment(self.student, self.term, 60000)
        self.assertTrue(success)
        summary = get_student_term_financial_summary(self.student, self.term)
        self.assertEqual(summary['total_paid'], 60000)
        self.assertEqual(summary['remaining_debt'], 100000)

        success, _ = create_simulated_payment(self.student, self.term, 100000)
        self.assertTrue(success)
        summary = get_student_term_financial_summary(self.student, self.term)
        self.assertEqual(summary['remaining_debt'], 0)
        self.assertEqual(summary['total_paid'], 160000)

    def test_rejects_payment_above_remaining_debt(self):
        TermTuitionConfig.objects.create(
            term=self.term, fixed_fee=50000, per_unit_fee=0
        )


        success, message = create_simulated_payment(
            self.student, self.term, 50001
        )

        self.assertFalse(success)
        self.assertIn('بیشتر', message)
        self.assertFalse(
            PaymentTransaction.objects.filter(student=self.student).exists()
        )


class ProfessorGradeServiceTests(CoreTestDataMixin, TestCase):
    def test_bulk_grade_submission_accepts_persian_digits_and_sets_status(self):
        offering = self.make_offering()
        passed = Enrollment.objects.create(
            student=self.student, offering=offering
        )
        failed_student = User.objects.create_user(
            username='phase7_failed_student', role='student'
        )
        failed = Enrollment.objects.create(
            student=failed_student, offering=offering
        )

        success, _ = submit_offering_grades(
            self.professor,
            offering,
            {
                str(passed.pk): '۱۸.۵۰',
                str(failed.pk): '۹.۷۵',
            },
        )

        self.assertTrue(success)
        passed.refresh_from_db()
        failed.refresh_from_db()
        self.assertEqual(passed.grade, Decimal('18.50'))
        self.assertEqual(passed.status, 'passed')
        self.assertEqual(failed.grade, Decimal('9.75'))
        self.assertEqual(failed.status, 'failed')

        stats = get_offering_grade_stats(offering)
        self.assertEqual(stats['graded_count'], 2)
        self.assertEqual(stats['passed_count'], 1)
        self.assertEqual(stats['failed_count'], 1)
        self.assertEqual(stats['average_grade'], Decimal('14.13'))

    def test_rejects_grade_outside_zero_to_twenty_without_partial_save(self):
        offering = self.make_offering()
        first = Enrollment.objects.create(
            student=self.student, offering=offering
        )
        second_student = User.objects.create_user(
            username='phase7_grade_student2', role='student'
        )
        second = Enrollment.objects.create(
            student=second_student, offering=offering
        )

        success, message = submit_offering_grades(
            self.professor,
            offering,
            {str(first.pk): '۱۸', str(second.pk): '۲۰.۵'},
        )

        self.assertFalse(success)
        self.assertIn('۰ تا ۲۰', message)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertIsNone(first.grade)
        self.assertIsNone(second.grade)


class ManagementServiceTests(CoreTestDataMixin, TestCase):
    def test_manual_enroll_without_override_obeys_capacity(self):
        offering = self.make_offering(capacity=1)
        other_student = User.objects.create_user(
            username='phase7_management_other', role='student'
        )
        Enrollment.objects.create(student=other_student, offering=offering)

        success, message = manual_enroll_student(
            self.registrar, self.student, offering, override_rules=False
        )

        self.assertFalse(success)
        self.assertIn('ظرفیت', message)

    def test_manual_enroll_override_rejects_empty_or_short_reason(self):
        offering = self.make_offering(capacity=0)

        for reason in ('', 'نه'):
            success, message = manual_enroll_student(
                self.registrar,
                self.student,
                offering,
                override_rules=True,
                reason=reason,
            )
            self.assertFalse(success)
            self.assertIn('دلیل', message)

        self.assertFalse(
            Enrollment.objects.filter(student=self.student, offering=offering).exists()
        )

    def test_manual_enroll_override_accepts_valid_reason(self):
        offering = self.make_offering(capacity=0)

        success, _ = manual_enroll_student(
            self.registrar,
            self.student,
            offering,
            override_rules=True,
            reason='مجوز ثبت‌نام ویژه',
        )

        self.assertTrue(success)
        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student,
                offering=offering,
                status='registered',
            ).exists()
        )

    def test_manual_drop_and_update_capacity_guard(self):
        offering = self.make_offering(capacity=5)
        enrollment = Enrollment.objects.create(
            student=self.student, offering=offering
        )

        success, _ = manual_drop_enrollment(
            self.registrar, enrollment.pk, reason='حذف به درخواست دانشجو'
        )
        self.assertTrue(success)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, 'dropped')

        # یک ثبت‌نام فعال برای سنجش محدودیت ظرفیت ایجاد می‌کنیم.
        active_student = User.objects.create_user(
            username='phase7_active_student', role='student'
        )
        active = Enrollment.objects.create(
            student=active_student, offering=offering
        )

        success, message = update_offering_settings(
            self.registrar, offering, capacity=0
        )
        self.assertFalse(success)
        self.assertIn('ظرفیت', message)

        success, _ = update_offering_settings(
            self.registrar, offering, capacity=2
        )
        self.assertTrue(success)
        offering.refresh_from_db()
        self.assertEqual(offering.capacity, 2)
