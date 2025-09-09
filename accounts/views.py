from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth.models import User
from .models import UserProfile, Department
from .forms import UserRegistrationForm, UserProfileForm # type: ignore

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create user profile
            UserProfile.objects.create(
                user=user,
                employee_id=form.cleaned_data.get('employee_id'),
                department_id=form.cleaned_data.get('department'),
                role=form.cleaned_data.get('role', 'employee')
            )
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}!')
            return redirect('accounts:login')
    else:
        form = UserRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})

@login_required
def dashboard(request):
    user_profile = get_object_or_404(UserProfile, user=request.user)
    
    # Get dashboard statistics
    context = {
        'user_profile': user_profile,
        'total_employees': User.objects.filter(is_active=True).count(),
        'total_departments': Department.objects.count(),
        'user_role': user_profile.role,
        'recent_activities': [],  # We'll add this later
    }
    
    return render(request, 'dashboard/main.html', context)

@login_required
def profile(request):
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=user_profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=user_profile)
    
    return render(request, 'accounts/profile.html', {'form': form, 'user_profile': user_profile})

@login_required
def employee_list(request):
    employees = UserProfile.objects.filter(is_active_employee=True).select_related('user', 'department')
    return render(request, 'accounts/employee_list.html', {'employees': employees})
