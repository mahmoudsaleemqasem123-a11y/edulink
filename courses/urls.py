from django.urls import path
from . import views

urlpatterns = [
    path('', views.course_list, name='course_list'),
    path('<int:pk>/', views.course_detail, name='course_detail'),
    path('<int:pk>/enroll/', views.enroll_course, name='enroll_course'),
    path('<int:course_pk>/lesson/<int:lesson_pk>/toggle/', views.toggle_lesson, name='toggle_lesson'),
    path('<int:pk>/favorite/', views.toggle_favorite, name='toggle_favorite'),
    path('favorites/', views.favorites_list, name='favorites_list'),
    path('my-courses/', views.tutor_courses, name='tutor_courses'),
    path('create/', views.course_create, name='course_create'),
    path('<int:pk>/edit/', views.course_edit, name='course_edit'),
    path('<int:pk>/delete/', views.course_delete, name='course_delete'),
    path('<int:course_pk>/lessons/add/', views.lesson_create, name='lesson_create'),
    path('<int:course_pk>/lessons/<int:lesson_pk>/delete/', views.lesson_delete, name='lesson_delete'),
]