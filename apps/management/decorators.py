from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def _deny_redirect(request, message_text):
    """
    نمایش پیام خطای دسترسی و انتقال کاربر به صفحه مناسب.
    """

    messages.error(request, message_text)

    role = getattr(request.user, 'role', None)

    if role == 'professor' and not request.user.is_superuser:
        return redirect('professor:my_courses')

    return redirect('home')


def registrar_required(view_func):
    """
    دسترسی مسئول آموزش، مدیرگروه و سوپریوزر.
    """

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):

        role = getattr(request.user, 'role', None)

        allowed = (
            role in ('registrar', 'department_head')
            or request.user.is_superuser
        )

        if not allowed:
            return _deny_redirect(
                request,
                'شما مجوز دسترسی به میز کار آموزش را ندارید.'
            )

        return view_func(request, *args, **kwargs)

    return _wrapped


def department_head_required(view_func):
    """
    دسترسی اختصاصی مدیرگروه و سوپریوزر.
    """

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):

        role = getattr(request.user, 'role', None)

        allowed = (
            role == 'department_head'
            or request.user.is_superuser
        )

        if not allowed:
            return _deny_redirect(
                request,
                'شما مجوز دسترسی به پنل مدیرگروه را ندارید.'
            )

        return view_func(request, *args, **kwargs)

    return _wrapped