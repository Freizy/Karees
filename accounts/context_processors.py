from .models import UserRole


def user_roles(request):
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return {'user_roles': {r for r, _ in UserRole.ROLE_CHOICES}}
        return {'user_roles': set(request.user.userroles.values_list('role', flat=True))}
    return {'user_roles': set()}
