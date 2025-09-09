import os
import sys
import django
from django.test import TestCase
from django.conf import settings

class ProjectAnalysisTests(TestCase):
    """Tests to analyze and guide your project app development"""
    
    def test_project_apps_status(self):
        """Analyze the status of your project apps"""
        print("🔍 Project Apps Status Analysis:")
        
        # Check which project apps are in INSTALLED_APPS
        installed_project_apps = []
        for app in settings.INSTALLED_APPS:
            if any(term in app for term in ['project', 'hub']):
                installed_project_apps.append(app)
        
        if not installed_project_apps:
            print("❌ No project apps in INSTALLED_APPS")
            print("💡 You need to add one of these to workplace_system/settings.py:")
            print("   - 'projects'")
            print("   - 'projecthub'") 
            print("   - 'project_app'")
            self.skipTest("No project apps configured")
            return
        
        print(f"✅ Project apps in INSTALLED_APPS: {installed_project_apps}")
        
        # Analyze each installed project app
        for app_name in installed_project_apps:
            print(f"\n📊 Analyzing {app_name}:")
            
            try:
                app_module = __import__(app_name)
                
                # Check key components
                components = ['models', 'views', 'admin', 'urls']
                for component in components:
                    try:
                        comp_module = __import__(f'{app_name}.{component}', fromlist=['*'])
                        print(f"   ✅ {component}.py: exists")
                        
                        # Check if it has meaningful content
                        if hasattr(comp_module, '__file__'):
                            with open(comp_module.__file__, 'r') as f:
                                lines = [line for line in f if line.strip() and not line.strip().startswith('#')]
                                if len(lines) > 3:  # More than just imports/boilerplate
                                    print(f"   ✅ {component}.py: has meaningful content ({len(lines)} lines)")
                                else:
                                    print(f"   ⚠️  {component}.py: minimal content ({len(lines)} lines)")
                        
                    except ImportError:
                        print(f"   ❌ {component}.py: missing or cannot import")
                    except Exception as e:
                        print(f"   ⚠️  {component}.py: error - {e}")
                        
            except ImportError as e:
                print(f"   ❌ Cannot import {app_name}: {e}")
            except Exception as e:
                print(f"   ⚠️  Error analyzing {app_name}: {e}")
    
    def test_recommendations(self):
        """Provide recommendations based on current state"""
        print("\n🎯 RECOMMENDATIONS:")
        
        # Check current state
        installed_project_apps = [app for app in settings.INSTALLED_APPS 
                                if any(term in app for term in ['project', 'hub'])]
        
        if len(installed_project_apps) > 1:
            print("❌ You have multiple project apps installed:")
            for app in installed_project_apps:
                print(f"   - {app}")
            print("💡 Choose ONE project app and remove the others from INSTALLED_APPS")
        
        elif not installed_project_apps:
            print("💡 Add ONE project app to INSTALLED_APPS in settings.py")
            print("   Suggested: 'projects' (most conventional)")
        
        else:
            app_name = installed_project_apps[0]
            print(f"✅ Using {app_name} as project app")
            print("💡 Next steps:")
            print("   1. Develop models in projects/models.py")
            print("   2. Create views in projects/views.py") 
            print("   3. Configure URLs in projects/urls.py")
            print("   4. Set up admin in projects/admin.py")
    
    def test_project_app_consolidation(self):
        """Help decide which project app to use"""
        print("\n🤔 Project App Consolidation Advice:")
        
        app_options = ['projects', 'projecthub', 'project_app']
        recommended = 'projects'  # Most conventional
        
        print(f"💡 Recommended: '{recommended}' (most conventional Django naming)")
        print("   Reasons:")
        print("   - Follows Django naming conventions")
        print("   - Most intuitive for other developers")
        print("   - Clear and descriptive")
        
        # Check if recommended app exists
        try:
            __import__(recommended)
            print(f"   ✅ '{recommended}' app exists and can be imported")
        except ImportError:
            print(f"   ❌ '{recommended}' app doesn't exist properly")
        
        print("\n🔄 To consolidate:")
        print("   1. Remove other project apps from INSTALLED_APPS")
        print("   2. Develop only in 'projects' app")
        print("   3. Delete or ignore the other project directories")
