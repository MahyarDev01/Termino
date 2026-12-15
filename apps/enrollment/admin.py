from django.contrib import admin
from .models import Enrollment


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = (
        'student',
        'offering',
        'status',
        'grade',
        'created_at',
    )

    list_filter = ('status', 'offering__term')

    search_fields = (
        'student__username',
        'student__student_or_staff_id',
        'offering__course__title',
        'offering__course__code',
    )
