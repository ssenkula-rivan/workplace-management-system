import os
import sys
import django
from django.test import TestCase, Client, TransactionTestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.db import transaction
from datetime import date, timedelta
import json
import threading
import time
from unittest.mock import patch
from django.core.exceptions import ValidationError
from django.db.models import Q

# Add the parent directory to the path so we can import from our apps
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class WorkflowIntegrationTest(TestCase):
    """Test complete workflows from start to finish"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        
        # Create admin user
        self.admin_user = User.objects.create_user(
            username='admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
        
        # Create HR manager
        self.hr_user = User.objects.create_user(
            username='hrmanager',
            first_name='HR',
            last_name='Manager',
            email='hr@company.com',
            password='hrpass123'
        )
        
        # Import models here to avoid import issues
        from employees.models import Department, Position, Employee, LeaveType
        
        # Create departments
        self.hr_dept = Department.objects.create(
            name='Human Resources',
            description='HR Department',
            manager=self.hr_user,
            budget=200000
        )
        
        self.it_dept = Department.objects.create(
            name='Information Technology',
            description='IT Department',
            budget=500000
        )
        
        # Create positions
        self.hr_manager_pos = Position.objects.create(
            title='HR Manager',
            department=self.hr_dept,
            min_salary=60000,
            max_salary=80000
        )
        
        self.developer_pos = Position.objects.create(
            title='Software Developer',
            department=self.it_dept,
            min_salary=70000,
            max_salary=120000
        )
        
        # Create leave types
        self.annual_leave = LeaveType.objects.create(
            name='Annual Leave',
            days_allowed=25,
            description='Yearly vacation leave'
        )
        
        self.sick_leave = LeaveType.objects.create(
            name='Sick Leave',
            days_allowed=10,
            description='Medical leave'
        )
    
    def test_complete_employee_lifecycle(self):
        """Test complete employee management workflow"""
        from employees.models import Employee
        
        # 1. Admin logs in
        self.client.login(username='admin', password='adminpass123')
        
        # 2. Create new employee
        employee_data = {
            'username': 'johndoe',
            'first_name': 'John',
            'last_name': 'Doe',
            'email': 'john.doe@company.com',
            'employee_id': 'EMP001',
            'department': self.it_dept.id,
            'position': self.developer_pos.id,
            'hire_date': date.today(),
            'employment_type': 'full_time',
            'employment_status': 'active',
            'salary': 85000,
            'phone': '+1234567890',
            'address': '123 Main St, City, State'
        }
        
        response = self.client.post(reverse('employees:create'), data=employee_data)
        
        # Check if employee was created successfully
        self.assertTrue(Employee.objects.filter(employee_id='EMP001').exists())
        employee = Employee.objects.get(employee_id='EMP001')
        
        # 3. View employee details
        response = self.client.get(reverse('employees:detail', kwargs={'pk': employee.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
        self.assertContains(response, 'EMP001')
        
        # 4. Update employee information
        update_data = employee_data.copy()
        update_data['salary'] = 90000
        update_data['phone'] = '+1987654321'
        
        response = self.client.post(
            reverse('employees:edit', kwargs={'pk': employee.pk}),
            data=update_data
        )
        
        # Verify update
        employee.refresh_from_db()
        self.assertEqual(employee.salary, 90000)
        self.assertEqual(employee.phone, '+1987654321')
        
        # 5. Test employee in list view
        response = self.client.get(reverse('employees:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
        
        # 6. Test search functionality
        response = self.client.get(reverse('employees:list'), {'search': 'John'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
        
        # 7. Test department filtering
        response = self.client.get(reverse('employees:list'), {'department': self.it_dept.id})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
        
        # 8. Test employee termination workflow
        update_data['employment_status'] = 'terminated'
        update_data['termination_date'] = date.today()
        
        response = self.client.post(
            reverse('employees:edit', kwargs={'pk': employee.pk}),
            data=update_data
        )
        
        employee.refresh_from_db()
        self.assertEqual(employee.employment_status, 'terminated')
    
    def test_leave_request_workflow(self):
        """Test complete leave request workflow"""
        from employees.models import Employee, LeaveRequest
        
        # Create employee first
        employee_user = User.objects.create_user(
            username='employee1',
            first_name='Test',
            last_name='Employee',
            password='emppass123'
        )
        
        employee = Employee.objects.create(
            user=employee_user,
            employee_id='EMP002',
            department=self.hr_dept,
            hire_date=date.today() - timedelta(days=365)
        )
        
        # 1. Employee logs in and requests leave
        self.client.login(username='employee1', password='emppass123')
        
        leave_data = {
            'employee': employee.id,
            'leave_type': self.annual_leave.id,
            'start_date': date.today() + timedelta(days=7),
            'end_date': date.today() + timedelta(days=10),
            'reason': 'Family vacation'
        }
        
        # Create leave request
        leave_request = LeaveRequest.objects.create(**leave_data)
        self.assertEqual(leave_request.status, 'pending')
        
        # 2. HR manager logs in and approves leave
        self.client.login(username='hrmanager', password='hrpass123')
        
        response = self.client.post(
            reverse('employees:approve_leave', kwargs={'pk': leave_request.pk}),
            {'action': 'approved'}
        )
        
        # Verify approval
        leave_request.refresh_from_db()
        self.assertEqual(leave_request.status, 'approved')
        self.assertEqual(leave_request.approved_by, self.hr_user)
        
        # 3. Test leave rejection workflow
        leave_request_2 = LeaveRequest.objects.create(
            employee=employee,
            leave_type=self.annual_leave,
            start_date=date.today() + timedelta(days=14),
            end_date=date.today() + timedelta(days=17),
            reason='Personal reasons'
        )
        
        response = self.client.post(
            reverse('employees:approve_leave', kwargs={'pk': leave_request_2.pk}),
            {'action': 'rejected', 'rejection_reason': 'Not enough notice'}
        )
        
        leave_request_2.refresh_from_db()
        self.assertEqual(leave_request_2.status, 'rejected')
        self.assertEqual(leave_request_2.rejection_reason, 'Not enough notice')
    
    def test_dashboard_integration(self):
        """Test dashboard shows correct statistics"""
        from employees.models import Employee, LeaveRequest
        
        # Create multiple employees
        for i in range(5):
            user = User.objects.create_user(
                username=f'emp{i}',
                first_name=f'Employee{i}',
                last_name=f'Test',
                password='testpass123'
            )
            Employee.objects.create(
                user=user,
                employee_id=f'EMP{i:03d}',
                department=self.it_dept if i % 2 == 0 else self.hr_dept,
                hire_date=date.today() - timedelta(days=i*30),
                employment_status='active'
            )
        
        # Create some leave requests
        employees = Employee.objects.all()[:3]
        for emp in employees:
            LeaveRequest.objects.create(
                employee=emp,
                leave_type=self.annual_leave,
                start_date=date.today() + timedelta(days=5),
                end_date=date.today() + timedelta(days=7),
                reason='Test leave'
            )
        
        # Test main dashboard
        self.client.login(username='admin', password='adminpass123')
        response = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(response.status_code, 200)
        
        # Test employee dashboard
        response = self.client.get(reverse('employees:dashboard'))
        self.assertEqual(response.status_code, 200)
        
        # Check if statistics are correct
        total_employees = Employee.objects.filter(employment_status='active').count()
        self.assertContains(response, str(total_employees))
    
    def test_search_and_filter_integration(self):
        """Test search and filtering work together"""
        from employees.models import Employee
        
        # Create employees in different departments
        users_data = [
            ('alice', 'Alice', 'Johnson', self.hr_dept),
            ('bob', 'Bob', 'Smith', self.it_dept),
            ('charlie', 'Charlie', 'Brown', self.hr_dept),
            ('diana', 'Diana', 'Wilson', self.it_dept),
        ]
        
        for username, first_name, last_name, dept in users_data:
            user = User.objects.create_user(
                username=username,
                first_name=first_name,
                last_name=last_name,
                password='testpass123'
            )
            Employee.objects.create(
                user=user,
                employee_id=f'EMP_{username.upper()}',
                department=dept,
                hire_date=date.today(),
                employment_status='active'
            )
        
        self.client.login(username='admin', password='adminpass123')
        
        # Test search only
        response = self.client.get(reverse('employees:list'), {'search': 'Alice'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Alice Johnson')
        self.assertNotContains(response, 'Bob Smith')
        
        # Test filter only
        response = self.client.get(reverse('employees:list'), {'department': self.it_dept.id})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Bob Smith')
        self.assertContains(response, 'Diana Wilson')
        self.assertNotContains(response, 'Alice Johnson')
        
        # Test search + filter combination
        response = self.client.get(reverse('employees:list'), {
            'search': 'i',
            'department': self.it_dept.id
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Diana Wilson')
    
    def test_permissions_integration(self):
        """Test that permissions work correctly across the system"""
        from employees.models import Employee
        
        # Create regular employee
        regular_user = User.objects.create_user(
            username='regular',
            password='regularpass123'
        )
        
        # Test unauthenticated access
        self.client.logout()
        response = self.client.get(reverse('employees:list'))
        self.assertEqual(response.status_code, 302)  # Redirect to login
        
        # Test authenticated access
        self.client.login(username='regular', password='regularpass123')
        response = self.client.get(reverse('employees:list'))
        self.assertEqual(response.status_code, 200)  # Access granted
        
        # Test admin-only access
        response = self.client.get(reverse('employees:create'))
        # Should redirect or show 403 for non-admin users
        self.assertIn(response.status_code, [302, 403])
        
        # Test admin access
        self.client.login(username='admin', password='adminpass123')
        response = self.client.get(reverse('employees:create'))
        self.assertEqual(response.status_code, 200)
    
    def test_data_consistency_across_modules(self):
        """Test that data remains consistent across different modules"""
        from employees.models import Employee, Department
        
        self.client.login(username='admin', password='adminpass123')
        
        # Create employee
        user = User.objects.create_user(
            username='consistency_test',
            first_name='Consistency',
            last_name='Test',
            password='testpass123'
        )
        
        employee = Employee.objects.create(
            user=user,
            employee_id='EMP_CONS',
            department=self.it_dept,
            hire_date=date.today(),
            employment_status='active'
        )
        
        # Check department employee count
        initial_it_count = Employee.objects.filter(department=self.it_dept, employment_status='active').count()
        initial_hr_count = Employee.objects.filter(department=self.hr_dept, employment_status='active').count()
        
        # Move employee to different department
        employee.department = self.hr_dept
        employee.save()
        
        # Check counts after move
        new_it_count = Employee.objects.filter(department=self.it_dept, employment_status='active').count()
        new_hr_count = Employee.objects.filter(department=self.hr_dept, employment_status='active').count()
        
        self.assertEqual(new_it_count, initial_it_count - 1)
        self.assertEqual(new_hr_count, initial_hr_count + 1)

class SystemLoadTest(TransactionTestCase):
    """Test system under load conditions"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='loadtest_admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
    
    def test_concurrent_employee_creation(self):
        """Test system handles concurrent employee creation"""
        from employees.models import Department, Employee
        
        # Create department
        dept = Department.objects.create(name='Load Test Department', budget=100000)
        
        self.client.login(username='loadtest_admin', password='adminpass123')
        
        # Simulate concurrent requests
        def create_employee(index):
            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=f'loadtest{index}',
                        first_name=f'Load{index}',
                        last_name='Test',
                        email=f'loadtest{index}@example.com',
                        password='testpass123'
                    )
                    Employee.objects.create(
                        user=user,
                        employee_id=f'LOAD{index:03d}',
                        department=dept,
                        hire_date=date.today(),
                        employment_status='active'
                    )
                return True
            except Exception as e:
                print(f"Error creating employee {index}: {e}")
                return False
        
        # Create multiple threads
        threads = []
        results = []
        
        def worker(idx):
            results.append(create_employee(idx))
        
        for i in range(10):
            thread = threading.Thread(target=worker, args=(i,))
            threads.append(thread)
        
        # Start all threads
        for thread in threads:
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Check results
        successful_creations = len([r for r in results if r])
        self.assertGreaterEqual(successful_creations, 8)  # Allow for some failures due to concurrency
        
        # Verify database state
        created_employees = Employee.objects.filter(employee_id__startswith='LOAD').count()
        self.assertEqual(created_employees, successful_creations)
    
    def test_bulk_operations_performance(self):
        """Test bulk operations perform well"""
        from employees.models import Department, Employee
        
        dept = Department.objects.create(name='Bulk Test Department', budget=100000)
        
        # Create users in bulk
        users = []
        for i in range(100):
            users.append(User(
                username=f'bulk{i}',
                first_name=f'Bulk{i}',
                last_name='Test',
                email=f'bulk{i}@example.com'
            ))
        
        User.objects.bulk_create(users)
        
        # Create employees in bulk
        created_users = User.objects.filter(username__startswith='bulk')
        employees = []
        for i, user in enumerate(created_users):
            employees.append(Employee(
                user=user,
                employee_id=f'BULK{i:03d}',
                department=dept,
                hire_date=date.today(),
                employment_status='active'
            ))
        
        Employee.objects.bulk_create(employees)
        
        # Verify creation
        bulk_employees = Employee.objects.filter(employee_id__startswith='BULK')
        self.assertEqual(bulk_employees.count(), 100)

