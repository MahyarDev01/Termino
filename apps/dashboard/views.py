from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from apps.academics.models import Term


@login_required
def home_view(request):
    active_term = Term.objects.filter(is_active=True).first()

    context = {
        'current_term': active_term.name if active_term else None,
        'taken_units': 0,
        'financial_balance': 0,
    }
    return render(request, 'dashboard/home.html', context)