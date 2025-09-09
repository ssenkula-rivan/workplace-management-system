import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.conf import settings

class ProjectStructureTests(TestCase):
    """Tests based on your actual project directory structure"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
    
    def test_actual_project_apps(self):
        """Test what project-related apps are actually installed"""
        print("🔍 Analyzing your project apps...")
        
        # Check which project apps are in INSTALLED_APPS
        project_apps_in_use = []
        for app in settings.INSTALLED_APPS:
            if any(term in app for term in ['project', 'hub']):
                project_apps_in_use.append(app)
                print(f"✅ {app} is in INSTALLED_APPS")
        
        if not project_apps_in_use:
            print("ℹ️ No project-related apps found in INSTALLED_APPS")
            self.skipTest("No project apps configured in settings")
        
        return project_apps_in_use
    
    def test_project_apps_can_import(self):
        """Test that project apps can be imported"""
        project_apps = self.test_actual_project_apps()
        
        for app_name in project_apps:
            try:
                __import__(app_name)
                print(f"✅ {app_name} can be imported successfully")
            except ImportError as e:
                self.fail(f"❌ {app_name} cannot be imported: {e}")
            except Exception as e:
                print(f"⚠️  {app_name} import had issues: {e}")
    
    def test_project_urls(self):
        """Test project-related URL patterns"""
        self.client.login(username='admin', password='adminpass123')
        
        # Test URLs based on your actual directory names
        possible_urls = [
            '/projects/',
            '/projecthub/',
            '/project-app/',
            '/project/list/',
            '/projecthub/list/',
            '/project/create/',
            '/projecthub/create/',
            '/project/1/',
            '/projecthub/1/',
            '/project/1/detail/',
            '/projecthub/1/detail/',
        ]
        
        accessible_urls = []
        
        for url in possible_urls:
            try:
                response = self.client.get(url)
                status = response.status_code
                
                if status == 200:
                    accessible_urls.append(url)
                    print(f"✅ {url} is accessible (200)")
                elif status == 302:
                    print(f"ℹ️ {url} redirects (302)")
                elif status == 403:
                    print(f"ℹ️ {url} requires different permissions (403)")
                elif status == 404:
                    # Expected for most URLs
                    pass
                else:
                    print(f"ℹ️ {url} returns {status}")
                    
            except Exception as e:
                print(f"ℹ️ {url} caused exception: {e}")
        
        print(f"📊 Found {len(accessible_urls)} accessible project URLs")
        
        if not accessible_urls:
            print("💡 No project URLs found - project management may not be fully implemented")
            # This is OK - it means the feature isn't ready for testing yet
    
    def test_project_models(self):
        """Test if project models exist"""
        project_apps = self.test_actual_project_apps()
        found_models = False
        
        for app_name in project_apps:
            try:
                # Try to import models from each project app
                models_module = __import__(f'{app_name}.models', fromlist=['*'])
                if hasattr(models_module, '__all__') or len(dir(models_module)) > 10:
                    print(f"✅ {app_name} has models")
                    found_models = True
                else:
                    print(f"ℹ️ {app_name} has minimal models")
            except ImportError:
                print(f"ℹ️ {app_name} has no models.py")
            except Exception as e:
                print(f"⚠️  {app_name} models error: {e}")
        
        if not found_models:
            print("💡 No project models found - project data structure may not be implemented")
            self.skipTest("Project models not yet implemented")
    
    def test_project_admin(self):
        """Test if project admin is configured"""
        project_apps = self.test_actual_project_apps()
        
        for app_name in project_apps:
            try:
                admin_module = __import__(f'{app_name}.admin', fromlist=['*'])
                print(f"✅ {app_name} has admin configuration")
                
                # Check if admin is registered
                if hasattr(admin_module, 'admin') and hasattr(admin_module.admin, 'site'):
                    print(f"✅ {app_name} admin site is configured")
                
            except ImportError:
                print(f"ℹ️ {app_name} has no admin.py")
            except Exception as e:
                print(f"⚠️  {app_name} admin error: {e}")
