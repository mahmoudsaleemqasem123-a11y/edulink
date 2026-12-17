from django.urls import path
from . import views

urlpatterns = [
    path('', views.tutor_list, name='tutor_list'),
    path('tutors/<int:tutor_id>/', views.tutor_detail, name='tutor_detail'),
    path('slots/<int:slot_id>/book/', views.book_slot, name='book_slot'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('bookings/<int:booking_id>/<str:new_status>/', views.update_booking_status, name='update_booking_status'),
    path('bookings/<int:booking_id>/review/', views.create_review, name='create_review'),
    path('tutor/slots/', views.tutor_slots, name='tutor_slots'),
    path('tutor/slots/<int:slot_id>/delete/', views.delete_slot, name='delete_slot'),
    path('tutor/dashboard/', views.tutor_dashboard, name='tutor_dashboard'),
]