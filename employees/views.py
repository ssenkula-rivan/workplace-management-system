from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Count, Avg
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import date, timedelta
from .models import Employee, Department, Position, LeaveRequest, PerformanceReview, Attendance
from .forms import EmployeeForm, LeaveRequestForm, PerformanceReviewForm # type: ignore

@login_required
def employee_list(request):
    """Display list of all employees with filtering and search"""
    employees = Employee.objects.select_related('user', 'department', 'position').filter(
        employment_status='active'
    )
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        employees = employees.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(employee_id__icontains=search_query) |
            Q(department__name__icontains=search_query)
        )
    
    # Filter by department
    department_filter = request.GET.get('department')
    if department_filter:
        employees = employees.filter(department_id=department_filter)
    
    # Filter by employment type
    type_filter = request.GET.get('employment_type')
    if type_filter:
        employees = employees.filter(employment_type=type_filter)
    
    # Pagination
    paginator = Paginator(employees, 12)  # 12 employees per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    departments = Department.objects.all()
    employment_types = Employee.EMPLOYMENT_TYPE
    
    context = {
        'page_obj': page_obj,
        'departments': departments,
        'employment_types': employment_types,
        'search_query': search_query,
        'department_filter': department_filter,
        'type_filter': type_filter,
        'total_employees': employees.count(),
    }
    
    return render(request, 'employees/employee_list.html', context)

@login_required
def employee_detail(request, pk):
    """Display detailed employee information"""
    employee = get_object_or_404(Employee, pk=pk)
    
    # Get recent performance reviews
    recent_reviews = employee.performance_reviews.order_by('-created_at')[:3]
    
    # Get recent leave requests
    recent_leaves = employee.leave_requests.order_by('-applied_on')[:5]
    
    # Get attendance summary for current month
    current_month = date.today().replace(day=1)
    attendance_records = employee.attendance_records.filter(
        date__gte=current_month
    )
    
    attendance_stats = {
        'present_days': attendance_records.filter(is_present=True).count(),
        'absent_days': attendance_records.filter(is_present=False).count(),
        'late_days': attendance_records.filter(is_late=True).count(),
        'avg_hours': attendance_records.aggregate(
            avg_hours=Avg('check_out__hour')
        )['avg_hours'] or 0
    }
    
    context = {
        'employee': employee,
        'recent_reviews': recent_reviews,
        'recent_leaves': recent_leaves,
        'attendance_stats': attendance_stats,
    }
    
    return render(request, 'employees/employee_detail.html', context)

@login_required
def employee_create(request):
    """Create new employee"""
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f'Employee {employee.user.get_full_name()} created successfully!')
            return redirect('employees:detail', pk=employee.pk)
    else:
        form = EmployeeForm()
    
    return render(request, 'employees/employee_form.html', {
        'form': form,
        'title': 'Add New Employee'
    })

@login_required
def employee_edit(request, pk):
    """Edit employee information"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        form = EmployeeForm(request.POST, request.FILES, instance=employee)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f'Employee {employee.user.get_full_name()} updated successfully!')
            return redirect('employees:detail', pk=employee.pk)
    else:
        form = EmployeeForm(instance=employee)
    
    return render(request, 'employees/employee_form.html', {
        'form': form,
        'employee': employee,
        'title': f'Edit {employee.user.get_full_name()}'
    })

@login_required
def employee_dashboard(request):
    """Employee management dashboard with statistics"""
    # Get statistics
    total_employees = Employee.objects.filter(employment_status='active').count()
    total_departments = Department.objects.count()
    
    # Recent hires (last 30 days)
    thirty_days_ago = date.today() - timedelta(days=30)
    recent_hires = Employee.objects.filter(hire_date__gte=thirty_days_ago).count()
    
    # Pending leave requests
    pending_leaves = LeaveRequest.objects.filter(status='pending').count()
    
    # Department wise employee count
    dept_stats = Department.objects.annotate(
        employee_count=Count('employees')
    ).order_by('-employee_count')[:5]
    
    # Recent activities
    recent_employees = Employee.objects.select_related('user', 'department').order_by('-created_at')[:5]
    recent_leaves = LeaveRequest.objects.select_related('employee__user').order_by('-applied_on')[:5]
    
    context = {
        'total_employees': total_employees,
        'total_departments': total_departments,
        'recent_hires': recent_hires,
        'pending_leaves': pending_leaves,
        'dept_stats': dept_stats,
        'recent_employees': recent_employees,
        'recent_leaves': recent_leaves,
    }
    
    return render(request, 'employees/dashboard.html', context)

@login_required
def leave_requests(request):
    """Manage leave requests"""
    leaves = LeaveRequest.objects.select_related('employee__user', 'leave_type').order_by('-applied_on')
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        leaves = leaves.filter(status=status_filter)
    
    # Pagination
    paginator = Paginator(leaves, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'status_choices': LeaveRequest.STATUS_CHOICES,
    }
    
    return render(request, 'employees/leave_requests.html', context)

@login_required
def approve_leave(request, pk):
    """Approve or reject leave request"""
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action in ['approved', 'rejected']:
            leave_request.status = action
            leave_request.approved_by = request.user
            leave_request.approved_on = timezone.now()
            leave_request.save()
            
            messages.success(request, f'Leave request {action} successfully!')
        
        return redirect('employees:leave_requests')
    
    return render(request, 'employees/leave_approve.html', {
        'leave_request': leave_request
    })

@login_required
def attendance_view(request):
    """View attendance records"""
    # Get current month attendance
    current_month = date.today().replace(day=1)
    next_month = (current_month + timedelta(days=32)).replace(day=1)
    
    attendance_records = Attendance.objects.filter(
        date__gte=current_month,
        date__lt=next_month
    ).select_related('employee__user').order_by('-date')
    
    # Get summary statistics
    total_present = attendance_records.filter(is_present=True).count()
    total_absent = attendance_records.filter(is_present=False).count()
    total_late = attendance_records.filter(is_late=True).count()
    
    context = {
        'attendance_records': attendance_records,
        'total_present': total_present,
        'total_absent': total_absent,
        'total_late': total_late,
        'current_month': current_month,
    }
    
    return render(request, 'employees/attendance.html', context)

@login_required
def performance_reviews(request):
    """View performance reviews"""
    reviews = PerformanceReview.objects.select_related('employee__user', 'reviewer').order_by('-created_at')
    
    # Filter by employee
    employee_filter = request.GET.get('employee')
    if employee_filter:
        reviews = reviews.filter(employee_id=employee_filter)
    
    # Pagination
    paginator = Paginator(reviews, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    employees = Employee.objects.filter(employment_status='active')
    
    context = {
        'page_obj': page_obj,
        'employees': employees,
        'employee_filter': employee_filter,
    }
    
    return render(request, 'employees/performance_reviews.html', context)

# API Views for AJAX requests
@login_required
def employee_search_api(request):
    """API endpoint for employee search"""
    query = request.GET.get('q', '')
    employees = Employee.objects.filter(
        Q(user__first_name__icontains=query) |
        Q(user__last_name__icontains=query) |
        Q(employee_id__icontains=query)
    ).select_related('user', 'department')[:10]
    
    results = []
    for employee in employees:
        results.append({
            'id': employee.id,
            'name': employee.user.get_full_name(),
            'employee_id': employee.employee_id,
            'department': employee.department.name if employee.department else '',
            'position': employee.position.title if employee.position else '',
        })
    
    return JsonResponse({'results': results})


