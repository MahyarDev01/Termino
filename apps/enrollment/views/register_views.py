from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def select_courses_view(request):
    return render(request, 'enrollment/select_courses.html')