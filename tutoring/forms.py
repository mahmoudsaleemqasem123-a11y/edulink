from datetime import datetime
from django import forms
from django.utils import timezone
from .models import AvailabilitySlot, Booking, Review


def make_slot_dt(slot_date, slot_time):
    return timezone.make_aware(
        datetime.combine(slot_date, slot_time),
        timezone.get_current_timezone(),
    )


class AvailabilitySlotForm(forms.ModelForm):
    class Meta:
        model = AvailabilitySlot
        fields = ['date', 'start_time', 'end_time']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'start_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'end_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
        }

    def __init__(self, *args, tutor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tutor = tutor

    def clean(self):
        cleaned = super().clean()
        slot_date = cleaned.get('date')
        start_time = cleaned.get('start_time')
        end_time = cleaned.get('end_time')

        if slot_date and start_time and end_time:
            # BR-4: end_time > start_time
            if end_time <= start_time:
                raise forms.ValidationError("End time must be after start time.")

            # BR-4: Slot cannot be in the past
            slot_start = make_slot_dt(slot_date, start_time)
            if slot_start <= timezone.now():
                raise forms.ValidationError("Cannot create an availability slot in the past.")

            # BR-5: No overlapping slots for the same tutor
            if self.tutor:
                overlap = AvailabilitySlot.objects.filter(
                    tutor=self.tutor,
                    date=slot_date,
                    start_time__lt=end_time,
                    end_time__gt=start_time,
                )
                if self.instance.pk:
                    overlap = overlap.exclude(pk=self.instance.pk)
                if overlap.exists():
                    raise forms.ValidationError("This slot overlaps with one of your existing slots.")

        return cleaned


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['note']
        widgets = {
            'note': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Optional note for the tutor (e.g., topic you want to discuss)...',
            }),
        }


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(
                choices=[(i, f"{i} Star{'s' if i > 1 else ''}") for i in range(1, 6)],
                attrs={'class': 'form-select'},
            ),
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Share your feedback about this session...',
            }),
        }