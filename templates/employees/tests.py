from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from datetime import date, timedelta
from .models import Department, Position, Employee, LeaveType, LeaveRequest, PerformanceReview, Attendance
from .forms import EmployeeForm, LeaveRequestForm # type: ignore

class DepartmentModelTest(TestCase):
    """Test Department model"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='manager', password='testpass123')
        self.department = Department.objects.create(
            name='IT Department',
            description='Information Technology',
            manager=self.user,
            budget=100000
        )
    
    def test_department_creation(self):
        """Test department is created correctly"""
        self.assertEqual(self.department.name, 'IT Department')
        self.assertEqual(self.department.manager, self.user)
        self.assertEqual(self.department.budget, 100000)
        self.assertEqual(str(self.department), 'IT Department')
    
    def test_employee_count(self):
        """Test employee count property"""
        self.assertEqual(self.department.employee_count, 0)
        
        # Create an employee
        user = User.objects.create_user(username='employee1', password='testpass123')
        Employee.objects.create(
            user=user,
            employee_id='EMP001',
            department=self.department,
            hire_date=date.today()
        )
        
        self.assertEqual(self.department.employee_count, 1)

class EmployeeModelTest(TestCase):
    """Test Employee model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='johndoe',
            first_name='John',
            last_name='Doe',
            email='john@example.com',
            password='testpass123'
        )
        self.department = Department.objects.create(name='HR Department')
        self.position = Position.objects.create(
            title='HR Manager',
            department=self.department
        )
        self.employee = Employee.objects.create(
            user=self.user,
            employee_id='EMP001',
            department=self.department,
            position=self.position,
            hire_date=date(2020, 1, 1),
            employment_type='full_time',
            salary=60000,
            date_of_birth=date(1990, 5, 15)
        )
    
    def test_employee_creation(self):
        """Test employee is created correctly"""
        self.assertEqual(self.employee.employee_id, 'EMP001')
        self.assertEqual(self.employee.department, self.department)
        self.assertEqual(self.employee.position, self.position)
        self.assertEqual(self.employee.salary, 60000)
        self.assertEqual(str(self.employee), 'John Doe (EMP001)')
    
    def test_employee_age(self):
        """Test age calculation"""
        expected_age = date.today().year - 1990
        self.assertEqual(self.employee.age, expected_age)
    
    def test_years_of_service(self):
        """Test years of service calculation"""
        expected_years = (date.today() - date(2020, 1, 1)).days // 365
        self.assertEqual(self.employee.years_of_service, expected_years)
    
    def test_get_absolute_url(self):
        """Test get_absolute_url method"""
        expected_url = reverse('employees:detail', kwargs={'pk': self.employee.pk})
        self.assertEqual(self.employee.get_absolute_url(), expected_url)

class LeaveRequestModelTest(TestCase):
    """Test LeaveRequest model"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='employee', password='testpass123')
        self.employee = Employee.objects.create(
            user=self.user,
            employee_id='EMP001',
            hire_date=date.today()
        )
        self.leave_type = LeaveType.objects.create(
            name='Annual Leave',
            days_allowed=25
        )
        self.leave_request = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=date.today() + timedelta(days=1),
            end_date=date.today() + timedelta(days=5),
            reason='Family vacation'
        )
    
    def test_leave_request_creation(self):
        """Test leave request is created correctly"""
        self.assertEqual(self.leave_request.employee, self.employee)
        self.assertEqual(self.leave_request.leave_type, self.leave_type)
        self.assertEqual(self.leave_request.status, 'pending')
        self.assertEqual(self.leave_request.reason, 'Family vacation')
    
    def test_leave_duration(self):
        """Test duration calculation"""
        self.assertEqual(self.leave_request.duration, 5)

class AttendanceModelTest(TestCase):
    """Test Attendance model"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='employee', password='testpass123')
        self.employee = Employee.objects.create(
            user=self.user,
            employee_id='EMP001',
            hire_date=date.today()
        )
        self.attendance = Attendance.objects.create(
            employee=self.employee,
            date=date.today(),
            check_in=timezone.now().time().replace(hour=9, minute=0),
            check_out=timezone.now().time().replace(hour=17, minute=30),
            is_present=True
        )
    
    def test_attendance_creation(self):
        """Test attendance record is created correctly"""
        self.assertEqual(self.attendance.employee, self.employee)
        self.assertEqual(self.attendance.date, date.today())
        self.assertTrue(self.attendance.is_present)
    
    def test_hours_worked(self):
        """Test hours worked calculation"""
        hours = self.attendance.hours_worked
        self.assertAlmostEqual(hours, 8.5, places=1)

