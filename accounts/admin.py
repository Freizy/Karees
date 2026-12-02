from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import UserProfile, UserRole


class UserRoleInline(admin.TabularInline):
    model = UserRole
    extra = 1


class UserAdmin(BaseUserAdmin):
    inlines = [UserRoleInline]


class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'department', 'is_active_staff', 'created_at')
    list_filter = ('is_active_staff', 'department')
    search_fields = ('user__username', 'phone')


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ('user', 'role')
    list_filter = ('role',)
    search_fields = ('user__username',)


admin.site.unregister(User)
admin.site.register(User, UserAdmin)
admin.site.register(UserProfile, UserProfileAdmin)
