from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

# ==============================================================================
# دستورالعمل دکوراتور دسترسی اساتید (آدرینا - فاز پنجم):
# این دکوراتور را طوری تکمیل کن که فقط کاربران با نقش 'professor' (یا is_superuser)
# اجازه دسترسی داشته باشند و در غیر این صورت با پیام خطای Toast به 'home' هدایت شوند.
# ==============================================================================


def professor_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if getattr(request.user, 'role', None) != 'professor' and not request.user.is_superuser:
            messages.error(request, 'شما مجوز دسترسی به پنل اساتید را ندارید.')
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view