class EmployeeViewTest(TestCase):
    """Test Employee views"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.employee_user = User.objects.create_user(
            username='employee',
            first_name='John',
            last_name='Doe',
            password='testpass123'
        )
        self.department = Department.objects.create(name='Test Department')
        self.employee = Employee.objects.create(
            user=self.employee_user,
            employee_id='EMP001',
            department=self.department,
            hire_date=date.today()
        )
        self.client.login(username='testuser', password='testpass123')
    
    def test_employee_list_view(self):
        """Test employee list view"""
        response = self.client.get(reverse('employees:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
        self.assertContains(response, 'EMP001')
    
    def test_employee_detail_view(self):
        """Test employee detail view"""
        response = self.client.get(reverse('employees:detail', kwargs={'pk': self.employee.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
        self.assertContains(response, 'EMP001')
    
    def test_employee_dashboard_view(self):
        """Test employee dashboard view"""
        response = self.client.get(reverse('employees:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Employee Management Dashboard')
    
    def test_employee_search(self):
        """Test employee search functionality"""
        response = self.client.get(reverse('employees:list'), {'search': 'John'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')
    
    def test_employee_filter_by_department(self):
        """Test filtering employees by department"""
        response = self.client.get(reverse('employees:list'), {'department': self.department.id})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'John Doe')

class EmployeeFormTest(TestCase):
    """Test Employee forms"""
    
    def setUp(self):
        self.department = Department.objects.create(name='Test Department')
        self.position = Position.objects.create(
            title='Test Position',
            department=self.department
        )
    
    def test_employee_form_valid(self):
        """Test valid employee form"""
        form_data = {
            'username': 'newemployee',
            'first_name': 'New',
            'last_name': 'Employee',
            'email': 'new@example.com',
            'employee_id': 'EMP002',
            'department': self.department.id,
            'position': self.position.id,
            'hire_date': date.today(),
            'employment_type': 'full_time',
            'employment_status': 'active'
        }
        form = EmployeeForm(data=form_data)
        self.assertTrue(form.is_valid())
    
    def test_employee_form_invalid_duplicate_username(self):
        """Test form with duplicate username"""
        User.objects.create_user(username='existing', password='testpass123')
        
        form_data = {
            'username': 'existing',
            'first_name': 'Test',
            'last_name': 'User',
            'email': 'test@example.com',
            'employee_id': 'EMP003',
            'hire_date': date.today(),
        }
        form = EmployeeForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('username', form.errors)

class LeaveRequestFormTest(TestCase):
    """Test Leave Request forms"""
    
    def setUp(self):
        self.leave_type = LeaveType.objects.create(
            name='Test Leave',
            days_allowed=10
        )
    
    def test_leave_request_form_valid(self):
        """Test valid leave request form"""
        start_date = date.today() + timedelta(days=1)
        end_date = date.today() + timedelta(days=3)
        
        form_data = {
            'leave_type': self.leave_type.id,
            'start_date': start_date,
            'end_date': end_date,
            'reason': 'Personal reasons'
        }
        form = LeaveRequestForm(data=form_data)
        self.assertTrue(form.is_valid())
    
    def test_leave_request_form_invalid_dates(self):
        """Test form with invalid date range"""
        start_date = date.today() + timedelta(days=3)
        end_date = date.today() + timedelta(days=1)  # End date before start date
        
        form_data = {
            'leave_type': self.leave_type.id,
            'start_date': start_date,
            'end_date': end_date,
            'reason': 'Personal reasons'
        }
        form = LeaveRequestForm(data=form_data)
        self.assertFalse(form.is_valid())

class DatabaseIntegrityTest(TestCase):
    """Test database relationships and constraints"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass123')
        self.department = Department.objects.create(name='Test Department')
        self.employee = Employee.objects.create(
            user=self.user,
            employee_id='EMP001',
            department=self.department,
            hire_date=date.today()
        )
    
    def test_unique_employee_id(self):
        """Test that employee IDs must be unique"""
        with self.assertRaises(Exception):
            user2 = User.objects.create_user(username='testuser2', password='testpass123')
            Employee.objects.create(
                user=user2,
                employee_id='EMP001',  # Duplicate ID
                hire_date=date.today()
            )
    
    def test_department_deletion_cascade(self):
        """Test what happens when department is deleted"""
        self.assertEqual(self.employee.department, self.department)
        
        # Delete department
        self.department.delete()
        
        # Refresh employee from database
        self.employee.refresh_from_db()
        self.assertIsNone(self.employee.department)

class PerformanceTest(TestCase):
    """Test system performance with larger datasets"""
    
    def setUp(self):
        # Create multiple departments
        self.departments = []
        for i in range(5):
            dept = Department.objects.create(name=f'Department {i}')
            self.departments.append(dept)
        
        # Create multiple employees
        self.employees = []
        for i in range(50):
            user = User.objects.create_user(
                username=f'user{i}',
                first_name=f'First{i}',
                last_name=f'Last{i}',
                password='testpass123'
            )
            employee = Employee.objects.create(
                user=user,
                employee_id=f'EMP{i:03d}',
                department=self.departments[i % 5],
                hire_date=date.today() - timedelta(days=i*10)
            )
            self.employees.append(employee)
    
    def test_employee_list_performance(self):
        """Test employee list view with many employees"""
        client = Client()
        user = User.objects.create_user(username='admin', password='testpass123')
        client.login(username='admin', password='testpass123')
        
        import time
        start_time = time.time()
        response = client.get(reverse('employees:list'))
        end_time = time.time()
        
        self.assertEqual(response.status_code, 200)
        # Should load in less than 2 seconds
        self.assertLess(end_time - start_time, 2.0)
    
    def test_search_performance(self):
        """Test search functionality with many employees"""
        client = Client()
        user = User.objects.create_user(username='admin', password='testpass123')
        client.login(username='admin', password='testpass123')
        
        import time
        start_time = time.time()
        response = client.get(reverse('employees:list'), {'search': 'First1'})
        end_time = time.time()
        
        self.assertEqual(response.status_code, 200)
        # Search should be fast
        self.assertLess(end_time - start_time, 1.0)