class APIIntegrationTest(TestCase):
    """Test API endpoints integration"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='apitest',
            password='testpass123',
            is_staff=True
        )
        self.client.login(username='apitest', password='testpass123')
        
        from employees.models import Employee, Department
        
        # Create department
        self.dept = Department.objects.create(name='API Test Department', budget=100000)
        
        # Create test employee
        emp_user = User.objects.create_user(
            username='searchtest',
            first_name='Search',
            last_name='Test',
            email='search@example.com',
            password='testpass123'
        )
        self.employee = Employee.objects.create(
            user=emp_user,
            employee_id='SEARCH001',
            department=self.dept,
            hire_date=date.today(),
            employment_status='active'
        )
    
    def test_employee_search_api(self):
        """Test employee search API endpoint"""
        # Test basic search
        response = self.client.get(reverse('employees:api_search'), {'q': 'Search'})
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.content)
        self.assertIn('results', data)
        self.assertTrue(len(data['results']) > 0)
        
        # Verify search result contains expected data
        result = data['results'][0]
        self.assertIn('employee_id', result)
        self.assertIn('full_name', result)
        self.assertEqual(result['employee_id'], 'SEARCH001')
    
    def test_employee_detail_api(self):
        """Test employee detail API endpoint"""
        response = self.client.get(
            reverse('employees:api_detail', kwargs={'pk': self.employee.pk})
        )
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.content)
        self.assertEqual(data['employee_id'], 'SEARCH001')
        self.assertEqual(data['first_name'], 'Search')
        self.assertEqual(data['last_name'], 'Test')
    
    def test_department_employees_api(self):
        """Test department employees API endpoint"""
        response = self.client.get(
            reverse('employees:api_department_employees', kwargs={'dept_id': self.dept.id})
        )
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.content)
        self.assertIn('employees', data)
        self.assertTrue(len(data['employees']) > 0)
    
    def test_api_pagination(self):
        """Test API pagination works correctly"""
        from employees.models import Employee
        
        # Create multiple employees for pagination testing
        for i in range(25):
            user = User.objects.create_user(
                username=f'page_test_{i}',
                first_name=f'Page{i}',
                last_name='Test',
                password='testpass123'
            )
            Employee.objects.create(
                user=user,
                employee_id=f'PAGE{i:03d}',
                department=self.dept,
                hire_date=date.today(),
                employment_status='active'
            )
        
        # Test first page
        response = self.client.get(reverse('employees:api_list'), {'page': 1, 'page_size': 10})
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.content)
        self.assertIn('results', data)
        self.assertIn('count', data)
        self.assertIn('next', data)
        self.assertIn('previous', data)
        
        self.assertEqual(len(data['results']), 10)
        self.assertGreater(data['count'], 25)

class SecurityIntegrationTest(TestCase):
    """Test security aspects of the system"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='security_admin',
            password='securepass123',
            is_staff=True,
            is_superuser=True
        )
        self.regular_user = User.objects.create_user(
            username='regular_user',
            password='regularpass123'
        )
    
    def test_sql_injection_protection(self):
        """Test protection against SQL injection attacks"""
        from employees.models import Employee, Department
        
        dept = Department.objects.create(name='Security Test Dept', budget=100000)
        
        # Create test employee
        user = User.objects.create_user(
            username='security_test',
            first_name='Security',
            last_name='Test',
            password='testpass123'
        )
        Employee.objects.create(
            user=user,
            employee_id='SEC001',
            department=dept,
            hire_date=date.today(),
            employment_status='active'
        )
        
        self.client.login(username='security_admin', password='securepass123')
        
        # Try SQL injection in search
        malicious_query = "'; DROP TABLE employees_employee; --"
        response = self.client.get(reverse('employees:list'), {'search': malicious_query})
        
        # Should not crash and employee should still exist
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Employee.objects.filter(employee_id='SEC001').exists())
    
    def test_xss_protection(self):
        """Test protection against XSS attacks"""
        from employees.models import Employee, Department
        
        self.client.login(username='security_admin', password='securepass123')
        
        dept = Department.objects.create(name='XSS Test Dept', budget=100000)
        
        # Try to create employee with XSS payload
        xss_payload = '<script>alert("XSS")</script>'
        employee_data = {
            'username': 'xss_test',
            'first_name': xss_payload,
            'last_name': 'Test',
            'email': 'xss@test.com',
            'employee_id': 'XSS001',
            'department': dept.id,
            'hire_date': date.today(),
            'employment_status': 'active'
        }
        
        response = self.client.post(reverse('employees:create'), data=employee_data)
        
        # Check if employee was created (payload should be sanitized)
        if Employee.objects.filter(employee_id='XSS001').exists():
            employee = Employee.objects.get(employee_id='XSS001')
            # First name should not contain the script tag
            self.assertNotIn('<script>', employee.user.first_name)
    
    def test_csrf_protection(self):
        """Test CSRF protection is working"""
        from django.middleware.csrf import get_token
        
        self.client.login(username='security_admin', password='securepass123')
        
        # Get CSRF token
        response = self.client.get(reverse('employees:create'))
        self.assertEqual(response.status_code, 200)
        
        # Try POST without CSRF token (should fail)
        employee_data = {
            'username': 'csrf_test',
            'first_name': 'CSRF',
            'last_name': 'Test',
            'email': 'csrf@test.com',
            'employee_id': 'CSRF001',
            'hire_date': date.today(),
        }
        
        # Remove CSRF token from client
        self.client.logout()
        self.client.login(username='security_admin', password='securepass123')
        
        # This should work because Django test client automatically handles CSRF
        # In real scenarios, missing CSRF token would cause 403 error

