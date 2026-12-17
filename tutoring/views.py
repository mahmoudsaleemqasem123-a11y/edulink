from datetime import datetime
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg
from django.utils import timezone

from accounts.decorators import role_required
from courses.models import Course
from .models import AvailabilitySlot, Booking, Review
from .forms import AvailabilitySlotForm, BookingForm, ReviewForm, make_slot_dt


def tutor_list(request):
    # BR-1: Show ONLY approved tutors
    tutors = User.objects.filter(
        profile__role='tutor',
        profile__is_approved=True,
    ).select_related('profile')

    tutor_data = []
    for tutor in tutors:
        avg_rating = Review.objects.filter(
            booking__slot__tutor=tutor
        ).aggregate(avg=Avg('rating'))['avg']
        tutor_data.append({
            'user': tutor,
            'avg_rating': round(avg_rating, 1) if avg_rating else 0,
            'reviews_count': Review.objects.filter(booking__slot__tutor=tutor).count(),
        })

    return render(request, 'tutoring/tutor_list.html', {'tutor_data': tutor_data})


def tutor_detail(request, tutor_id):
    # BR-1: Non-approved tutor cannot be viewed or booked
    tutor = get_object_or_404(
        User,
        pk=tutor_id,
        profile__role='tutor',
        profile__is_approved=True,
    )
    now = timezone.now()
    all_slots = AvailabilitySlot.objects.filter(tutor=tutor).order_by('date', 'start_time')

    # BR-6: Available = future slot AND no active (non-cancelled) booking
    available_slots = []
    for slot in all_slots:
        slot_start = make_slot_dt(slot.date, slot.start_time)
        is_taken = Booking.objects.filter(slot=slot).exclude(status='cancelled').exists()
        if slot_start > now and not is_taken:
            available_slots.append(slot)

    reviews = Review.objects.filter(booking__slot__tutor=tutor).select_related('booking__student').order_by('-id')
    avg_rating = reviews.aggregate(avg=Avg('rating'))['avg']
    booking_form = BookingForm()

    return render(request, 'tutoring/tutor_detail.html', {
        'tutor': tutor,
        'available_slots': available_slots,
        'reviews': reviews,
        'avg_rating': round(avg_rating, 1) if avg_rating else 0,
        'booking_form': booking_form,
    })


@login_required
@role_required('student')
def book_slot(request, slot_id):
    if request.method != 'POST':
        return redirect('tutor_list')

    slot = get_object_or_404(AvailabilitySlot, pk=slot_id)

    # BR-1: Tutor must be approved
    if not slot.tutor.profile.is_approved:
        messages.error(request, "This tutor is not approved yet.")
        return redirect('tutor_list')

    # BR-6: Cannot book a slot that has already started or ended
    if make_slot_dt(slot.date, slot.start_time) <= timezone.now():
        messages.error(request, "Cannot book a slot that has already started or passed.")
        return redirect('tutor_detail', tutor_id=slot.tutor.id)

    # BR-6: Slot can only be booked once unless cancelled
    if Booking.objects.filter(slot=slot).exclude(status='cancelled').exists():
        messages.error(request, "This slot has already been booked.")
        return redirect('tutor_detail', tutor_id=slot.tutor.id)

    form = BookingForm(request.POST)
    if form.is_valid():
        booking = form.save(commit=False)
        booking.student = request.user
        booking.slot = slot
        booking.status = 'pending'
        booking.save()
        messages.success(request, "Session booked! Waiting for tutor confirmation.")
        return redirect('my_bookings')

    messages.error(request, "Could not complete booking. Please try again.")
    return redirect('tutor_detail', tutor_id=slot.tutor.id)


@login_required
@role_required('student')
def my_bookings(request):
    # BR-10: Student sees ONLY their own bookings
    bookings = Booking.objects.filter(
        student=request.user
    ).select_related('slot', 'slot__tutor').order_by('-id')

    now = timezone.now()
    for b in bookings:
        b.has_review = Review.objects.filter(booking=b).exists()
        slot_start = make_slot_dt(b.slot.date, b.slot.start_time)
        b.can_cancel = (b.status == 'pending') or (b.status == 'confirmed' and now < slot_start)

    return render(request, 'tutoring/my_bookings.html', {'bookings': bookings})


