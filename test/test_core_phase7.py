# ==============================================================================
# تست‌های خودکار هسته سرویس‌ها - فاز ۷ (آدرینا)
# برنچ: adrina/07-core-service-tests
#
# قراردادهای کلیدی که نباید تغییر کنند:
# - enroll_student_in_offering / drop_student_enrollment در apps/enrollment/services.py
# - get_student_term_financial_summary / create_simulated_payment در apps/finance/services.py
# - manual_enroll_student / manual_drop_enrollment / update_offering_settings در apps/management/services.py
#
# سناریوهای الزامی:
# 1. ظرفیت پر، تداخل زمانی/امتحانی و پیش‌نیاز ناقص در ثبت‌نام رد شوند.
# 2. پرداخت شهریه مانده بدهی را منفی نکند و بیش از بدهی را رد کند.
# 3. ثبت گروهی نمرات ارقام فارسی را بپذیرد، خارج از 0..20 را رد کند و passed/failed را درست بزند.
# 4. manual_enroll_student با override_rules=True و reason کوتاه/خالی رد شود؛ با reason معتبر ثبت شود.
# ==============================================================================
