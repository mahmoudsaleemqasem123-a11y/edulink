from rest_framework import serializers
from courses.models import Course, Lesson
from tutoring.models import AvailabilitySlot, Booking


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ['id', 'title', 'content', 'order']


class CourseListSerializer(serializers.ModelSerializer):
    tutor = serializers.CharField(source='tutor.username', read_only=True)
    category = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'title', 'description', 'level', 'price', 'category', 'tutor', 'is_published']


class CourseDetailSerializer(serializers.ModelSerializer):
    tutor = serializers.CharField(source='tutor.username', read_only=True)
    category = serializers.CharField(source='category.name', read_only=True)
    lessons = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['id', 'title', 'description', 'level', 'price', 'category', 'tutor', 'is_published', 'lessons']

    def get_lessons(self, obj):
        qs = Lesson.objects.filter(course=obj).order_by('order')
        return LessonSerializer(qs, many=True).data


class BookingSerializer(serializers.ModelSerializer):
    student = serializers.CharField(source='student.username', read_only=True)
    tutor = serializers.CharField(source='slot.tutor.username', read_only=True)
    date = serializers.DateField(source='slot.date', read_only=True)
    start_time = serializers.TimeField(source='slot.start_time', read_only=True)
    end_time = serializers.TimeField(source='slot.end_time', read_only=True)

    class Meta:
        model = Booking
        fields = ['id', 'student', 'slot', 'tutor', 'date', 'start_time', 'end_time', 'status', 'note']
        read_only_fields = ['status']