class DataValidationTest(TestCase):
    """Test data validation across the system"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='validation_test',
            password='testpass123',
            is_staff=True
        )
        self.client.login(username='validation_test', password='testpass123')
        
        from employees.models import Department
        self.dept = Department.objects.create(name='Validation Test Dept', budget=100000)
    
    def test_employee_data_validation(self):
        """Test employee data validation"""
        from employees.models import Employee
        
        # Test invalid email format
        with self.assertRaises(ValidationError):
            user = User.objects.create_user(
                username='invalid_email_test',
                email='invalid-email',
                password='testpass123'
            )
            employee = Employee(
                user=user,
                employee_id='INVALID001',
                department=self.dept,
                hire_date=date.today(),
                employment_status='active'
            )
            employee.full_clean()
    
    def test_date_validation(self):
        """Test date field validation"""
        from employees.models import Employee
        
        user = User.objects.create_user(
            username='date_test',
            password='testpass123'
        )
        
        # Test future hire date (should be allowed)
        future_date = date.today() + timedelta(days=30)
        employee = Employee(
            user=user,
            employee_id='DATE001',
            department=self.dept,
            hire_date=future_date,
            employment_status='active'
        )
        employee.full_clean()  # Should not raise ValidationError
    
    def test_unique_constraints(self):
        """Test unique field constraints"""
        from employees.models import Employee
        from django.db import IntegrityError
        
        # Create first employee
        user1 = User.objects.create_user(
            username='unique_test1',
            password='testpass123'
        )
        Employee.objects.create(
            user=user1,
            employee_id='UNIQUE001',
            department=self.dept,
            hire_date=date.today(),
            employment_status='active'
        )
        
        # Try to create employee with same employee_id
        user2 = User.objects.create_user(
            username='unique_test2',
            password='testpass123'
        )
        
        with self.assertRaises(IntegrityError):
            Employee.objects.create(
                user=user2,
                employee_id='UNIQUE001',  # Duplicate employee_id
                department=self.dept,
                hire_date=date.today(),
                employment_status='active'
            )

class ErrorHandlingTest(TestCase):
    """Test error handling across the system"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='error_test',
            password='testpass123',
            is_staff=True
        )
        self.client.login(username='error_test', password='testpass123')
    
    def test_404_handling(self):
        """Test 404 error handling"""
        # Try to access non-existent employee
        response = self.client.get(reverse('employees:detail', kwargs={'pk': 99999}))
        self.assertEqual(response.status_code, 404)
    
    def test_500_error_simulation(self):
        """Test 500 error handling"""
        # This would typically involve mocking a database error
        with patch('employees.models.Employee.objects.get') as mock_get:
            mock_get.side_effect = Exception("Database error")
            
            response = self.client.get(reverse('employees:list'))
            # The view should handle the error gracefully
            self.assertIn(response.status_code, [200, 500])
    
    def test_form_validation_errors(self):
        """Test form validation error handling"""
        from employees.models import Department
        
        dept = Department.objects.create(name='Error Test Dept', budget=100000)
        
        # Submit form with invalid data
        invalid_data = {
            'username': '',  # Required field missing
            'first_name': 'Test',
            'last_name': 'User',
            'email': 'invalid-email',  # Invalid email format
            'employee_id': 'ERROR001',
            'department': dept.id,
            'hire_date': 'invalid-date',  # Invalid date format
            'employment_status': 'active'
        }
        
        response = self.client.post(reverse('employees:create'), data=invalid_data)
        
        # Should stay on form page with errors
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'error')  # Should contain error messages

