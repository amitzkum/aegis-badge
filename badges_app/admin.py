from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Badge, BadgeAssignment, Like

class CustomUserAdmin(UserAdmin):
    model = User
    list_display = ('username', 'email', 'is_org', 'is_approved_org', 'is_staff', 'is_superuser')
    list_filter = ('is_org', 'is_approved_org', 'is_staff', 'is_superuser')
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Profile Fields', {
            'fields': ('is_org', 'is_approved_org', 'org_name', 'org_description', 'bio', 'profile_picture')
        }),
    )

admin.site.register(User, CustomUserAdmin)
admin.site.register(Badge)
admin.site.register(BadgeAssignment)
admin.site.register(Like)
