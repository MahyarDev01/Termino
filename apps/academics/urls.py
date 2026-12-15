from django.urls import path
from . import views

app_name = 'academics'

urlpatterns = [
    path('transcript/', views.transcript_view, name='transcript'),
]