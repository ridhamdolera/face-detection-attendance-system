# face_app/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Main pages
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('reports/', views.report_view, name='report'),
    
    path('about/', views.about_view, name='about'), 
    path('contact/', views.contact_view, name='contact'),

    # API endpoints for JavaScript to call
    path('process_frame/', views.process_frame, name='process_frame'),
    path('register_student/', views.register_student, name='register_student'),
    path('contact_submit/', views.contact_submit, name='contact_submit'),
    path('api/generate_report/', views.generate_report_api, name='generate_report_api'),
]