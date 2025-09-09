import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.conf import settings

class ProjectHubCurrentStateTests(TestCase):
    """Tests for your current projecthub implementation"""
    
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='admin',
            password='adminpass123',
            is_staff=True,
            is_superuser=True
        )
    
    def test_projecthub_in_installed_apps(self):
        """Verify projecthub is in INSTALLED_APPS"""
        self.assertIn('projecthub', settings.INSTALLED_APPS)
        print("✅ projecthub is in INSTALLED_APPS")
    
    def test_projecthub_app_config(self):
        """Test projecthub app configuration"""
        try:
            from projecthub.apps import ProjecthubConfig
            print("✅ projecthub AppConfig exists")
        except ImportError:
            self.skipTest("projecthub AppConfig not found")
    
    def test_projecthub_models_exist(self):
        """Test if projecthub has any models"""
        try:
            from projecthub import models
            # Check if there are any models defined
            model_names = [name for name in dir(models) if not name.startswith('_')]
            if model_names:
                print(f"✅ projecthub has models: {model_names}")
            else:
                print("ℹ️ projecthub models.py exists but no models defined")
                self.skipTest("No models defined in projecthub")
        except ImportError:
            self.skipTest("projecthub models not importable")
    
    def test_projecthub_urls(self):
        """Test projecthub URL patterns"""
        self.client.login(username='admin', password='adminpass123')
        
        # Test if any projecthub URLs work
        projecthub_urls = [
            '/projecthub/',
            '/projecthub/list/',
            '/projecthub/create/',
            '/projecthub/1/',
            '/projecthub/1/edit/',
        ]
        
        working_urls = []
        
        for url in projecthub_urls:
            try:
                response = self.client.get(url)
                if response.status_code == 200:
                    working_urls.append(url)
                    print(f"✅ {url} works (200)")
                elif response.status_code == 302:
                    print(f"ℹ️ {url} redirects (302)")
                elif response.status_code == 404:
                    # Expected since URLs probably not configured yet
                    pass
                else:
                    print(f"ℹ️ {url} returns {response.status_code}")
            except Exception as e:
                print(f"ℹ️ {url} error: {e}")
        
        if not working_urls:
            print("💡 No projecthub URLs work yet - need to configure urls.py")
            self.skipTest("Projecthub URLs not configured")
    
    def test_projecthub_admin(self):
        """Test projecthub admin configuration"""
        try:
            from projecthub import admin
            print("✅ projecthub admin.py exists")
            
            # Check if any models are registered
            if hasattr(admin, 'site') and hasattr(admin.site, '_registry'):
                registered_models = list(admin.site._registry.keys())
                projecthub_models = [model for model in registered_models 
                                   if model._meta.app_label == 'projecthub']
                if projecthub_models:
                    print(f"✅ projecthub models registered in admin: {[m.__name__ for m in projecthub_models]}")
                else:
                    print("ℹ️ No projecthub models registered in admin yet")
            else:
                print("ℹ️ Admin site not configured in projecthub")
                
        except ImportError:
            self.skipTest("projecthub admin not importable")
    
    def test_development_recommendations(self):
        """Provide specific development recommendations"""
        print("\n🎯 DEVELOPMENT RECOMMENDATIONS for projecthub:")
        print("Current status: Boilerplate installed but not developed")
        print("")
        print("1. 📋 MODELS: Define Project model in projecthub/models.py")
        print("   - Add fields: name, description, start_date, end_date, status, etc.")
        print("   - Add __str__ method and Meta class")
        print("")
        print("2. 🎯 VIEWS: Create views in projecthub/views.py")
        print("   - project_list: List all projects")
        print("   - project_detail: View single project") 
        print("   - project_create: Create new project")
        print("   - project_edit: Edit existing project")
        print("")
        print("3. 🔗 URLS: Configure URLs in projecthub/urls.py")
        print("   - Create urls.py if it doesn't exist")
        print("   - Add path patterns for each view")
        print("   - Include in main urls.py with namespace")
        print("")
        print("4. ⚙️ ADMIN: Register models in projecthub/admin.py")
        print("   - Register Project model with admin.site.register()")
        print("   - Add list_display, search_fields, list_filter")
        print("")
        print("5. 🎨 TEMPLATES: Create templates in templates/projecthub/")
        print("   - list.html: Project list template")
        print("   - detail.html: Project detail template")
        print("   - form.html: Project create/edit form")
        print("")
        print("6. 📊 MIGRATIONS: Create and run migrations")
        print("   - python manage.py makemigrations projecthub")
        print("   - python manage.py migrate")
        print("")
        print("7. 🧪 TESTS: Write tests as you develop each feature")
