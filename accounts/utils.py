from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages


def toggle_active_view(model_class, pk, field_name='is_active', redirect_url='', label=''):
    """
    Generic toggle view for any model with an is_active (or similar) boolean field.
    Returns the redirect response.
    """
    obj = get_object_or_404(model_class, pk=pk)
    current = getattr(obj, field_name)
    setattr(obj, field_name, not current)
    obj.save()
    status = "activated" if getattr(obj, field_name) else "deactivated"
    display = label or str(obj)
    messages.success(None, f"{display} has been {status}.")
    return redirect(redirect_url)
