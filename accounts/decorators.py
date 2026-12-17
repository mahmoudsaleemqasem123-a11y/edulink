from django.shortcuts import redirect
from django.contrib import messages


def role_required(allowed_role):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            if not hasattr(request.user, 'profile') or request.user.profile.role != allowed_role:
                messages.error(request, "You do not have permission to access this page.")
                return redirect('home')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator