import os
import sys
import django
from django.test import TestCase
from django.conf import settings

class ProjectDevelopmentTests(TestCase):
    """Tests to guide project functionality development"""
    
    def test_project_app_setup(self):
        """Test basic project app setup"""
        # Check if any project app is installed
        project_apps = [app for app in settings.INSTALLED_APPS 
                       if any(term in app for term in ['project', 'hub'])]
        
        if not project_apps:
            self.skipTest("No project app in INSTALLED_APPS - add 'projects' to settings")
            return
        
        app_name = project_apps[0]
        print(f"🧪 Testing project app: {app_name}")
        
        # Test basic import
        try:
            app_module = __import__(app_name)
            print(f"✅ {app_name} can be imported")
        except ImportError as e:
            self.fail(f"❌ {app_name} cannot be imported: {e}")
    
    def test_project_model_development(self):
        """Guide model development"""
        print("\n📋 Project Model Development Guide:")
        print("💡 Create models in projects/models.py like:")
        print('''
from django.db import models
from django.contrib.auth.models import User

class Project(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    manager = models.ForeignKey(User, on_delete=models.CASCADE, related_name='managed_projects')
    team_members = models.ManyToManyField(User, related_name='projects')
    status = models.CharField(max_length=20, choices=[
        ('planned', 'Planned'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled')
    ], default='planned')
    budget = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        ordering = ['-start_date']
''')
    
    def test_project_view_development(self):
        """Guide view development"""
        print("\n📋 Project View Development Guide:")
        print("💡 Create views in projects/views.py like:")
        print('''
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Project
from .forms import ProjectForm

@login_required
def project_list(request):
    projects = Project.objects.all()
    return render(request, 'projects/list.html', {'projects': projects})

@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    return render(request, 'projects/detail.html', {'project': project})

@login_required
def project_create(request):
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.manager = request.user
            project.save()
            messages.success(request, 'Project created successfully!')
            return redirect('projects:detail', pk=project.pk)
    else:
        form = ProjectForm()
    return render(request, 'projects/form.html', {'form': form})
''')
    
    def test_next_steps(self):
        """Provide clear next steps"""
        print("\n🎯 NEXT STEPS FOR PROJECT DEVELOPMENT:")
        print("1. Choose ONE project app (recommend 'projects')")
        print("2. Add it to INSTALLED_APPS in settings.py")
        print("3. Develop models in projects/models.py")
        print("4. Create views in projects/views.py")
        print("5. Add URL patterns in projects/urls.py")
        print("6. Create templates in templates/projects/")
        print("7. Run makemigrations and migrate")
        print("8. Write tests as you develop!")
        
        # Check current status
        project_apps = [app for app in settings.INSTALLED_APPS 
                       if any(term in app for term in ['project', 'hub'])]
        
        if project_apps:
            print(f"\n✅ You're using: {project_apps[0]}")
            print("   Start developing models and views!")
        else:
            print(f"\n❌ No project app in INSTALLED_APPS")
            print("   Add 'projects' to INSTALLED_APPS in workplace_system/settings.py")
