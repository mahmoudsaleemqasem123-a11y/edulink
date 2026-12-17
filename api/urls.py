from django.urls import path
from . import views

urlpatterns = [
    path('courses/', views.api_course_list, name='api_course_list'),
    path('courses/<int:pk>/', views.api_course_detail, name='api_course_detail'),
    path('bookings/', views.api_bookings, name='api_bookings'),
]