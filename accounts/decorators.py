from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from functools import wraps


def role_required(*allowed_roles):
    """
    Usage: @role_required('warehouse', 'sales')
    Checks if the user has at least one of the listed roles.
    Users can have multiple roles — any match grants access.
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            if not request.user.userroles.filter(role__in=allowed_roles).exists():
                raise PermissionDenied("You do not have permission to access this page.")
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator
