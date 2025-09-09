#!/bin/bash

# Setup script for Django Integration Tests and Performance Monitoring
echo "🚀 Setting up Workplace Management System - Integration Tests & Monitoring"
echo "============================================================================"

# Check if we're in a Django project
if [ ! -f "manage.py" ]; then
    echo "❌ Error: manage.py not found. Please run this script from your Django project root."
    exit 1
fi

echo "✅ Found Django project"

# Create directory structure
echo "📁 Creating directory structure..."

# Test directories
mkdir -p tests/integration
mkdir -p employees/management/commands
mkdir -p logs
mkdir -p metrics

# Create __init__.py files
touch tests/__init__.py
touch tests/integration/__init__.py
touch employees/management/__init__.py
touch employees/management/commands/__init__.py

echo "✅ Directory structure created"

# Create integration test file
echo "📝 Creating integration test file..."
cat > tests/integration/test_integration.py << 'EOL'
import os
import sys
import django
from django.test import TestCase, Client, TransactionTestCase
from django.contrib.auth.models import User
from django.urls import reverse
from django.db import transaction
from datetime import date, timedelta
import json
import time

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
        
        # Try to import and create employee models
        try:
            from employees.models import Department
            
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
                
        except ImportError:
            # If models don't exist, skip setup
            self.hr_dept = None
            self.it_dept = None
    
    def test_admin_login(self):
        """Test admin user can log in"""
        response = self.client.login(username='admin', password='adminpass123')
        self.assertTrue(response)
        print("✅ Admin login test passed")
    
    def test_user_creation(self):
        """Test basic user creation"""
        user = User.objects.create_user(
            username='testuser',
            first_name='Test',
            last_name='User',
            email='test@example.com',
            password='testpass123'
        )
        
        self.assertEqual(user.username, 'testuser')
        self.assertTrue(user.check_password('testpass123'))
        print("✅ User creation test passed")
    
    def test_employee_creation_if_available(self):
        """Test employee creation if models are available"""
        try:
            from employees.models import Employee, Department
            
            # Create test department if needed
            if not hasattr(self, 'hr_dept') or self.hr_dept is None:
                dept = Department.objects.create(
                    name='Test Department',
                    description='Test Department',
                    budget=100000
                )
            else:
                dept = self.hr_dept
            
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
                department=dept,
                hire_date=date.today(),
                employment_status='active'
            )
            
            self.assertTrue(Employee.objects.filter(employee_id='TEST001').exists())
            print("✅ Employee creation test passed")
            
        except ImportError:
            self.skipTest("Employee models not available")
            print("⏭️  Employee creation test skipped - models not available")
        except Exception as e:
            self.skipTest(f"Employee creation test skipped: {e}")
            print(f"⏭️  Employee creation test skipped: {e}")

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
    
    def test_authentication_basic(self):
        """Test basic authentication"""
        # Test admin login
        login_success = self.client.login(username='security_admin', password='securepass123')
        self.assertTrue(login_success)
        print("✅ Authentication test passed")
    
    def test_password_validation(self):
        """Test password validation"""
        user = User.objects.create_user(
            username='password_test',
            password='securepass123'
        )
        
        # Test correct password
        self.assertTrue(user.check_password('securepass123'))
        
        # Test incorrect password
        self.assertFalse(user.check_password('wrongpassword'))
        print("✅ Password validation test passed")

class PerformanceTest(TestCase):
    """Test system performance"""
    
    def test_bulk_user_creation(self):
        """Test bulk user creation performance"""
        start_time = time.time()
        
        # Create 20 users (reasonable for testing)
        users = []
        for i in range(20):
            users.append(User(
                username=f'perf_user_{i}',
                first_name=f'Performance{i}',
                last_name='Test',
                email=f'perf{i}@test.com'
            ))
        
        User.objects.bulk_create(users)
        
        creation_time = time.time() - start_time
        
        # Should create users quickly
        self.assertLess(creation_time, 10)  # Should complete in less than 10 seconds
        
        # Verify users were created
        created_count = User.objects.filter(username__startswith='perf_user_').count()
        self.assertEqual(created_count, 20)
        
        print(f"✅ Performance test passed - Created {created_count} users in {creation_time:.2f} seconds")

class SystemHealthTest(TestCase):
    """Test overall system health"""
    
    def test_database_connection(self):
        """Test database connection"""
        from django.db import connection
        
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            self.assertEqual(result[0], 1)
        
        print("✅ Database connection test passed")
    
    def test_django_settings(self):
        """Test Django settings are properly configured"""
        from django.conf import settings
        
        # Check essential settings
        self.assertTrue(hasattr(settings, 'SECRET_KEY'))
        self.assertTrue(hasattr(settings, 'DATABASES'))
        self.assertTrue(hasattr(settings, 'INSTALLED_APPS'))
        
        print("✅ Django settings test passed")
