from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render
from apps.academics.models import Term
from apps.enrollment.models import Enrollment


@login_required
def home_view(request):
    active_term = Term.objects.filter(is_active=True).first()
    taken_units = 0

    if active_term:
        result = Enrollment.objects.filter(
            student=request.user,
            offering__term=active_term,
            status='registered',
        ).aggregate(total=Sum('offering__course__credits'))
        taken_units = result['total'] or 0

    context = {
        'current_term': active_term.name if active_term else None,
        'taken_units': taken_units,
        'financial_balance': 0,
    }
    return render(request, 'dashboard/home.html', context)