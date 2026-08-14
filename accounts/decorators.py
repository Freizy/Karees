from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from functools import wraps

FULL_ACCESS_ROLES = ['admin', 'manager']

def role_required(*allowed_roles):
    """
    Usage: @role_required('warehouse')
    Admin and Manager always have full access regardless of listed roles.
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            try:
                profile = request.user.userprofile
            except AttributeError:
                raise PermissionDenied("No profile found for this user. Contact admin.")

            if profile.role in FULL_ACCESS_ROLES or profile.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                raise PermissionDenied("You do not have permission to access this page.")

        return _wrapped_view
    return decorator