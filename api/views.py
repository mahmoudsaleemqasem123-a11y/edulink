from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from courses.models import Course
from tutoring.models import AvailabilitySlot, Booking
from tutoring.forms import make_slot_dt
from .serializers import CourseListSerializer, CourseDetailSerializer, BookingSerializer


@api_view(['GET'])
@permission_classes([AllowAny])
def api_course_list(request):
    # Only published courses from approved tutors (BR-1)
    courses = Course.objects.filter(
        is_published=True,
        tutor__profile__is_approved=True,
    ).select_related('tutor', 'category')
    serializer = CourseListSerializer(courses, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def api_course_detail(request, pk):
    course = get_object_or_404(
        Course,
        pk=pk,
        is_published=True,
        tutor__profile__is_approved=True,
    )
    serializer = CourseDetailSerializer(course)
    return Response(serializer.data)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def api_bookings(request):
    # BR-9: Only students can view/create bookings on this endpoint
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'student':
        return Response(
            {'detail': 'Only students can access or create bookings.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == 'GET':
        # BR-10: Student sees ONLY own bookings
        bookings = Booking.objects.filter(student=request.user).select_related('slot', 'slot__tutor')
        serializer = BookingSerializer(bookings, many=True)
        return Response(serializer.data)

    # POST: Create a booking with full business-rule validation
    slot_id = request.data.get('slot')
    if not slot_id:
        return Response({'detail': 'Field "slot" is required.'}, status=status.HTTP_400_BAD_REQUEST)

    slot = get_object_or_404(AvailabilitySlot, pk=slot_id)

    # BR-1: Tutor must be approved
    if not slot.tutor.profile.is_approved:
        return Response(
            {'detail': 'Cannot book a slot with an unapproved tutor.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # BR-6: Slot must be in the future
    if make_slot_dt(slot.date, slot.start_time) <= timezone.now():
        return Response(
            {'detail': 'Cannot book a slot that has already started or ended.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # BR-6: Slot must not already have an active booking
    if Booking.objects.filter(slot=slot).exclude(status='cancelled').exists():
        return Response(
            {'detail': 'This slot is already booked.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = BookingSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(student=request.user, slot=slot, status='pending')
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)