@login_required
def update_booking_status(request, booking_id, new_status):
    if request.method != 'POST':
        return redirect('home')

    booking = get_object_or_404(Booking, pk=booking_id)
    user = request.user
    is_student = (booking.student == user)
    is_tutor = (booking.slot.tutor == user)

    # BR-10: Only involved student or tutor can act on this booking
    if not (is_student or is_tutor):
        messages.error(request, "You do not have permission to modify this booking.")
        return redirect('home')

    now = timezone.now()
    slot_start = make_slot_dt(booking.slot.date, booking.slot.start_time)
    slot_end = make_slot_dt(booking.slot.date, booking.slot.end_time)
    current = booking.status

    # BR-7: Strict state machine transitions
    allowed = False
    error_msg = f"Invalid status transition from '{current}' to '{new_status}'."

    if current == 'pending' and new_status == 'confirmed' and is_tutor:
        allowed = True
    elif current == 'pending' and new_status == 'cancelled' and (is_student or is_tutor):
        allowed = True
    elif current == 'confirmed' and new_status == 'done' and is_tutor:
        if now >= slot_end:
            allowed = True
        else:
            error_msg = "You can only mark a session as Done after it has ended."
    elif current == 'confirmed' and new_status == 'cancelled' and (is_student or is_tutor):
        if now < slot_start:
            allowed = True
        else:
            error_msg = "Cannot cancel a confirmed session after it has already started."

    if allowed:
        booking.status = new_status
        booking.save()
        messages.success(request, f"Booking status updated to '{new_status}'.")
    else:
        messages.error(request, error_msg)

    return redirect('tutor_dashboard' if is_tutor else 'my_bookings')


@login_required
@role_required('student')
def create_review(request, booking_id):
    # BR-10: Only the booking's student can review
    booking = get_object_or_404(Booking, pk=booking_id, student=request.user)

    # BR-8: Review ONLY after booking is 'done'
    if booking.status != 'done':
        messages.error(request, "You can only review a session after it is marked as Done.")
        return redirect('my_bookings')

    # BR-8: Single review per booking
    if Review.objects.filter(booking=booking).exists():
        messages.warning(request, "You have already reviewed this session.")
        return redirect('my_bookings')

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.booking = booking
            review.save()
            messages.success(request, "Thank you! Your review has been submitted.")
            return redirect('my_bookings')
    else:
        form = ReviewForm()

    return render(request, 'tutoring/review_form.html', {'form': form, 'booking': booking})


@login_required
@role_required('tutor')
def tutor_slots(request):
    if request.method == 'POST':
        form = AvailabilitySlotForm(request.POST, tutor=request.user)
        if form.is_valid():
            slot = form.save(commit=False)
            slot.tutor = request.user
            slot.save()
            messages.success(request, "Availability slot added successfully!")
            return redirect('tutor_slots')
    else:
        form = AvailabilitySlotForm(tutor=request.user)

    slots = AvailabilitySlot.objects.filter(tutor=request.user).order_by('date', 'start_time')
    for s in slots:
        s.is_booked = Booking.objects.filter(slot=s).exclude(status='cancelled').exists()

    return render(request, 'tutoring/tutor_slots.html', {'form': form, 'slots': slots})


@login_required
@role_required('tutor')
def delete_slot(request, slot_id):
    # BR-10: Tutor deletes ONLY own slots
    slot = get_object_or_404(AvailabilitySlot, pk=slot_id, tutor=request.user)
    if request.method == 'POST':
        if Booking.objects.filter(slot=slot).exclude(status='cancelled').exists():
            messages.error(request, "Cannot delete a slot that has an active booking.")
        else:
            slot.delete()
            messages.success(request, "Slot deleted.")
    return redirect('tutor_slots')


@login_required
@role_required('tutor')
def tutor_dashboard(request):
    tutor = request.user
    courses_count = Course.objects.filter(tutor=tutor).count()
    bookings = Booking.objects.filter(slot__tutor=tutor).select_related('student', 'slot').order_by('-id')
    bookings_count = bookings.count()
    avg_rating = Review.objects.filter(booking__slot__tutor=tutor).aggregate(avg=Avg('rating'))['avg']

    now = timezone.now()
    for b in bookings:
        slot_start = make_slot_dt(b.slot.date, b.slot.start_time)
        slot_end = make_slot_dt(b.slot.date, b.slot.end_time)
        b.can_mark_done = (b.status == 'confirmed' and now >= slot_end)
        b.can_cancel = (b.status == 'pending') or (b.status == 'confirmed' and now < slot_start)

    return render(request, 'tutoring/tutor_dashboard.html', {
        'courses_count': courses_count,
        'bookings_count': bookings_count,
        'avg_rating': round(avg_rating, 1) if avg_rating else 0,
        'bookings': bookings,
    })