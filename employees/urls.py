from django.urls import path
from . import views

app_name = 'employees'

urlpatterns = [
    # Main employee management
    path('', views.employee_dashboard, name='dashboard'),
    path('list/', views.employee_list, name='list'),
    path('create/', views.employee_create, name='create'),
    path('<int:pk>/', views.employee_detail, name='detail'),
    path('<int:pk>/edit/', views.employee_edit, name='edit'),
    
    # Leave management
    path('leaves/', views.leave_requests, name='leave_requests'),
    path('leaves/<int:pk>/approve/', views.approve_leave, name='approve_leave'),
    
    # Performance management
    path('reviews/', views.performance_reviews, name='performance_reviews'),
    
    # Attendance
    path('attendance/', views.attendance_view, name='attendance'),
    
    # API endpoints
    path('api/search/', views.employee_search_api, name='search_api'),
]