from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):

    list_display = (
        'username',
        'first_name',
        'last_name',
        'role',
        'student_or_staff_id',
        'phone_number',
        'is_staff',
    )

    list_filter = ('role', 'is_staff', 'is_active')

    search_fields = (
        'username',
        'first_name',
        'last_name',
        'national_code',
        'student_or_staff_id',
        'phone_number',
    )

    # فیلدهای فرم ویرایش کاربر
    fieldsets = UserAdmin.fieldsets + (
        ('اطلاعات دانشگاهی ترمینو', {
            'fields': (
                'role',
                'national_code',
                'phone_number',
                'student_or_staff_id',
            ),
        }),
    )

    # فیلدهای فرم ساخت کاربر جدید
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username',
                'email',
                'first_name',
                'last_name',
                'role',
                'national_code',
                'phone_number',
                'student_or_staff_id',
                'password1',
                'password2',
            ),
        }),
    )