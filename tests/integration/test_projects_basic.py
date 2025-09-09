import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User

class ProjectsBasicTests(TestCase):
    """Basic tests for projects app"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
    
    def test_projects_app_installed(self):
        """Test that projects app is in installed apps"""
        from django.conf import settings
        self.assertIn('projects', settings.INSTALLED_APPS)
        print("✅ Projects app is installed")
    
    def test_projects_urls_accessible(self):
        """Test basic projects URLs"""
        self.client.login(username='admin', password='adminpass123')
        
        # Test common project URLs
        test_urls = [
            '/projects/',
            '/projects/create/',
            '/projects/list/',
            '/projects/1/',  # detail view
            '/projects/1/edit/',
        ]
        
        accessible_urls = []
        
        for url in test_urls:
            try:
                response = self.client.get(url)
                if response.status_code == 200:
                    accessible_urls.append(url)
                    print(f"✅ Projects URL {url} is accessible")
                elif response.status_code == 302:
                    print(f"ℹ️ Projects URL {url} redirects")
                else:
                    print(f"ℹ️ Projects URL {url} returns {response.status_code}")
            except Exception as e:
                print(f"ℹ️ Projects URL {url} not configured: {e}")
        
        self.assertGreater(len(accessible_urls), 0, "At least some project URLs should be accessible")
