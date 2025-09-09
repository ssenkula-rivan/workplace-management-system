from django.http import JsonResponse, HttpResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.db import connections
from django.core.cache import cache
from django.conf import settings
import json
import time
from datetime import datetime, timedelta

@never_cache
@csrf_exempt
def health_check(request):
    """Basic health check endpoint"""
    return HttpResponse("healthy", content_type="text/plain")

@never_cache 
@csrf_exempt
def detailed_health_check(request):
    """Detailed health check with system status"""
    health_data = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "checks": {}
    }
    
    # Database check
    try:
        db_conn = connections['default']
        db_conn.cursor()
        health_data["checks"]["database"] = {
            "status": "healthy",
            "response_time": 0
        }
    except Exception as e:
        health_data["checks"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_data["status"] = "unhealthy"
    
    # Cache check
    try:
        start_time = time.time()
        cache.set('health_check', 'test', 60)
        cache.get('health_check')
        response_time = time.time() - start_time
        
        health_data["checks"]["cache"] = {
            "status": "healthy",
            "response_time": response_time
        }
    except Exception as e:
        health_data["checks"]["cache"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # Disk space check
    try:
        import shutil
        disk_usage = shutil.disk_usage('/')
        free_space_gb = disk_usage.free / (1024**3)
        
        health_data["checks"]["disk_space"] = {
            "status": "healthy" if free_space_gb > 1 else "warning",
            "free_space_gb": round(free_space_gb, 2)
        }
    except Exception as e:
        health_data["checks"]["disk_space"] = {
            "status": "error",
            "error": str(e)
        }
    
    # Memory check
    try:
        import psutil
        memory = psutil.virtual_memory()
        
        health_data["checks"]["memory"] = {
            "status": "healthy" if memory.percent < 80 else "warning",
            "usage_percent": memory.percent,
            "available_gb": round(memory.available / (1024**3), 2)
        }
    except ImportError:
        health_data["checks"]["memory"] = {
            "status": "unavailable",
            "message": "psutil not installed"
        }
    except Exception as e:
        health_data["checks"]["memory"] = {
            "status": "error",
            "error": str(e)
        }
    
    status_code = 200 if health_data["status"] == "healthy" else 503
    return JsonResponse(health_data, status=status_code)

@never_cache
@csrf_exempt
def system_metrics(request):
    """System performance metrics endpoint"""
    try:
        from employees.models import Employee, Department, LeaveRequest
        
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "database_metrics": {
                "total_employees": Employee.objects.count(),
                "active_employees": Employee.objects.filter(employment_status='active').count(),
                "total_departments": Department.objects.count(),
                "pending_leaves": LeaveRequest.objects.filter(status='pending').count(),
            },
            "performance_metrics": {}
        }
        
        # Add performance metrics if available
        try:
            import psutil
            metrics["performance_metrics"] = {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_usage_percent": psutil.disk_usage('/').percent
            }
        except ImportError:
            metrics["performance_metrics"]["note"] = "psutil not available"
        
        return JsonResponse(metrics)
        
    except Exception as e:
        return JsonResponse({
            "error": "Failed to collect metrics",
            "details": str(e)
        }, status=500)

def readiness_check(request):
    """Readiness probe for Kubernetes/orchestration"""
    try:
        # Check database connectivity
        from django.db import connection
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        
        # Check if migrations are up to date
        from django.db.migrations.executor import MigrationExecutor
        executor = MigrationExecutor(connection)
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        
        if plan:
            return JsonResponse({
                "status": "not_ready",
                "reason": "pending_migrations"
            }, status=503)
        
        return JsonResponse({"status": "ready"})
        
    except Exception as e:
        return JsonResponse({
            "status": "not_ready",
            "error": str(e)
        }, status=503)

def liveness_check(request):
    """Liveness probe for Kubernetes/orchestration"""
    # Simple check that the application is running
    return JsonResponse({"status": "alive"})

# Monitoring utilities
class PerformanceMonitor:
    """Monitor application performance"""
    
    @staticmethod
    def log_slow_queries():
        """Log slow database queries"""
        from django.db import connection
        
        slow_queries = []
        for query in connection.queries:
            if float(query['time']) > 1.0:  # Queries slower than 1 second
                slow_queries.append({
                    'sql': query['sql'][:200],
                    'time': query['time']
                })
        
        if slow_queries:
            import logging
            logger = logging.getLogger('performance')
            logger.warning(f"Slow queries detected: {len(slow_queries)}")
            for query in slow_queries:
                logger.warning(f"Slow query ({query['time']}s): {query['sql']}")
    
    @staticmethod
    def check_memory_usage():
        """Check memory usage and log warnings"""
        try:
            import psutil
            memory = psutil.virtual_memory()
            
            if memory.percent > 85:
                import logging
                logger = logging.getLogger('performance')
                logger.warning(f"High memory usage: {memory.percent}%")
                
                # Get top memory consuming processes
                processes = []
                for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
                    try:
                        processes.append(proc.info)
                    except psutil.NoSuchProcess:
                        pass
                
                processes.sort(key=lambda x: x['memory_percent'], reverse=True)
                logger.info(f"Top memory consumers: {processes[:5]}")
                
        except ImportError:
            pass
    
    @staticmethod
    def generate_performance_report():
        """Generate daily performance report"""
        report = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "database_stats": {},
            "system_stats": {},
            "recommendations": []
        }
        
        try:
            # Database statistics
            from employees.models import Employee, LeaveRequest
            from django.db import connection
            
            report["database_stats"] = {
                "total_queries": len(connection.queries),
                "total_employees": Employee.objects.count(),
                "active_employees": Employee.objects.filter(employment_status='active').count(),
                "pending_leaves": LeaveRequest.objects.filter(status='pending').count()
            }
            
            # System statistics
            import psutil
            report["system_stats"] = {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage('/').percent
            }
            
            # Generate recommendations
            if report["system_stats"]["memory_percent"] > 80:
                report["recommendations"].append("Consider increasing memory allocation")
            
            if report["system_stats"]["disk_percent"] > 85:
                report["recommendations"].append("Disk space is running low")
                
            if report["database_stats"]["pending_leaves"] > 10:
                report["recommendations"].append("Many leave requests pending approval")
                
        except Exception as e:
            report["error"] = str(e)
        
        return report