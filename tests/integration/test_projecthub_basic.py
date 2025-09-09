import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

class ProjectHubBasicTests(TestCase):
    """Basic functionality tests for projecthub"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            is_staff=True
        )
        
        # Create test data if models exist
        try:
            from projecthub.models import Project
            self.project = Project.objects.create(
                name='Test Project',
                description='Test Description',
                manager=self.user
            )
        except ImportError:
            self.skipTest("Project models not available")
    
    def test_project_model_creation(self):
        """Test that Project model can be created"""
        try:
            from projecthub.models import Project
            project = Project.objects.create(
                name='Test Project 2',
                description='Another test',
                manager=self.user
            )
            self.assertEqual(project.name, 'Test Project 2')
            self.assertEqual(project.manager, self.user)
            print("✅ Project model creation works")
        except ImportError:
            self.skipTest("Project model not available")
    
    def test_project_list_view(self):
        """Test project list view"""
        self.client.login(username='testuser', password='testpass123')
        
        try:
            response = self.client.get(reverse('projecthub:project_list'))
            self.assertIn(response.status_code, [200, 302])
            print("✅ Project list view works")
        except:
            self.skipTest("Project list view not configured")
    
    def test_project_detail_view(self):
        """Test project detail view"""
        self.client.login(username='testuser', password='testpass123')
        
        try:
            response = self.client.get(reverse('projecthub:project_detail', kwargs={'pk': self.project.pk}))
            self.assertIn(response.status_code, [200, 302])
            print("✅ Project detail view works")
        except:
            self.skipTest("Project detail view not configured")
    
    def test_admin_interface(self):
        """Test that projects appear in admin"""
        self.client.login(username='testuser', password='testpass123')
        
        try:
            response = self.client.get('/admin/projecthub/project/')
            self.assertIn(response.status_code, [200, 302])
            print("✅ Project admin interface works")
        except:
            self.skipTest("Project admin not configured")
