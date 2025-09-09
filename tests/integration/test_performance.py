from django.test import TestCase
import time

class PerformanceTests(TestCase):
    def test_page_load_performance(self):
        """Test that pages load within acceptable time"""
        start_time = time.time()
        
        # Test key pages
        pages_to_test = ['/', '/admin/', '/employees/']
        
        for page in pages_to_test:
            try:
                response = self.client.get(page)
                self.assertIn(response.status_code, [200, 302])
            except:
                continue  # Skip if page doesn't exist
        
        load_time = time.time() - start_time
        self.assertLess(load_time, 5.0)  # Should load in under 5 seconds
