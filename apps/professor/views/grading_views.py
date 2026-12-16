from django.shortcuts import get_object_or_404, render
from apps.academics.models import CourseOffering
from apps.professor.decorators import professor_required


@professor_required
def grade_offering_view(request, offering_id):
    offering = get_object_or_404(CourseOffering, pk=offering_id)
    return render(request, 'professor/grade_students.html', {
        'offering': offering,
    })
