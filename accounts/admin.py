from django.contrib import admin
from .models import Profile

admin.site.site_header = "EduLink Administration"
admin.site.site_title = "EduLink Admin"
admin.site.index_title = "Platform Management"


@admin.action(description="Approve selected tutors")
def approve_tutors(modeladmin, request, queryset):
    queryset.filter(role='tutor').update(is_approved=True)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'is_approved', 'specialization', 'hourly_rate', 'last_activity']
    list_filter = ['role', 'is_approved']
    search_fields = ['user__username', 'specialization']
    actions = [approve_tutors]