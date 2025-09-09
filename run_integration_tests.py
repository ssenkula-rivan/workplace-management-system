#!/usr/bin/env python3
"""
Simple test runner for integration tests
"""
import os
import sys
import django

# Setup Django environment - use the correct settings path
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workplace_system.settings')
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def run_tests():
    """Run the integration tests"""
    try:
        django.setup()
        
        from django.test.utils import get_runner
        from django.conf import settings
        
        TestRunner = get_runner(settings)
        test_runner = TestRunner(verbosity=2, interactive=True)
        
        # Run integration tests
        failures = test_runner.run_tests(['tests.integration'])
        
        sys.exit(bool(failures))
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    run_tests()