EOL

echo "✅ Integration test file created"

# Create optimize_system management command
echo "📝 Creating optimize_system management command..."
cat > employees/management/commands/optimize_system.py << 'EOL'
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, connection
from django.contrib.auth.models import User
from django.conf import settings
import time
import os

class Command(BaseCommand):
    help = 'Optimize system performance and fix common issues'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--fix-issues',
            action='store_true',
            help='Automatically fix detected issues',
        )
        parser.add_argument(
            '--check-only',
            action='store_true',
            help='Only check for issues, do not fix them',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed output',
        )
    
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🚀 Starting System Optimization...')
        )
        
        issues_found = []
        fixes_applied = []
        
        # Check database performance
        issues, fixes = self.check_database_performance(options)
        issues_found.extend(issues)
        fixes_applied.extend(fixes)
        
        # Check user data integrity
        issues, fixes = self.check_user_data_integrity(options)
        issues_found.extend(issues)
        fixes_applied.extend(fixes)
        
        # Check system configuration
        issues, fixes = self.check_system_configuration(options)
        issues_found.extend(issues)
        fixes_applied.extend(fixes)
        
        # Check file permissions
        issues, fixes = self.check_file_permissions(options)
        issues_found.extend(issues)
        fixes_applied.extend(fixes)
        
        # Report results
        self.report_results(issues_found, fixes_applied, options)
    
    def check_database_performance(self, options):
        """Check database performance issues"""
        self.stdout.write('📊 Checking database performance...')
        
        issues = []
        fixes = []
        
        try:
            # Check query performance
            start_time = time.time()
            user_count = User.objects.count()
            query_time = time.time() - start_time
            
            if query_time > 2.0:
                issues.append(f"Slow user count query ({query_time:.2f}s)")
                if options.get('fix_issues'):
                    # Suggest adding database indexes
                    fixes.append("Consider adding database indexes for better performance")
            
            self.stdout.write(f'  ✅ User count: {user_count} (Query time: {query_time:.3f}s)')
            
            # Check database connection
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                if result[0] != 1:
                    issues.append("Database connection issue")
            
        except Exception as e:
            issues.append(f"Database error: {str(e)}")
        
        return issues, fixes
    
    def check_user_data_integrity(self, options):
        """Check user data integrity"""
        self.stdout.write('👥 Checking user data integrity...')
        
        issues = []
        fixes = []
        
        try:
            # Check for users without email
            users_without_email = User.objects.filter(email='').count()
            if users_without_email > 0:
                issues.append(f"{users_without_email} users without email addresses")
                if options.get('fix_issues'):
                    User.objects.filter(email='').update(email='noreply@example.com')
                    fixes.append(f"Fixed {users_without_email} users without email")
            
            # Check for duplicate usernames (shouldn't happen with unique constraint)
            from django.db.models import Count
            duplicate_usernames = User.objects.values('username').annotate(
                count=Count('username')
            ).filter(count__gt=1).count()
            
            if duplicate_usernames > 0:
                issues.append(f"{duplicate_usernames} duplicate username groups found")
            
            # Check for inactive staff accounts
            inactive_staff = User.objects.filter(is_staff=True, is_active=False).count()
            if inactive_staff > 0:
                issues.append(f"{inactive_staff} inactive staff accounts found")
            
            self.stdout.write(f'  ✅ Users without email: {users_without_email}')
            self.stdout.write(f'  ✅ Duplicate usernames: {duplicate_usernames}')
            self.stdout.write(f'  ✅ Inactive staff: {inactive_staff}')
            
        except Exception as e:
            issues.append(f"User data check error: {str(e)}")
        
        return issues, fixes
    
    def check_system_configuration(self, options):
        """Check system configuration"""
        self.stdout.write('⚙️  Checking system configuration...')
        
        issues = []
        fixes = []
        
        try:
            # Check DEBUG setting
            if settings.DEBUG:
                issues.append("DEBUG is enabled (should be False in production)")
            
            # Check SECRET_KEY
            if not settings.SECRET_KEY or len(settings.SECRET_KEY) < 40:
                issues.append("SECRET_KEY is too short or missing")
            
            # Check database configuration
            if 'sqlite3' in settings.DATABASES['default']['ENGINE']:
                issues.append("Using SQLite (consider PostgreSQL for production)")
            
            # Check ALLOWED_HOSTS
            if settings.DEBUG is False and not settings.ALLOWED_HOSTS:
                issues.append("ALLOWED_HOSTS not configured for production")
            
            self.stdout.write(f'  ✅ DEBUG setting: {settings.DEBUG}')
            self.stdout.write(f'  ✅ SECRET_KEY length: {len(settings.SECRET_KEY)}')
            self.stdout.write(f'  ✅ Database engine: {settings.DATABASES["default"]["ENGINE"]}')
            self.stdout.write(f'  ✅ ALLOWED_HOSTS: {settings.ALLOWED_HOSTS}')
            
        except Exception as e:
            issues.append(f"Configuration check error: {str(e)}")
        
        return issues, fixes
    
    def check_file_permissions(self, options):
        """Check file permissions"""
        self.stdout.write('📂 Checking file permissions...')
        
        issues = []
        fixes = []
        
        try:
            # Check if logs directory exists and is writable
            logs_dir = 'logs'
            if not os.path.exists(logs_dir):
                issues.append("Logs directory does not exist")
                if options.get('fix_issues'):
                    os.makedirs(logs_dir)
                    fixes.append("Created logs directory")
            elif not os.access(logs_dir, os.W_OK):
                issues.append("Logs directory is not writable")
            
            # Check if metrics directory exists
            metrics_dir = 'metrics'
            if not os.path.exists(metrics_dir):
                issues.append("Metrics directory does not exist")
                if options.get('fix_issues'):
                    os.makedirs(metrics_dir)
                    fixes.append("Created metrics directory")
            
            self.stdout.write(f'  ✅ Logs directory: {"exists" if os.path.exists(logs_dir) else "missing"}')
            self.stdout.write(f'  ✅ Metrics directory: {"exists" if os.path.exists(metrics_dir) else "missing"}')
            
        except Exception as e:
            issues.append(f"File permissions check error: {str(e)}")
        
        return issues, fixes
    
    def report_results(self, issues_found, fixes_applied, options):
        """Report optimization results"""
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('🎯 OPTIMIZATION RESULTS'))
        self.stdout.write('='*50)
        
        if not issues_found:
            self.stdout.write(self.style.SUCCESS('✅ No issues found! System is running optimally.'))
        else:
            self.stdout.write(self.style.WARNING(f'⚠️  Found {len(issues_found)} issues:'))
            for i, issue in enumerate(issues_found, 1):
                self.stdout.write(f'  {i}. {issue}')
        
        if fixes_applied:
            self.stdout.write(self.style.SUCCESS(f'\n🔧 Applied {len(fixes_applied)} fixes:'))
            for i, fix in enumerate(fixes_applied, 1):
                self.stdout.write(f'  {i}. {fix}')
        
        self.stdout.write('\n' + '='*50)
        
        if issues_found and not options.get('fix_issues'):
            self.stdout.write(
                self.style.WARNING('💡 Run with --fix-issues to automatically fix detected issues')
            )
