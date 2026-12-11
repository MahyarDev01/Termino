from django.contrib import admin
from .models import Term, Course, CourseOffering


@admin.register(Term)
class TermAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active')
    search_fields = ('name', 'code')
    list_filter = ('is_active',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'credits', 'department')
    search_fields = ('code', 'title', 'department')
    list_filter = ('department', 'credits')


@admin.register(CourseOffering)
class CourseOfferingAdmin(admin.ModelAdmin):
    list_display = (
        'course',
        'term',
        'group_number',
        'professor',
        'capacity',
        'exam_date'
    )

    search_fields = (
        'course__title',
        'course__code',
        'term__name',
        'professor__first_name',
        'professor__last_name'
    )

    list_filter = ('term', 'course', 'group_number')