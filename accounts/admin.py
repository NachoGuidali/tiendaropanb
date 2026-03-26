from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'city', 'country', 'newsletter', 'created_at']
    search_fields = ['user__username', 'user__email', 'phone', 'city']
    list_filter = ['newsletter', 'country', 'created_at']
    readonly_fields = ['created_at']
