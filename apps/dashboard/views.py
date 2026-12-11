from django.contrib.auth.decorators import login_required
from django.http import HttpResponse


@login_required
def home_view(request):
    full_name = f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
    return HttpResponse(f"""
        <div dir="rtl" style="font-family: Tahoma; padding: 2rem;">
            <h2>خوش آمدید، {full_name} ({request.user.get_role_display()})</h2>
            <p>شماره دانشجویی / کاربری: <b>{request.user.username}</b></p>
            <a href="/accounts/logout/" style="color: red;">خروج از حساب کاربری</a>
        </div>
    """)