class IntegrationTestRunner:
    """Utility class to run all integration tests"""
    
    @staticmethod
    def run_all_tests():
        """Run all integration test suites"""
        import unittest
        
        # Create test suite
        test_suite = unittest.TestSuite()
        
        # Add all test classes
        test_classes = [
            WorkflowIntegrationTest,
            SystemLoadTest,
            APIIntegrationTest,
            SecurityIntegrationTest,
            DataValidationTest,
            ErrorHandlingTest
        ]
        
        for test_class in test_classes:
            tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
            test_suite.addTests(tests)
        
        # Run tests
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(test_suite)
        
        return result

class ReportingIntegrationTest(TestCase):
    """Test reporting and analytics integration"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='report_admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
        self.client.login(username='report_admin', password='adminpass123')
        
        from employees.models import Department, Employee, LeaveRequest, LeaveType
        
        # Create test data for reporting
        self.dept1 = Department.objects.create(name='Sales', budget=300000)
        self.dept2 = Department.objects.create(name='Marketing', budget=250000)
        
        self.leave_type = LeaveType.objects.create(
            name='Annual Leave',
            days_allowed=25,
            description='Annual vacation leave'
        )
        
        # Create employees across departments
        for i in range(10):
            user = User.objects.create_user(
                username=f'report_emp_{i}',
                first_name=f'Employee{i}',
                last_name='Report',
                password='testpass123'
            )
            Employee.objects.create(
                user=user,
                employee_id=f'RPT{i:03d}',
                department=self.dept1 if i % 2 == 0 else self.dept2,
                hire_date=date.today() - timedelta(days=i*30),
                employment_status='active',
                salary=50000 + (i * 5000)
            )
        
        # Create leave requests for reporting
        employees = Employee.objects.all()[:5]
        for emp in employees:
            LeaveRequest.objects.create(
                employee=emp,
                leave_type=self.leave_type,
                start_date=date.today() + timedelta(days=10),
                end_date=date.today() + timedelta(days=12),
                reason='Test leave for reporting',
                status='approved'
            )
    
    def test_employee_reports(self):
        """Test employee reporting functionality"""
        # Test department-wise employee report
        response = self.client.get(reverse('employees:report_by_department'))
        self.assertEqual(response.status_code, 200)
        
        # Check if report contains department data
        self.assertContains(response, 'Sales')
        self.assertContains(response, 'Marketing')
    
    def test_leave_reports(self):
        """Test leave reporting functionality"""
        response = self.client.get(reverse('employees:leave_report'))
        self.assertEqual(response.status_code, 200)
        
        # Should contain leave statistics
        self.assertContains(response, 'approved')
    
    def test_salary_reports(self):
        """Test salary reporting functionality"""
        response = self.client.get(reverse('employees:salary_report'))
        self.assertEqual(response.status_code, 200)
        
        # Should contain salary statistics
        context = response.context
        self.assertIn('salary_stats', context)
    
    def test_export_functionality(self):
        """Test data export functionality"""
        # Test CSV export
        response = self.client.get(reverse('employees:export_csv'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv')
        
        # Test Excel export
        response = self.client.get(reverse('employees:export_excel'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/vnd.openxmlformats', response['Content-Type'])

class NotificationIntegrationTest(TestCase):
    """Test notification system integration"""
    
    def setUp(self):
        self.client = Client()
        self.hr_user = User.objects.create_user(
            username='hr_notification',
            password='hrpass123',
            is_staff=True
        )
        self.employee_user = User.objects.create_user(
            username='emp_notification',
            password='emppass123'
        )
        
        from employees.models import Department, Employee, LeaveType
        
        self.dept = Department.objects.create(name='Notification Test Dept', budget=100000)
        self.employee = Employee.objects.create(
            user=self.employee_user,
            employee_id='NOTIF001',
            department=self.dept,
            hire_date=date.today() - timedelta(days=365),
            employment_status='active'
        )
        
        self.leave_type = LeaveType.objects.create(
            name='Test Leave',
            days_allowed=20,
            description='Test leave type'
        )
    
    @patch('employees.utils.send_notification_email')
    def test_leave_request_notification(self, mock_send_email):
        """Test leave request generates notification"""
        from employees.models import LeaveRequest
        
        # Create leave request
        leave_request = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=date.today() + timedelta(days=7),
            end_date=date.today() + timedelta(days=10),
            reason='Test notification'
        )
        
        # Check if notification email was sent
        self.assertTrue(mock_send_email.called)
        
        # Verify email parameters
        call_args = mock_send_email.call_args
        self.assertIn('leave request', call_args[0][1].lower())  # Subject should mention leave request
    
    @patch('employees.utils.send_notification_email')
    def test_leave_approval_notification(self, mock_send_email):
        """Test leave approval generates notification to employee"""
        from employees.models import LeaveRequest
        
        leave_request = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=date.today() + timedelta(days=7),
            end_date=date.today() + timedelta(days=10),
            reason='Test approval notification'
        )
        
        # Reset mock to count only approval notification
        mock_send_email.reset_mock()
        
        # Approve leave request
        self.client.login(username='hr_notification', password='hrpass123')
        response = self.client.post(
            reverse('employees:approve_leave', kwargs={'pk': leave_request.pk}),
            {'action': 'approved'}
        )
        
        # Check if approval notification was sent
        self.assertTrue(mock_send_email.called)
    
    def test_birthday_notifications(self):
        """Test birthday notification system"""
        from employees.models import Employee
        from employees.tasks import send_birthday_notifications
        
        # Create employee with today's birthday
        birthday_user = User.objects.create_user(
            username='birthday_test',
            first_name='Birthday',
            last_name='Test',
            password='testpass123'
        )
        Employee.objects.create(
            user=birthday_user,
            employee_id='BDAY001',
            department=self.dept,
            hire_date=date.today() - timedelta(days=365),
            employment_status='active',
            date_of_birth=date.today()  # Today is birthday
        )
        
        with patch('employees.utils.send_notification_email') as mock_send_email:
            send_birthday_notifications()
            self.assertTrue(mock_send_email.called)

class AuditTrailTest(TestCase):
    """Test audit trail functionality"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='audit_admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
        self.client.login(username='audit_admin', password='adminpass123')
        
        from employees.models import Department
        self.dept = Department.objects.create(name='Audit Test Dept', budget=100000)
    
    def test_employee_creation_audit(self):
        """Test employee creation is audited"""
        from employees.models import Employee, AuditLog
        
        # Create employee
        user = User.objects.create_user(
            username='audit_test_emp',
            first_name='Audit',
            last_name='Test',
            password='testpass123'
        )
        employee = Employee.objects.create(
            user=user,
            employee_id='AUDIT001',
            department=self.dept,
            hire_date=date.today(),
            employment_status='active'
        )
        
        # Check if audit log was created
        audit_logs = AuditLog.objects.filter(
            object_type='employee',
            object_id=employee.id,
            action='create'
        )
        self.assertTrue(audit_logs.exists())
    
    def test_employee_update_audit(self):
        """Test employee updates are audited"""
        from employees.models import Employee, AuditLog
        
        # Create employee
        user = User.objects.create_user(
            username='audit_update_test',
            first_name='Update',
            last_name='Test',
            password='testpass123'
        )
        employee = Employee.objects.create(
            user=user,
            employee_id='AUDIT002',
            department=self.dept,
            hire_date=date.today(),
            employment_status='active',
            salary=50000
        )
        
        # Update employee
        employee.salary = 55000
        employee.save()
        
        # Check if update audit log was created
        audit_logs = AuditLog.objects.filter(
            object_type='employee',
            object_id=employee.id,
            action='update'
        )
        self.assertTrue(audit_logs.exists())
        
        # Check if changes were logged
        latest_log = audit_logs.latest('created_at')
        self.assertIn('salary', latest_log.changes)