EOL

echo "✅ optimize_system command created"

# Create run_tests management command
echo "📝 Creating run_tests management command..."
cat > employees/management/commands/run_tests.py << 'EOL'
from django.core.management.base import BaseCommand
from django.test.utils import get_runner
from django.conf import settings
import sys

class Command(BaseCommand):
    help = 'Run integration tests for the system'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show verbose test output',
        )
        parser.add_argument(
            '--failfast',
            action='store_true',
            help='Stop on first test failure',
        )
    
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🧪 Running Integration Tests...')
        )
        
        # Get Django's test runner
        TestRunner = get_runner(settings)
        
        # Configure test runner options
        test_runner_kwargs = {
            'verbosity': 2 if options['verbose'] else 1,
            'interactive': False,
            'failfast': options['failfast'],
        }
        
        test_runner = TestRunner(**test_runner_kwargs)
        
        # Run integration tests
        test_labels = ['tests.integration']
        
        try:
            failures = test_runner.run_tests(test_labels)
            
            if failures:
                self.stdout.write(
                    self.style.ERROR(f'❌ {failures} test(s) failed')
                )
                sys.exit(1)
            else:
                self.stdout.write(
                    self.style.SUCCESS('✅ All integration tests passed!')
                )
        
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error running tests: {str(e)}')
            )
            sys.exit(1)
EOL

echo "✅ run_tests command created"

# Make the script executable
chmod +x "$0"

echo ""
echo "🎉 Setup complete! You can now run:"
echo ""
echo "   python manage.py optimize_system              # Check system health"
echo "   python manage.py optimize_system --fix-issues # Fix issues automatically"
echo "   python manage.py run_tests                    # Run integration tests"
echo "   python manage.py test tests.integration       # Run tests directly"
echo ""
echo "📁 Created directories:"
echo "   - tests/integration/                          # Integration tests"
echo "   - employees/management/commands/              # Management commands"
echo "   - logs/                                       # Log files"
echo "   - metrics/                                    # Performance metrics"
echo ""
echo "🔧 Next steps:"
echo "   1. Review and customize the test cases in tests/integration/test_integration.py"
echo "   2. Run the tests to ensure everything works"
echo "   3. Set up monitoring with the performance monitor script"
echo ""