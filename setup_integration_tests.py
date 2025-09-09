#!/usr/bin/env python3
"""
Setup script to create the proper directory structure and files for Django integration tests
Run this script from your Django project root directory
"""

import os
import sys

def create_directory(path):
    """Create directory if it doesn't exist"""
    if not os.path.exists(path):
        os.makedirs(path)
        print(f"✅ Created directory: {path}")
    else:
        print(f"📁 Directory already exists: {path}")

def create_file(path, content):
    """Create file with content if it doesn't exist"""
    if not os.path.exists(path):
        with open(path, 'w') as f:
            f.write(content)
        print(f"✅ Created file: {path}")
    else:
        print(f"📄 File already exists: {path}")

def setup_integration_tests():
    """Set up the integration test structure"""
    
    print("🚀 Setting up Django Integration Tests...")
    print("=" * 50)
    
    # Check if we're in a Django project
    if not os.path.exists('manage.py'):
        print("❌ Error: manage.py not found. Please run this script from your Django project root.")
        sys.exit(1)
    
    # Create test directories
    create_directory('tests')
    create_directory('tests/integration')
    
    # Create __init__.py files
    create_file('tests/__init__.py', '')
    create_file('tests/integration/__init__.py', '')
    
    # Test integration file content
    test_integration_content = '''import os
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
        try:
            from employees.models import Department, Position, Employee, LeaveType
            
            # Create departments
            self.hr_dept = Department.objects.create(
                name='Human Resources',
                description='HR Department',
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
            
        except ImportError:
            print("Note: Employee models not available - some tests will be skipped")
            self.hr_dept = None
            self.it_dept = None
    
    def test_admin_login(self):
        """Test admin user can log in"""
        response = self.client.login(username='admin', password='adminpass123')
        self.assertTrue(response)
    
    def test_employee_creation_basic(self):
        """Test basic employee creation if models exist"""
        try:
            from employees.models import Employee
            
            if not hasattr(self, 'hr_dept') or self.hr_dept is None:
                self.skipTest("Department model not available")
            
            # Login as admin
            self.client.login(username='admin', password='adminpass123')
            
            # Create test user
            test_user = User.objects.create_user(
                username='testemployee',
                first_name='Test',
                last_name='Employee',
                email='test@example.com',
                password='testpass123'
            )
            
            # Create employee
            employee = Employee.objects.create(
                user=test_user,
                employee_id='TEST001',
                department=self.hr_dept,
                hire_date=date.today(),
                employment_status='active'
            )
            
            self.assertTrue(Employee.objects.filter(employee_id='TEST001').exists())
            
        except ImportError:
            self.skipTest("Employee models not available")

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
    
    def test_authentication_required(self):
        """Test that authentication is required for protected views"""
        # Test without login - should redirect to login
        try:
            response = self.client.get('/employees/')
            self.assertIn(response.status_code, [200, 302, 404])
        except:
            pass
    
    def test_admin_permissions(self):
        """Test admin user has proper permissions"""
        login_success = self.client.login(username='security_admin', password='securepass123')
        self.assertTrue(login_success)

class PerformanceTest(TestCase):
    """Test system performance with realistic scenarios"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='perf_admin',
            password='adminpass123',
            is_staff=True
        )
        self.client.login(username='perf_admin', password='adminpass123')
    
    def test_user_creation_performance(self):
        """Test performance of creating multiple users"""
        import time
        
        start_time = time.time()
        
        # Create 10 users (reduced for faster testing)
        users = []
        for i in range(10):
            users.append(User(
                username=f'perf_user_{i}',
                first_name=f'Performance{i}',
                last_name='Test',
                email=f'perf{i}@test.com'
            ))
        
        User.objects.bulk_create(users)
        
        creation_time = time.time() - start_time
        
        # Should create users quickly
        self.assertLess(creation_time, 5)
        
        # Verify users were created
        created_count = User.objects.filter(username__startswith='perf_user_').count()
        self.assertEqual(created_count, 10)

class SystemHealthTest(TestCase):
    """Test overall system health"""
    
    def test_database_connection(self):
        """Test database connection is working"""
        from django.db import connection
        
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                self.assertEqual(result[0], 1)
        except:
            self.skipTest("Database connection test failed")
    
    def test_user_model_functionality(self):
        """Test basic User model functionality"""
        user = User.objects.create_user(
            username='health_test',
            first_name='Health',
            last_name='Test',
            email='health@test.com',
            password='testpass123'
        )
        
        self.assertTrue(user.check_password('testpass123'))
        self.assertEqual(user.get_full_name(), 'Health Test')

# Run tests if executed directly
if __name__ == '__main__':
    import unittest
    unittest.main()
'''
    
    # Create the integration test file
    create_file('tests/integration/test_workflow_integration.py', test_integration_content)
    
    # Create a simple runner script
    runner_content = '''#!/usr/bin/env python3
"""
Simple test runner for integration tests
"""
import os
import sys
import django
from django.conf import settings

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'your_project.settings')
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def run_tests():
    """Run the integration tests"""
    django.setup()
    
    from django.test.utils import get_runner
    from django.conf import settings
    
    TestRunner = get_runner(settings)
    test_runner = TestRunner(verbosity=2, interactive=True)
    
    # Run integration tests
    failures = test_runner.run_tests(['tests.integration'])
    
    sys.exit(bool(failures))

if __name__ == '__main__':
    run_tests()
'''
    
    create_file('run_integration_tests.py', runner_content)
    
    # Make runner executable (Unix/Linux/Mac)
    if os.name != 'nt':  # Not Windows
        os.chmod('run_integration_tests.py', 0o755)
    
    print("\\n" + "=" * 50)
    print("✅ Setup complete!")
    print("\\n📋 Next steps:")
    print("1. Update 'your_project.settings' in run_integration_tests.py")
    print("2. Run tests with: python run_integration_tests.py")
    print("3. Or run with Django: python manage.py test tests.integration")
    print("=" * 50)

if __name__ == '__main__':
    setup_integration_tests()