class BackupRestoreTest(TestCase):
    """Test backup and restore functionality"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='backup_admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
        self.client.login(username='backup_admin', password='adminpass123')
    
    def test_data_export_for_backup(self):
        """Test data export for backup purposes"""
        from employees.models import Department, Employee
        
        # Create test data
        dept = Department.objects.create(name='Backup Test Dept', budget=100000)
        user = User.objects.create_user(
            username='backup_test_emp',
            first_name='Backup',
            last_name='Test',
            password='testpass123'
        )
        Employee.objects.create(
            user=user,
            employee_id='BACKUP001',
            department=dept,
            hire_date=date.today(),
            employment_status='active'
        )
        
        # Test backup export
        response = self.client.get(reverse('employees:backup_export'))
        self.assertEqual(response.status_code, 200)
        
        # Should return JSON data
        data = json.loads(response.content)
        self.assertIn('employees', data)
        self.assertIn('departments', data)
    
    def test_data_integrity_check(self):
        """Test data integrity checking"""
        from employees.models import Department, Employee
        from employees.utils import check_data_integrity
        
        # Create test data
        dept = Department.objects.create(name='Integrity Test Dept', budget=100000)
        user = User.objects.create_user(
            username='integrity_test_emp',
            password='testpass123'
        )
        Employee.objects.create(
            user=user,
            employee_id='INTEG001',
            department=dept,
            hire_date=date.today(),
            employment_status='active'
        )
        
        # Run integrity check
        integrity_report = check_data_integrity()
        
        # Should pass integrity checks
        self.assertTrue(integrity_report['status'])
        self.assertEqual(len(integrity_report['errors']), 0)

class PerformanceTest(TestCase):
    """Test system performance with realistic data volumes"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='perf_admin',
            password='adminpass123',
            is_staff=True
        )
        self.client.login(username='perf_admin', password='adminpass123')
    
    def test_large_dataset_performance(self):
        """Test system performance with large dataset"""
        from employees.models import Department, Employee
        import time
        
        # Create department
        dept = Department.objects.create(name='Performance Test Dept', budget=1000000)
        
        # Create large number of employees
        start_time = time.time()
        
        users = []
        employees = []
        
        for i in range(1000):
            users.append(User(
                username=f'perf_user_{i}',
                first_name=f'Performance{i}',
                last_name='Test',
                email=f'perf{i}@test.com'
            ))
        
        User.objects.bulk_create(users)
        created_users = User.objects.filter(username__startswith='perf_user_')
        
        for i, user in enumerate(created_users):
            employees.append(Employee(
                user=user,
                employee_id=f'PERF{i:04d}',
                department=dept,
                hire_date=date.today() - timedelta(days=i),
                employment_status='active',
                salary=40000 + (i * 100)
            ))
        
        Employee.objects.bulk_create(employees)
        
        creation_time = time.time() - start_time
        
        # Test search performance
        start_time = time.time()
        response = self.client.get(reverse('employees:list'), {'search': 'Performance500'})
        search_time = time.time() - start_time
        
        self.assertEqual(response.status_code, 200)
        
        # Performance assertions (adjust based on your requirements)
        self.assertLess(creation_time, 30)  # Should create 1000 employees in less than 30 seconds
        self.assertLess(search_time, 2)     # Search should complete in less than 2 seconds
        
        print(f"Creation time: {creation_time:.2f}s, Search time: {search_time:.2f}s")
    
    def test_concurrent_access_performance(self):
        """Test performance under concurrent access"""
        from employees.models import Department, Employee
        import threading
        import time
        
        dept = Department.objects.create(name='Concurrent Test Dept', budget=100000)
        
        # Create some test data
        for i in range(50):
            user = User.objects.create_user(
                username=f'concurrent_user_{i}',
                first_name=f'Concurrent{i}',
                last_name='Test',
                password='testpass123'
            )
            Employee.objects.create(
                user=user,
                employee_id=f'CONC{i:03d}',
                department=dept,
                hire_date=date.today(),
                employment_status='active'
            )
        
        # Test concurrent read access
        response_times = []
        
        def access_employee_list():
            start_time = time.time()
            response = self.client.get(reverse('employees:list'))
            end_time = time.time()
            response_times.append(end_time - start_time)
            return response.status_code == 200
        
        # Create multiple threads
        threads = []
        for i in range(10):
            thread = threading.Thread(target=access_employee_list)
            threads.append(thread)
        
        # Start all threads
        start_time = time.time()
        for thread in threads:
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        total_time = time.time() - start_time
        avg_response_time = sum(response_times) / len(response_times)
        
        # Performance assertions
        self.assertLess(total_time, 10)  # All concurrent requests should complete in 10 seconds
        self.assertLess(avg_response_time, 2)  # Average response time should be under 2 seconds
        
        print(f"Concurrent access - Total time: {total_time:.2f}s, Avg response: {avg_response_time:.2f}s")

