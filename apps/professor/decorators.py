from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def professor_required(view_func):
    """
    دسترسی اساتید، مدیرگروه و سوپریوزر به پنل اساتید.
    """

    @login_required
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        role = getattr(request.user, 'role', None)
        allowed = (
            role in ('professor', 'department_head')
            or request.user.is_superuser
        )
        if not allowed:
            messages.error(request, 'شما مجوز دسترسی به پنل اساتید را ندارید.')
            return redirect('home')
        return view_func(request, *args, **kwargs)

    return _wrapped_view
