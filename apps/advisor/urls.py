from django.urls import path
from . import views

app_name = 'advisor'

urlpatterns = [
    path('', views.advisor_view, name='home'),
]
