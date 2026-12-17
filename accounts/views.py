from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Profile
from .forms import RegisterForm, ProfileUpdateForm


def home(request):
    return render(request, 'home.html')


def register_view(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = User.objects.create_user(
            username=form.cleaned_data['username'],
            email=form.cleaned_data['email'],
            password=form.cleaned_data['password'],
        )
        role = form.cleaned_data['role']
        Profile.objects.create(
            user=user,
            role=role,
            is_approved=(role == 'student'),  # BR-1: Tutors start unapproved
            specialization=form.cleaned_data.get('specialization', ''),
            hourly_rate=form.cleaned_data.get('hourly_rate'),
        )
        if role == 'tutor':
            messages.warning(request, "Account created! Your tutor account is pending admin approval.")
        else:
            messages.success(request, "Student account created successfully! You can now log in.")
        return redirect('login')
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    form = AuthenticationForm(request, data=request.POST or None)
    for field in form.fields.values():
        field.widget.attrs['class'] = 'form-control'
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        messages.success(request, f"Welcome back, {request.user.username}!")
        return redirect(request.GET.get('next', 'home'))
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


@login_required
def profile_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user, defaults={'role': 'student', 'is_approved': True})
    form = ProfileUpdateForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Profile updated successfully.")
        return redirect('profile')
    return render(request, 'accounts/profile.html', {'profile': profile, 'form': form})