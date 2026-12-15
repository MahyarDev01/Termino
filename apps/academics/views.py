from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def transcript_view(request):
    return render(request, 'academics/transcript.html')