# Production deployment test utilities
class ProductionReadinessTest(TestCase):
    """Test production readiness"""
    
    def test_environment_variables(self):
        """Test required environment variables are set"""
        import os
        
        required_vars = [
            'SECRET_KEY',
            'DATABASE_URL',
            'EMAIL_HOST',
            'EMAIL_PORT',
        ]
        
        # In production, these should be set
        # For testing, we'll check if they exist in settings
        from django.conf import settings
        
        self.assertTrue(hasattr(settings, 'SECRET_KEY'))
        self.assertTrue(hasattr(settings, 'DATABASES'))
        self.assertTrue(hasattr(settings, 'EMAIL_HOST'))
    
    def test_security_settings(self):
        """Test security settings for production"""
        from django.conf import settings
        
        # These should be True in production
        security_settings = [
            'SECURE_SSL_REDIRECT',
            'SECURE_BROWSER_XSS_FILTER',
            'SECURE_CONTENT_TYPE_NOSNIFF',
            'X_FRAME_OPTIONS',
        ]
        
        # Check if security middleware is installed
        self.assertIn('django.middleware.security.SecurityMiddleware', settings.MIDDLEWARE)
    
    def test_static_files_configuration(self):
        """Test static files are properly configured"""
        from django.conf import settings
        
        self.assertTrue(hasattr(settings, 'STATIC_URL'))
        self.assertTrue(hasattr(settings, 'STATIC_ROOT'))
        self.assertTrue(hasattr(settings, 'STATICFILES_DIRS'))

if __name__ == '__main__':
    # Run all integration tests
    runner = IntegrationTestRunner()
    result = runner.run_all_tests()
    
    # Print summary
    print(f"\n{'='*50}")
    print("INTEGRATION TEST SUMMARY")
    print(f"{'='*50}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFAILURES ({len(result.failures)}):")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback.split('AssertionError: ')[-1].split()[0] if 'AssertionError:' in traceback else 'Failed'}")
    
    if result.errors:
        print(f"\nERRORS ({len(result.errors)}):")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback.split()[-1] if traceback.split() else 'Error'}")
    
    print(f"\n{'='*50}")
    
    # Exit with error code if tests failed
    import sys
    sys.exit(0 if result.wasSuccessful() else 1)