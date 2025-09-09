import os
import sys
import django
from django.test import TestCase
from django.contrib.auth.models import User

class SimpleIntegrationTest(TestCase):
    """Simple test to verify integration test setup"""
    
    def test_django_setup(self):
        """Test that Django is properly set up"""
        self.assertTrue(True)  # Basic test passes
    
    def test_user_creation(self):
        """Test basic User model functionality"""
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.assertEqual(user.username, 'testuser')
        self.assertTrue(user.check_password('testpass123'))
    
    def test_admin_login(self):
        """Test admin login functionality"""
        User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass123'
        )
        login_success = self.client.login(username='admin', password='adminpass123')
        self.assertTrue(login_success)
