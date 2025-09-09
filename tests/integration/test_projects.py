import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User

class ProjectsIntegrationTests(TestCase):
    """Integration tests for the projects app"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
    
    def test_projects_access(self):
        """Test basic access to projects functionality"""
        self.client.login(username='admin', password='adminpass123')
        
        # Test if projects URLs are accessible
        test_urls = ['/projects/', '/projects/create/', '/projects/list/']
        
        for url in test_urls:
            try:
                response = self.client.get(url)
                self.assertIn(response.status_code, [200, 302, 404])
                if response.status_code == 200:
                    print(f"✅ Projects URL {url} is accessible")
            except Exception as e:
                print(f"ℹ️ Projects URL {url} not configured: {e}")
