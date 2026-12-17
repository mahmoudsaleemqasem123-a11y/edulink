from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.contrib import messages
from accounts.decorators import role_required
from .models import Category, Course, Lesson, Enrollment
from .forms import CourseForm, LessonForm


def course_list(request):
    # BR-1: Show only published courses of approved tutors
    courses = Course.objects.filter(
        is_published=True, tutor__profile__is_approved=True
    ).select_related('tutor', 'category').order_by('-created_at')

    q = request.GET.get('q', '').strip()
    cat_id = request.GET.get('category', '').strip()
    if q:
        courses = courses.filter(title__icontains=q)
    if cat_id:
        courses = courses.filter(category_id=cat_id)

    page_obj = Paginator(courses, 6).get_page(request.GET.get('page'))
    categories = Category.objects.all()
    favorites = request.session.get('favorites', [])
    return render(request, 'courses/course_list.html', {
        'page_obj': page_obj,
        'categories': categories,
        'q': q,
        'cat_id': cat_id,
        'favorites': favorites,
    })


def course_detail(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if (not course.is_published or not course.tutor.profile.is_approved) and request.user != course.tutor:
        messages.error(request, "This course is not available.")
        return redirect('course_list')

    lessons = course.lessons.all()
    enrollment = None
    progress = 0
    if request.user.is_authenticated and hasattr(request.user, 'profile') and request.user.profile.role == 'student':
        enrollment = Enrollment.objects.filter(student=request.user, course=course).first()
        if enrollment:
            progress = enrollment.progress_percent()

    return render(request, 'courses/course_detail.html', {
        'course': course,
        'lessons': lessons,
        'enrollment': enrollment,
        'progress': progress,
        'is_favorite': course.id in request.session.get('favorites', []),
    })


@role_required('student')
def enroll_course(request, pk):
    course = get_object_or_404(Course, pk=pk, is_published=True, tutor__profile__is_approved=True)
    _, created = Enrollment.objects.get_or_create(student=request.user, course=course)  # BR-2
    if created:
        messages.success(request, f"Enrolled in {course.title}!")
    else:
        messages.info(request, "You are already enrolled in this course.")
    return redirect('course_detail', pk=pk)


@role_required('student')
def toggle_lesson(request, course_pk, lesson_pk):
    enrollment = get_object_or_404(Enrollment, student=request.user, course_id=course_pk)
    lesson = get_object_or_404(Lesson, pk=lesson_pk, course_id=course_pk)
    if lesson in enrollment.completed_lessons.all():
        enrollment.completed_lessons.remove(lesson)
    else:
        enrollment.completed_lessons.add(lesson)
    return redirect('course_detail', pk=course_pk)


@role_required('student')
def toggle_favorite(request, pk):
    favs = request.session.get('favorites', [])
    if pk in favs:
        favs.remove(pk)
        messages.info(request, "Removed from favorites.")
    else:
        favs.append(pk)
        messages.success(request, "Added to favorites!")
    request.session['favorites'] = favs
    return redirect(request.META.get('HTTP_REFERER', 'course_list'))


@role_required('student')
def favorites_list(request):
    fav_ids = request.session.get('favorites', [])
    courses = Course.objects.filter(id__in=fav_ids, is_published=True, tutor__profile__is_approved=True)
    return render(request, 'courses/favorites.html', {'courses': courses})


@role_required('tutor')
def tutor_courses(request):
    courses = Course.objects.filter(tutor=request.user).order_by('-created_at')  # BR-10
    return render(request, 'courses/tutor_courses.html', {'courses': courses})


@role_required('tutor')
def course_create(request):
    form = CourseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        course = form.save(commit=False)
        course.tutor = request.user
        course.save()
        messages.success(request, "Course created successfully!")
        return redirect('tutor_courses')
    return render(request, 'courses/course_form.html', {'form': form, 'title': 'Create Course'})


@role_required('tutor')
def course_edit(request, pk):
    course = get_object_or_404(Course, pk=pk, tutor=request.user)  # BR-10
    form = CourseForm(request.POST or None, instance=course)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Course updated!")
        return redirect('tutor_courses')
    return render(request, 'courses/course_form.html', {'form': form, 'title': 'Edit Course'})


@role_required('tutor')
def course_delete(request, pk):
    course = get_object_or_404(Course, pk=pk, tutor=request.user)  # BR-10
    if request.method == 'POST':
        course.delete()
        messages.info(request, "Course deleted.")
        return redirect('tutor_courses')
    return redirect('tutor_courses')


@role_required('tutor')
def lesson_create(request, course_pk):
    course = get_object_or_404(Course, pk=course_pk, tutor=request.user)  # BR-10
    form = LessonForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        lesson = form.save(commit=False)
        lesson.course = course
        lesson.save()
        messages.success(request, "Lesson added!")
        return redirect('course_detail', pk=course.pk)
    return render(request, 'courses/course_form.html', {'form': form, 'title': f'Add Lesson to {course.title}'})


@role_required('tutor')
def lesson_delete(request, course_pk, lesson_pk):
    lesson = get_object_or_404(Lesson, pk=lesson_pk, course_id=course_pk, course__tutor=request.user)  # BR-10
    if request.method == 'POST':
        lesson.delete()
        messages.info(request, "Lesson deleted.")
    return redirect('course_detail', pk=course_pk)