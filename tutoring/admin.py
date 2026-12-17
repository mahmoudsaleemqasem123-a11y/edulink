from django.contrib import admin
from .models import AvailabilitySlot, Booking, Review


@admin.register(AvailabilitySlot)
class AvailabilitySlotAdmin(admin.ModelAdmin):
    list_display = ['tutor', 'date', 'start_time', 'end_time']
    list_filter = ['date', 'tutor']
    search_fields = ['tutor__username']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['student', 'slot', 'status', 'created_at']
    list_filter = ['status']
    search_fields = ['student__username', 'slot__tutor__username']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['booking', 'rating', 'created_at']
    list_filter = ['rating']
    search_fields = ['booking__student__username', 'comment']