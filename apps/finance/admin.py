from django.contrib import admin
from .models import TermTuitionConfig, PaymentTransaction


@admin.register(TermTuitionConfig)
class TermTuitionConfigAdmin(admin.ModelAdmin):
    list_display = (
        'term',
        'fixed_fee',
        'per_unit_fee',
    )

    search_fields = ('term__name', 'term__code')


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = (
        'student',
        'term',
        'amount',
        'tracking_code',
        'status',
        'created_at',
    )

    list_filter = ('status', 'term', 'created_at')

    search_fields = (
        'student__username',
        'tracking_code',
    )

    readonly_fields = ('created_at',)