from datetime import date, time
from decimal import Decimal
import uuid

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import CustomUser
from apps.academics.models import Course, CourseOffering, Term
from apps.enrollment.models import Enrollment
from apps.finance.models import PaymentTransaction, TermTuitionConfig


class Command(BaseCommand):
    help = 'ساخت داده‌های تستی کامل برای بررسی تمام بخش‌های پرتال ترمینو'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='پاک کردن داده‌های تستی قبلی قبل از ساخت مجدد',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('در حال ساخت داده‌های تستی ترمینو...')

        demo_prof_usernames = ['prof_ahmadi', 'prof_rezayi']
        demo_term_codes = ['4042', '4051']
        demo_course_codes = [
            'COMP101', 'MATH101', 'COMP201', 'COMP202',
            'COMP301', 'COMP302', 'COMP401', 'GEN105',
            'COMP405', 'COMP305',
        ]

        if options.get('reset'):
            PaymentTransaction.objects.filter(term__code__in=demo_term_codes).delete()
            Enrollment.objects.filter(offering__term__code__in=demo_term_codes).delete()
            CourseOffering.objects.filter(term__code__in=demo_term_codes).delete()
            TermTuitionConfig.objects.filter(term__code__in=demo_term_codes).delete()
            Term.objects.filter(code__in=demo_term_codes).delete()
            Course.objects.filter(code__in=demo_course_codes).delete()
            CustomUser.objects.filter(username__in=demo_prof_usernames + ['405999999']).delete()
            self.stdout.write(self.style.WARNING('داده‌های تستی قبلی پاک شدند.'))

        # ۱. ساخت اساتید نمونه
        prof1, _ = CustomUser.objects.get_or_create(
            username='prof_ahmadi',
            defaults={
                'first_name': 'دکتر علی',
                'last_name': 'احمدی',
                'role': 'professor',
                'national_code': '1111111111',
                'phone_number': '09121111111',
                'student_or_staff_id': '900101',
            },
        )
        prof1.set_password('123456')
        prof1.save()

        prof2, _ = CustomUser.objects.get_or_create(
            username='prof_rezayi',
            defaults={
                'first_name': 'دکتر سارا',
                'last_name': 'رضایی',
                'role': 'professor',
                'national_code': '2222222222',
                'phone_number': '09122222222',
                'student_or_staff_id': '900102',
            },
        )
        prof2.set_password('123456')
        prof2.save()

        # ۲. ساخت ترم گذشته (برای کارنامه و پیش‌نیازها) و ترم جاری (فعال)
        past_term, _ = Term.objects.update_or_create(
            code='4042',
            defaults={
                'name': 'نیمسال دوم ۱۴۰۴-۱۴۰۵',
                'is_active': False,
                'registration_open': False,
            },
        )

        active_term, _ = Term.objects.update_or_create(
            code='4051',
            defaults={
                'name': 'نیمسال اول ۱۴۰۵-۱۴۰۶',
                'is_active': True,
                'registration_open': True,
            },
        )

        # ۳. تنظیم تعرفه شهریه برای ترم فعال
        TermTuitionConfig.objects.update_or_create(
            term=active_term,
            defaults={
                'fixed_fee': 18500000,      # ۱۸,۵۰۰,۰۰۰ ریال شهریه ثابت
                'per_unit_fee': 3200000,    # ۳,۲۰۰,۰۰۰ ریال هر واحد
            },
        )

        # ۴. ساخت دروس دانشگاهی (همراه با پیش‌نیاز)
        c_mabani, _ = Course.objects.update_or_create(
            code='COMP101',
            defaults={
                'title': 'مبانی برنامه‌نویسی',
                'credits': 3,
                'course_type': 'basic',
                'department': 'مهندسی کامپیوتر',
            },
        )

        c_math1, _ = Course.objects.update_or_create(
            code='MATH101',
            defaults={
                'title': 'ریاضی عمومی ۱',
                'credits': 3,
                'course_type': 'basic',
                'department': 'علوم پایه',
            },
        )

        c_pishrafteh, _ = Course.objects.update_or_create(
            code='COMP201',
            defaults={
                'title': 'برنامه‌نویسی پیشرفته',
                'credits': 3,
                'course_type': 'core',
                'department': 'مهندسی کامپیوتر',
            },
        )
        c_pishrafteh.prerequisites.set([c_mabani])

        c_ds, _ = Course.objects.update_or_create(
            code='COMP202',
            defaults={
                'title': 'ساختمان داده‌ها',
                'credits': 3,
                'course_type': 'core',
                'department': 'مهندسی کامپیوتر',
            },
        )
        c_ds.prerequisites.set([c_pishrafteh])

        c_db, _ = Course.objects.update_or_create(
            code='COMP301',
            defaults={
                'title': 'پایگاه داده‌ها',
                'credits': 3,
                'course_type': 'specialized',
                'department': 'مهندسی کامپیوتر',
            },
        )

        c_os, _ = Course.objects.update_or_create(
            code='COMP302',
            defaults={
                'title': 'سیستم‌های عامل',
                'credits': 3,
                'course_type': 'specialized',
                'department': 'مهندسی کامپیوتر',
            },
        )

        c_web, _ = Course.objects.update_or_create(
            code='COMP401',
            defaults={
                'title': 'مهندسی اینترنت و وب',
                'credits': 3,
                'course_type': 'specialized',
                'department': 'مهندسی کامپیوتر',
            },
        )

        c_andish, _ = Course.objects.update_or_create(
            code='GEN105',
            defaults={
                'title': 'اندیشه اسلامی ۱',
                'credits': 2,
                'course_type': 'general',
                'department': 'معارف اسلامی',
            },
        )

        c_ai, _ = Course.objects.update_or_create(
            code='COMP405',
            defaults={
                'title': 'هوش مصنوعی (تست تکمیل ظرفیت)',
                'credits': 3,
                'course_type': 'specialized',
                'department': 'مهندسی کامپیوتر',
            },
        )

        c_net, _ = Course.objects.update_or_create(
            code='COMP305',
            defaults={
                'title': 'شبکه‌های کامپیوتری (تست تداخل امتحان)',
                'credits': 3,
                'course_type': 'specialized',
                'department': 'مهندسی کامپیوتر',
            },
        )

        # ۵. ارائه‌های ترم گذشته (برای ثبت نمره در کارنامه)
        off_past_mabani, _ = CourseOffering.objects.update_or_create(
            term=past_term,
            course=c_mabani,
            group_number=1,
            defaults={
                'professor': prof1,
                'capacity': 35,
                'days': 'sat_mon',
                'start_time': time(8, 0),
                'end_time': time(9, 30),
                'classroom': 'کلاس ۱۰۲',
            },
        )

        off_past_math, _ = CourseOffering.objects.update_or_create(
            term=past_term,
            course=c_math1,
            group_number=1,
            defaults={
                'professor': prof2,
                'capacity': 40,
                'days': 'sun_tue',
                'start_time': time(10, 0),
                'end_time': time(11, 30),
                'classroom': 'کلاس ۲۰۵',
            },
        )
        # ۶. ارائه‌های ترم جاری (برای انتخاب واحد، برنامه هفتگی و تست قوانین)
        off_pishrafteh, _ = CourseOffering.objects.update_or_create(
            term=active_term,
            course=c_pishrafteh,
            group_number=1,
            defaults={
                'professor': prof1,
                'capacity': 30,
                'days': 'sat_mon',
                'start_time': time(8, 0),
                'end_time': time(9, 30),
                'classroom': 'سایت کامپیوتر ۱',
                'exam_date': date(2027, 1, 15),
                'exam_time': time(9, 0),
            },
        )

        off_db, _ = CourseOffering.objects.update_or_create(
            term=active_term,
            course=c_db,
            group_number=1,
            defaults={
                'professor': prof2,
                'capacity': 25,
                'days': 'sat_mon',
                'start_time': time(10, 0),
                'end_time': time(11, 30),
                'classroom': 'کلاس ۳۰۱',
                'exam_date': date(2027, 1, 18),
                'exam_time': time(9, 0),
            },
        )

        # درس برای تست تداخل زمانی با پایگاه داده‌ها (شنبه و دوشنبه ۱۰ تا ۱۱:۳۰)
        CourseOffering.objects.update_or_create(
            term=active_term,
            course=c_os,
            group_number=1,
            defaults={
                'professor': prof1,
                'capacity': 25,
                'days': 'sat_mon',
                'start_time': time(10, 0),
                'end_time': time(11, 30),
                'classroom': 'کلاس ۳۰۴',
                'exam_date': date(2027, 1, 21),
                'exam_time': time(11, 0),
            },
        )

        # درس آزاد بدون تداخل برای تست اخذ درس
        CourseOffering.objects.update_or_create(
            term=active_term,
            course=c_web,
            group_number=1,
            defaults={
                'professor': prof2,
                'capacity': 20,
                'days': 'sun_tue',
                'start_time': time(13, 30),
                'end_time': time(15, 0),
                'classroom': 'سایت کامپیوتر ۲',
                'exam_date': date(2027, 1, 24),
                'exam_time': time(9, 0),
            },
        )

        # درس با پیش‌نیاز پاس‌نشده (ساختمان داده‌ها نیازمند برنامه‌نویسی پیشرفته است)
        CourseOffering.objects.update_or_create(
            term=active_term,
            course=c_ds,
            group_number=1,
            defaults={
                'professor': prof1,
                'capacity': 25,
                'days': 'wed',
                'start_time': time(8, 0),
                'end_time': time(11, 0),
                'classroom': 'کلاس ۲۰۱',
                'exam_date': date(2027, 1, 27),
                'exam_time': time(9, 0),
            },
        )

        # درس عمومی
        CourseOffering.objects.update_or_create(
            term=active_term,
            course=c_andish,
            group_number=1,
            defaults={
                'professor': prof2,
                'capacity': 45,
                'days': 'thu',
                'start_time': time(10, 0),
                'end_time': time(12, 0),
                'classroom': 'تالار اندیشه',
                'exam_date': date(2027, 1, 30),
                'exam_time': time(14, 0),
            },
        )

        # ارائه درس با ظرفیت ۱ برای تست تکمیل ظرفیت
        off_full, _ = CourseOffering.objects.update_or_create(
            term=active_term,
            course=c_ai,
            group_number=1,
            defaults={
                'professor': prof1,
                'capacity': 1,
                'days': 'wed',
                'start_time': time(13, 0),
                'end_time': time(15, 0),
                'classroom': 'کلاس ۱۰۵',
                'exam_date': date(2027, 2, 2),
                'exam_time': time(9, 0),
            },
        )

        # ارائه درس با تاریخ و ساعت امتحان تکراری با پایگاه داده‌ها (2027/01/18 ساعت 9:00)
        CourseOffering.objects.update_or_create(
            term=active_term,
            course=c_net,
            group_number=1,
            defaults={
                'professor': prof2,
                'capacity': 30,
                'days': 'thu',
                'start_time': time(8, 0),
                'end_time': time(10, 0),
                'classroom': 'کلاس ۲۰۸',
                'exam_date': date(2027, 1, 18),
                'exam_time': time(9, 0),
            },
        )

        # ۷. دانشجوی فرضی برای پر کردن ظرفیت درس هوش مصنوعی
        dummy_student, _ = CustomUser.objects.get_or_create(
            username='405999999',
            defaults={
                'first_name': 'دانشجوی',
                'last_name': 'تست ظرفیت',
                'role': 'student',
                'national_code': '9999999999',
                'phone_number': '09129999999',
                'student_or_staff_id': '405999999',
            },
        )
        dummy_student.set_password('123456')
        dummy_student.save()

        Enrollment.objects.update_or_create(
            student=dummy_student,
            offering=off_full,
            defaults={'status': 'registered'},
        )

        # ۸. اعمال داده‌های کارنامه، انتخاب واحد و پرداخت روی تمام کاربران دانشجو
        students = list(CustomUser.objects.filter(role='student').exclude(username='405999999'))
        if not students:
            student, _ = CustomUser.objects.get_or_create(
                username='405123456',
                defaults={
                    'first_name': 'مهیار',
                    'last_name': 'دانشجو',
                    'role': 'student',
                    'national_code': '0012345678',
                    'phone_number': '09120000000',
                    'student_or_staff_id': '405123456',
                },
            )
            student.set_password('123456')
            student.save()
            students = [student]

        for st in students:
            Enrollment.objects.update_or_create(
                student=st,
                offering=off_past_mabani,
                defaults={'status': 'passed', 'grade': Decimal('18.25')},
            )
            Enrollment.objects.update_or_create(
                student=st,
                offering=off_past_math,
                defaults={'status': 'passed', 'grade': Decimal('15.50')},
            )
            Enrollment.objects.update_or_create(
                student=st,
                offering=off_pishrafteh,
                defaults={'status': 'registered', 'grade': None},
            )
            Enrollment.objects.update_or_create(
                student=st,
                offering=off_db,
                defaults={'status': 'registered', 'grade': None},
            )

            if not PaymentTransaction.objects.filter(student=st, term=active_term).exists():
                PaymentTransaction.objects.create(
                    student=st,
                    term=active_term,
                    amount=15000000,  # ۱۵,۰۰۰,۰۰۰ ریال پرداخت شده
                    tracking_code=uuid.uuid4().hex[:12].upper(),
                    status='paid',
                )

        self.stdout.write(self.style.SUCCESS('✅ دیتابیس تستی با موفقیت پر شد!'))
        self.stdout.write('   - ترم گذشته (با نمرات کارنامه) و ترم فعال ساخته شد.')
        self.stdout.write('   - ارائه‌های متنوع (شامل پیش‌نیاز، تداخل زمانی، تداخل امتحان و تکمیل ظرفیت) اضافه شد.')
        self.stdout.write('   - تعرفه شهریه و یک تراکنش پرداخت نمونه ثبت شد.')