from django.contrib import admin
from .models import Term, Course, CourseOffering


@admin.register(Term)
class TermAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active', 'registration_open')
    search_fields = ('name', 'code')
    list_filter = ('is_active', 'registration_open')


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'credits', 'course_type', 'department')
    search_fields = ('code', 'title', 'department')
    list_filter = ('course_type', 'department', 'credits')
    filter_horizontal = ('prerequisites',)


@admin.register(CourseOffering)
class CourseOfferingAdmin(admin.ModelAdmin):
    list_display = (
        'course',
        'term',
        'group_number',
        'professor',
        'days',
        'start_time',
        'end_time',
        'capacity',
        'exam_date',
    )
    search_fields = (
        'course__title',
        'course__code',
        'term__name',
        'professor__first_name',
        'professor__last_name',
    )
    list_filter = ('term', 'days', 'course__department')