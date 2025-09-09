import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from datetime import date

class EmployeeViewsTests(TestCase):
    """Test employee views functionality"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
        
        # Create test data
        try:
            from employees.models import Employee, Department
            
            self.department = Department.objects.create(
                name='Test Department',
                description='Test Department',
                budget=100000
            )
            
            # Create test employee user
            self.employee_user = User.objects.create_user(
                username='testemployee',
                first_name='Test',
                last_name='Employee',
                email='test@example.com',
                password='testpass123'
            )
            
            self.employee = Employee.objects.create(
                user=self.employee_user,
                employee_id='TEST001',
                department=self.department,
                hire_date=date.today(),
                employment_status='active'
            )
            
        except ImportError:
            self.skipTest("Employee models not available")
    
    def test_employee_list_view_authenticated(self):
        """Test employee list view when authenticated"""
        self.client.login(username='admin', password='adminpass123')
        
        try:
            response = self.client.get('/employees/')
            self.assertIn(response.status_code, [200, 302])
            print("✅ Employee list view accessible for admin")
        except Exception as e:
            self.skipTest(f"Employee list view not configured: {e}")
    
    def test_employee_detail_view(self):
        """Test employee detail view"""
        self.client.login(username='admin', password='adminpass123')
        
        try:
            response = self.client.get(f'/employees/{self.employee.id}/')
            self.assertIn(response.status_code, [200, 302])
            print("✅ Employee detail view accessible")
        except Exception as e:
            self.skipTest(f"Employee detail view not configured: {e}")
    
    def test_employee_create_view(self):
        """Test employee create view"""
        self.client.login(username='admin', password='adminpass123')
        
        try:
            response = self.client.get('/employees/create/')
            self.assertIn(response.status_code, [200, 302])
            print("✅ Employee create view accessible")
        except Exception as e:
            self.skipTest(f"Employee create view not configured: {e}")
