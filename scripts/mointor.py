#!/usr/bin/env python3
"""
Complete Performance Monitoring System for Workplace Management System
"""

import os
import sys
import time
import json
import requests
import logging
import psutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

# Setup logging
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class SystemMetrics:
    """System metrics data structure"""
    timestamp: str
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_io: Dict[str, int]
    disk_io: Dict[str, int]
    process_count: int
    load_average: List[float]

@dataclass
class ApplicationMetrics:
    """Application-specific metrics"""
    timestamp: str
    response_time: float
    active_users: int
    database_connections: int
    cache_hit_ratio: float
    error_rate: float
    request_rate: float

@dataclass
class ContainerMetrics:
    """Docker container metrics"""
    container_name: str
    status: str
    cpu_percent: float
    memory_usage: int
    memory_limit: int
    network_io: Dict[str, int]

class PerformanceMonitor:
    """Comprehensive performance monitoring system"""
    
    def __init__(self, config_file: str = 'monitor_config.json'):
        self.config = self.load_config(config_file)
        self.metrics_dir = Path('metrics')
        self.metrics_dir.mkdir(exist_ok=True)
        
        # Initialize Docker client if available
        self.docker_client = None
        try:
            import docker
            self.docker_client = docker.from_env()
        except Exception as e:
            logger.warning(f"Docker client initialization failed: {e}")
        
        # Metrics storage
        self.metrics_history = []
        self.alerts_sent = []
    
    def load_config(self, config_file: str) -> Dict:
        """Load monitoring configuration"""
        default_config = {
            "monitoring": {
                "interval_seconds": 60,
                "history_retention_hours": 24,
                "enable_system_metrics": True,
                "enable_application_metrics": True,
                "enable_container_metrics": True
            },
            "thresholds": {
                "cpu_warning": 70.0,
                "cpu_critical": 85.0,
                "memory_warning": 75.0,
                "memory_critical": 90.0,
                "disk_warning": 80.0,
                "disk_critical": 95.0,
                "response_time_warning": 2.0,
                "response_time_critical": 5.0,
                "error_rate_warning": 5.0,
                "error_rate_critical": 10.0
            },
            "application": {
                "base_url": "http://localhost:8000",
                "health_endpoint": "/health/detailed/",
                "metrics_endpoint": "/metrics/",
                "timeout": 30
            },
            "containers": [
                "workplace-management-system-web-1",
                "workplace-management-system-db-1",
                "workplace-management-system-redis-1"
            ],
            "alerts": {
                "email_enabled": False,
                "webhook_enabled": False,
                "webhook_url": "",
                "alert_cooldown_minutes": 30
            }
        }
        
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    user_config = json.load(f)
                    # Merge configs
                    for key, value in user_config.items():
                        if key in default_config and isinstance(default_config[key], dict):
                            default_config[key].update(value)
                        else:
                            default_config[key] = value
            else:
                # Create default config
                with open(config_file, 'w') as f:
                    json.dump(default_config, f, indent=2)
                logger.info(f"Created default config: {config_file}")
        except Exception as e:
            logger.error(f"Config loading error: {e}")
        
        return default_config
    
    def collect_system_metrics(self) -> SystemMetrics:
        """Collect system-level metrics"""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory metrics
            memory = psutil.virtual_memory()
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            
            # Network metrics
            network = psutil.net_io_counters()
            network_io = {
                'bytes_sent': network.bytes_sent,
                'bytes_recv': network.bytes_recv,
                'packets_sent': network.packets_sent,
                'packets_recv': network.packets_recv
            }
            
            # Disk I/O metrics
            disk_io_counters = psutil.disk_io_counters()
            disk_io = {
                'read_bytes': disk_io_counters.read_bytes if disk_io_counters else 0,
                'write_bytes': disk_io_counters.write_bytes if disk_io_counters else 0,
                'read_count': disk_io_counters.read_count if disk_io_counters else 0,
                'write_count': disk_io_counters.write_count if disk_io_counters else 0
            }
            
            # Process count
            process_count = len(psutil.pids())
            
            # Load average (Unix/Linux only)
            try:
                load_average = list(os.getloadavg())
            except (OSError, AttributeError):
                load_average = [0.0, 0.0, 0.0]
            
            return SystemMetrics(
                timestamp=datetime.now().isoformat(),
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                disk_percent=(disk.used / disk.total) * 100,
                network_io=network_io,
                disk_io=disk_io,
                process_count=process_count,
                load_average=load_average
            )
            
        except Exception as e:
            logger.error(f"System metrics collection error: {e}")
            return None
    
    def collect_application_metrics(self) -> ApplicationMetrics:
        """Collect application-specific metrics"""
        try:
            base_url = self.config['application']['base_url']
            timeout = self.config['application']['timeout']
            
            # Simple health check with response time
            start_time = time.time()
            try:
                health_response = requests.get(f"{base_url}/", timeout=timeout)
                response_time = time.time() - start_time
                
                # Try to get more specific metrics if endpoints exist
                try:
                    metrics_response = requests.get(f"{base_url}/admin/", timeout=timeout)
                    if metrics_response.status_code == 200:
                        # Application is responding
                        active_users = 1  # Placeholder
                    else:
                        active_users = 0
                except:
                    active_users = 0
                
            except requests.RequestException:
                response_time = timeout
                active_users = 0
            
            return ApplicationMetrics(
                timestamp=datetime.now().isoformat(),
                response_time=response_time,
                active_users=active_users,
                database_connections=0,  # Would need Django integration
                cache_hit_ratio=0.0,     # Would need cache metrics
                error_rate=0.0,          # Would need error tracking
                request_rate=0.0         # Would need request tracking
            )
            
        except Exception as e:
            logger.error(f"Application metrics collection error: {e}")
            return None
    
    def collect_container_metrics(self) -> List[ContainerMetrics]:
        """Collect Docker container metrics"""
        if not self.docker_client:
            return []
        
        container_metrics = []
        
        for container_name in self.config['containers']:
            try:
                container = self.docker_client.containers.get(container_name)
                stats = container.stats(stream=False)
                
                # Calculate CPU percentage
                cpu_stats = stats.get('cpu_stats', {})
                precpu_stats = stats.get('precpu_stats', {})
                
                cpu_percent = 0.0
                if cpu_stats and precpu_stats:
                    cpu_usage = cpu_stats.get('cpu_usage', {})
                    precpu_usage = precpu_stats.get('cpu_usage', {})
                    
                    if cpu_usage and precpu_usage:
                        cpu_delta = cpu_usage.get('total_usage', 0) - precpu_usage.get('total_usage', 0)
                        system_delta = cpu_stats.get('system_cpu_usage', 0) - precpu_stats.get('system_cpu_usage', 0)
                        
                        if system_delta > 0 and cpu_delta > 0:
                            percpu_usage = cpu_usage.get('percpu_usage', [])
                            cpu_percent = (cpu_delta / system_delta) * len(percpu_usage) * 100.0
                
                # Memory metrics
                memory_stats = stats.get('memory_stats', {})
                memory_usage = memory_stats.get('usage', 0)
                memory_limit = memory_stats.get('limit', 0)
                
                # Network metrics
                networks = stats.get('networks', {})
                total_rx = sum(net.get('rx_bytes', 0) for net in networks.values())
                total_tx = sum(net.get('tx_bytes', 0) for net in networks.values())
                
                container_metrics.append(ContainerMetrics(
                    container_name=container_name,
                    status=container.status,
                    cpu_percent=cpu_percent,
                    memory_usage=memory_usage,
                    memory_limit=memory_limit,
                    network_io={'rx_bytes': total_rx, 'tx_bytes': total_tx}
                ))
                
            except Exception as e:
                logger.error(f"Container metrics error for {container_name}: {e}")
                continue
        
        return container_metrics
    
    def check_thresholds(self, system_metrics: SystemMetrics, 
                        app_metrics: ApplicationMetrics) -> List[Dict]:
        """Check metrics against thresholds and generate alerts"""
        alerts = []
        thresholds = self.config['thresholds']
        
        if system_metrics:
            # CPU alerts
            if system_metrics.cpu_percent >= thresholds['cpu_critical']:
                alerts.append({
                    'type': 'critical',
                    'metric': 'cpu',
                    'value': system_metrics.cpu_percent,
                    'threshold': thresholds['cpu_critical'],
                    'message': f"Critical CPU usage: {system_metrics.cpu_percent:.1f}%"
                })
            elif system_metrics.cpu_percent >= thresholds['cpu_warning']:
                alerts.append({
                    'type': 'warning',
                    'metric': 'cpu',
                    'value': system_metrics.cpu_percent,
                    'threshold': thresholds['cpu_warning'],
                    'message': f"High CPU usage: {system_metrics.cpu_percent:.1f}%"
                })
            
            # Memory alerts
            if system_metrics.memory_percent >= thresholds['memory_critical']:
                alerts.append({
                    'type': 'critical',
                    'metric': 'memory',
                    'value': system_metrics.memory_percent,
                    'threshold': thresholds['memory_critical'],
                    'message': f"Critical memory usage: {system_metrics.memory_percent:.1f}%"
                })
            elif system_metrics.memory_percent >= thresholds['memory_warning']:
                alerts.append({
                    'type': 'warning',
                    'metric': 'memory',
                    'value': system_metrics.memory_percent,
                    'threshold': thresholds['memory_warning'],
                    'message': f"High memory usage: {system_metrics.memory_percent:.1f}%"
                })
            
            # Disk alerts
            if system_metrics.disk_percent >= thresholds['disk_critical']:
                alerts.append({
                    'type': 'critical',
                    'metric': 'disk',
                    'value': system_metrics.disk_percent,
                    'threshold': thresholds['disk_critical'],
                    'message': f"Critical disk usage: {system_metrics.disk_percent:.1f}%"
                })
            elif system_metrics.disk_percent >= thresholds['disk_warning']:
                alerts.append({
                    'type': 'warning',
                    'metric': 'disk',
                    'value': system_metrics.disk_percent,
                    'threshold': thresholds['disk_warning'],
                    'message': f"High disk usage: {system_metrics.disk_percent:.1f}%"
                })
        
        if app_metrics:
            # Response time alerts
            if app_metrics.response_time >= thresholds['response_time_critical']:
                alerts.append({
                    'type': 'critical',
                    'metric': 'response_time',
                    'value': app_metrics.response_time,
                    'threshold': thresholds['response_time_critical'],
                    'message': f"Critical response time: {app_metrics.response_time:.2f}s"
                })
            elif app_metrics.response_time >= thresholds['response_time_warning']:
                alerts.append({
                    'type': 'warning',
                    'metric': 'response_time',
                    'value': app_metrics.response_time,
                    'threshold': thresholds['response_time_warning'],
                    'message': f"Slow response time: {app_metrics.response_time:.2f}s"
                })
        
        return alerts
    
    def send_alert(self, alert: Dict):
        """Send alert notification"""
        alert_key = f"{alert['metric']}_{alert['type']}"
        cooldown_minutes = self.config['alerts']['alert_cooldown_minutes']
        
        # Check if alert was recently sent (cooldown)
        now = datetime.now()
        recent_alerts = [a for a in self.alerts_sent 
                        if a['key'] == alert_key and 
                        now - datetime.fromisoformat(a['timestamp']) < timedelta(minutes=cooldown_minutes)]
        
        if recent_alerts:
            return  # Skip sending alert due to cooldown
        
        try:
            # Send webhook alert
            if self.config['alerts']['webhook_enabled']:
                webhook_url = self.config['alerts']['webhook_url']
                if webhook_url:
                    payload = {
                        'alert': alert,
                        'timestamp': now.isoformat(),
                        'system': 'workplace-management-system'
                    }
                    response = requests.post(webhook_url, json=payload, timeout=10)
                    response.raise_for_status()
            
            # Record alert as sent
            self.alerts_sent.append({
                'key': alert_key,
                'timestamp': now.isoformat(),
                'alert': alert
            })
            
            logger.info(f"Alert sent: {alert['message']}")
            
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
    
    def save_metrics(self, system_metrics: SystemMetrics, 
                    app_metrics: ApplicationMetrics,
                    container_metrics: List[ContainerMetrics]):
        """Save metrics to file"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        metrics_data = {
            'timestamp': timestamp,
            'system': asdict(system_metrics) if system_metrics else None,
            'application': asdict(app_metrics) if app_metrics else None,
            'containers': [asdict(cm) for cm in container_metrics]
        }
        
        # Save to JSON file
        metrics_file = self.metrics_dir / f"metrics_{timestamp}.json"
        with open(metrics_file, 'w') as f:
            json.dump(metrics_data, f, indent=2)
        
        # Also append to daily log
        daily_log = self.metrics_dir / f"daily_{datetime.now().strftime('%Y%m%d')}.jsonl"
        with open(daily_log, 'a') as f:
            f.write(json.dumps(metrics_data) + '\n')
    
    def cleanup_old_metrics(self):
        """Remove old metrics files"""
        retention_hours = self.config['monitoring']['history_retention_hours']
        cutoff_time = datetime.now() - timedelta(hours=retention_hours)
        
        deleted_count = 0
        for metrics_file in self.metrics_dir.glob("metrics_*.json"):
            try:
                file_time = datetime.fromtimestamp(metrics_file.stat().st_mtime)
                if file_time < cutoff_time:
                    metrics_file.unlink()
                    deleted_count += 1
            except Exception as e:
                logger.error(f"Error cleaning up {metrics_file}: {e}")
        
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old metrics files")
    
    def generate_summary_report(self) -> Dict:
        """Generate summary performance report"""
        try:
            # Read recent metrics
            recent_files = sorted(self.metrics_dir.glob("metrics_*.json"))[-10:]  # Last 10 files
            
            if not recent_files:
                return {"status": "no_data", "message": "No metrics data available"}
            
            # Analyze recent metrics
            cpu_values = []
            memory_values = []
            disk_values = []
            response_times = []
            
            for metrics_file in recent_files:
                try:
                    with open(metrics_file, 'r') as f:
                        data = json.load(f)
                        
                        if data.get('system'):
                            cpu_values.append(data['system']['cpu_percent'])
                            memory_values.append(data['system']['memory_percent'])
                            disk_values.append(data['system']['disk_percent'])
                        
                        if data.get('application'):
                            response_times.append(data['application']['response_time'])
                
                except Exception as e:
                    logger.error(f"Error reading metrics file {metrics_file}: {e}")
                    continue
            
            # Calculate averages
            avg_cpu = sum(cpu_values) / len(cpu_values) if cpu_values else 0
            avg_memory = sum(memory_values) / len(memory_values) if memory_values else 0
            avg_disk = sum(disk_values) / len(disk_values) if disk_values else 0
            avg_response = sum(response_times) / len(response_times) if response_times else 0
            
            # Generate health score (0-100)
            health_score = 100
            if avg_cpu > 80:
                health_score -= 20
            elif avg_cpu > 60:
                health_score -= 10
            
            if avg_memory > 85:
                health_score -= 20
            elif avg_memory > 70:
                health_score -= 10
            
            if avg_disk > 90:
                health_score -= 20
            elif avg_disk > 80:
                health_score -= 10
            
            if avg_response > 3:
                health_score -= 15
            elif avg_response > 1:
                health_score -= 5
            
            health_score = max(0, health_score)
            
            return {
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "health_score": health_score,
                "averages": {
                    "cpu_percent": round(avg_cpu, 2),
                    "memory_percent": round(avg_memory, 2),
                    "disk_percent": round(avg_disk, 2),
                    "response_time": round(avg_response, 3)
                },
                "sample_count": len(recent_files),
                "recommendations": self.get_recommendations(avg_cpu, avg_memory, avg_disk, avg_response)
            }
            
        except Exception as e:
            logger.error(f"Error generating summary report: {e}")
            return {"status": "error", "message": str(e)}
    
    def get_recommendations(self, cpu, memory, disk, response_time) -> List[str]:
        """Generate performance recommendations"""
        recommendations = []
        
        if cpu > 75:
            recommendations.append("High CPU usage detected. Consider scaling up or optimizing processes.")
        
        if memory > 80:
            recommendations.append("High memory usage detected. Consider increasing memory or optimizing applications.")
        
        if disk > 85:
            recommendations.append("High disk usage detected. Consider cleaning up files or adding storage.")
        
        if response_time > 2:
            recommendations.append("Slow response times detected. Consider optimizing database queries or adding caching.")
        
        if not recommendations:
            recommendations.append("System performance is within normal parameters.")
        
        return recommendations
    
    def run_monitoring_cycle(self):
        """Run one complete monitoring cycle"""
        logger.info("Starting monitoring cycle...")
        
        # Collect metrics
        system_metrics = None
        app_metrics = None
        container_metrics = []
        
        if self.config['monitoring']['enable_system_metrics']:
            system_metrics = self.collect_system_metrics()
        
        if self.config['monitoring']['enable_application_metrics']:
            app_metrics = self.collect_application_metrics()
        
        if self.config['monitoring']['enable_container_metrics']:
            container_metrics = self.collect_container_metrics()
        
        # Check thresholds and send alerts
        alerts = self.check_thresholds(system_metrics, app_metrics)
        for alert in alerts:
            self.send_alert(alert)
        
        # Save metrics
        self.save_metrics(system_metrics, app_metrics, container_metrics)
        
        # Cleanup old files
        self.cleanup_old_metrics()
        
        # Log summary
        if system_metrics:
            logger.info(f"System: CPU={system_metrics.cpu_percent:.1f}% "
                       f"MEM={system_metrics.memory_percent:.1f}% "
                       f"DISK={system_metrics.disk_percent:.1f}%")
        
        if app_metrics:
            logger.info(f"Application: Response={app_metrics.response_time:.2f}s "
                       f"Users={app_metrics.active_users}")
        
        if container_metrics:
            logger.info(f"Containers: {len(container_metrics)} monitored")
        
        logger.info("Monitoring cycle completed")
    
    def start_monitoring(self):
        """Start continuous monitoring"""
        logger.info("Starting performance monitoring...")
        interval = self.config['monitoring']['interval_seconds']
        
        try:
            while True:
                self.run_monitoring_cycle()
                time.sleep(interval)
        
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
        except Exception as e:
            logger.error(f"Monitoring error: {e}")
            raise

class MonitoringDashboard:
    """Simple web dashboard for monitoring data"""
    
    def __init__(self, monitor: PerformanceMonitor):
        self.monitor = monitor
    
    def generate_html_report(self) -> str:
        """Generate HTML dashboard"""
        report = self.monitor.generate_summary_report()
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>System Performance Dashboard</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{ background: #2c3e50; color: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }}
        .metrics {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; }}
        .metric-card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .metric-value {{ font-size: 2em; font-weight: bold; color: #3498db; }}
        .metric-label {{ color: #7f8c8d; font-size: 0.9em; }}
        .health-score {{ font-size: 3em; text-align: center; }}
        .health-good {{ color: #27ae60; }}
        .health-warning {{ color: #f39c12; }}
        .health-critical {{ color: #e74c3c; }}
        .recommendations {{ background: white; padding: 20px; border-radius: 8px; margin-top: 20px; }}
        .timestamp {{ color: #7f8c8d; font-size: 0.9em; }}
        ul {{ padding-left: 20px; }}
        li {{ margin: 5px 0; }}
    </style>
    <meta http-equiv="refresh" content="60">
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🖥️ System Performance Dashboard</h1>
            <p class="timestamp">Last updated: {report.get('timestamp', 'N/A')}</p>
        </div>
        
        <div class="metrics">
            <div class="metric-card">
                <div class="metric-value health-score {'health-good' if report.get('health_score', 0) > 80 else 'health-warning' if report.get('health_score', 0) > 60 else 'health-critical'}">{report.get('health_score', 0)}</div>
                <div class="metric-label">Overall Health Score</div>
            </div>
            
            <div class="metric-card">
                <div class="metric-value">{report.get('averages', {}).get('cpu_percent', 0):.1f}%</div>
                <div class="metric-label">Average CPU Usage</div>
            </div>
            
            <div class="metric-card">
                <div class="metric-value">{report.get('averages', {}).get('memory_percent', 0):.1f}%</div>
                <div class="metric-label">Average Memory Usage</div>
            </div>
            
            <div class="metric-card">
                <div class="metric-value">{report.get('averages', {}).get('disk_percent', 0):.1f}%</div>
                <div class="metric-label">Average Disk Usage</div>
            </div>
            
            <div class="metric-card">
                <div class="metric-value">{report.get('averages', {}).get('response_time', 0):.2f}s</div>
                <div class="metric-label">Average Response Time</div>
            </div>
            
            <div class="metric-card">
                <div class="metric-value">{report.get('sample_count', 0)}</div>
                <div class="metric-label">Data Points</div>
            </div>
        </div>
        
        <div class="recommendations">
            <h3>📋 Recommendations</h3>
            <ul>
                {''.join(f'<li>{rec}</li>' for rec in report.get('recommendations', []))}
            </ul>
        </div>
    </div>
</body>
</html>
        """
        
        return html
    
    def save_dashboard(self, filename='dashboard.html'):
        """Save HTML dashboard to file"""
        html = self.generate_html_report()
        with open(filename, 'w') as f:
            f.write(html)
        logger.info(f"Dashboard saved to {filename}")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Performance Monitoring System')
    parser.add_argument('--config', default='monitor_config.json', help='Configuration file')
    parser.add_argument('--once', action='store_true', help='Run monitoring once and exit')
    parser.add_argument('--dashboard', action='store_true', help='Generate dashboard only')
    parser.add_argument('--report', action='store_true', help='Generate summary report')
    
    args = parser.parse_args()
    
    try:
        # Initialize monitor
        monitor = PerformanceMonitor(args.config)
        
        if args.dashboard:
            # Generate dashboard
            dashboard = MonitoringDashboard(monitor)
            dashboard.save_dashboard()
            print("✅ Dashboard generated: dashboard.html")
        
        elif args.report:
            # Generate summary report
            report = monitor.generate_summary_report()
            print(json.dumps(report, indent=2))
        
        elif args.once:
            # Run once
            monitor.run_monitoring_cycle()
            print("✅ Monitoring cycle completed")
        
        else:
            # Start continuous monitoring
            monitor.start_monitoring()
    
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()