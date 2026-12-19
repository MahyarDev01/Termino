from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

# ==============================================================================
# راهنمای تکمیل دکوراتورهای دسترسی - فاز ۶ (آدرینا)
# برنچ: adrina/06-roles-and-registrar-services
#
# قرارداد نقش‌ها در CustomUser.role:
# - 'student'         : دانشجو
# - 'professor'       : استاد
# - 'registrar'       : مسئول آموزش
# - 'department_head' : مدیرگروه
# - is_superuser=True : دسترسی کامل ادمین سیستم
#
# نکات مهم:
# 1. همیشه از @login_required استفاده کن تا کاربر لاگین‌نشده به صفحه لاگین برود.
# 2. از @wraps(view_func) استفاده کن تا متادیتای ویو حفظ شود.
# 3. در صورت نداشتن مجوز، پیام خطای مناسب با messages.error ثبت کن (برای Toast)
#    و به مسیر امن برگردان ('professor:my_courses' برای استاد، 'home' برای بقیه).
# ==============================================================================


def _deny_redirect(request, message_text):
    messages.error(request, message_text)
    if getattr(request.user, 'role', None) == 'professor' and not request.user.is_superuser:
        return redirect('professor:my_courses')
    return redirect('home')


def registrar_required(view_func):
    """اجازه دسترسی به مسئول آموزش، مدیرگروه و سوپریوزر."""
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        role = getattr(request.user, 'role', None)
        if role not in ('registrar', 'department_head') and not request.user.is_superuser:
            return _deny_redirect(request, 'شما مجوز دسترسی به میز کار آموزش را ندارید.')
        return view_func(request, *args, **kwargs)
    return _wrapped


def department_head_required(view_func):
    """اجازه دسترسی اختصاصی به مدیرگروه و سوپریوزر."""
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        role = getattr(request.user, 'role', None)
        if role != 'department_head' and not request.user.is_superuser:
            return _deny_redirect(request, 'شما مجوز دسترسی به پنل مدیرگروه را ندارید.')
        return view_func(request, *args, **kwargs)
    return _wrapped
