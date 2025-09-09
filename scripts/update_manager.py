#!/usr/bin/env python3
"""
Performance Monitoring System for Workplace Management System
Monitors system health, performance metrics, and generates alerts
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
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict

# Setup logging
def setup_logging():
    """Setup logging configuration"""
    log_dir = Path('logs')
    log_dir.mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / 'monitor.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

logger = setup_logging()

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
    
    def load_config(self, config_file: str) -> Dict[str, Any]:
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
                "health_endpoint": "/health/",
                "metrics_endpoint": "/api/metrics/",
                "timeout": 30
            },
            "containers": [
                "workplace-web",
                "workplace-db",
                "workplace-redis"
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
    
    def collect_system_metrics(self) -> Optional[SystemMetrics]:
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
    
    def collect_application_metrics(self) -> Optional[ApplicationMetrics]:
        """Collect application-specific metrics"""
        try:
            base_url = self.config['application']['base_url']
            timeout = self.config['application']['timeout']
            
            # Health check with response time
            start_time = time.time()
            try:
                health_response = requests.get(
                    f"{base_url}{self.config['application']['health_endpoint']}",
                    timeout=timeout
                )
                response_time = time.time() - start_time
                health_response.raise_for_status()
            except requests.exceptions.RequestException:
                response_time = time.time() - start_time
                logger.warning(f"Health check failed, response time: {response_time:.3f}s")
            
            # Try to get application metrics
            try:
                metrics_response = requests.get(
                    f"{base_url}{self.config['application']['metrics_endpoint']}",
                    timeout=timeout
                )
                metrics_data = metrics_response.json() if metrics_response.status_code == 200 else {}
            except requests.exceptions.RequestException:
                metrics_data = {}
            
            return ApplicationMetrics(
                timestamp=datetime.now().isoformat(),
                response_time=response_time,
                active_users=metrics_data.get('active_users', 0),
                database_connections=metrics_data.get('db_connections', 0),
                cache_hit_ratio=metrics_data.get('cache_hit_ratio', 0.0),
                error_rate=metrics_data.get('error_rate', 0.0),
                request_rate=metrics_data.get('request_rate', 0.0)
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
                            cpu_count = len(cpu_usage.get('percpu_usage', [1]))
                            cpu_percent = (cpu_delta / system_delta) * cpu_count * 100.0
                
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
    
    def check_thresholds(self, system_metrics: Optional[SystemMetrics], 
                        app_metrics: Optional[ApplicationMetrics]) -> List[Dict[str, Any]]:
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
    
    def send_alert(self, alert: Dict[str, Any]):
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
    
    def save_metrics(self, system_metrics: Optional[SystemMetrics], 
                    app_metrics: Optional[ApplicationMetrics],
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
            file_time = datetime.fromtimestamp(metrics_file.stat().st_mtime)
            if file_time < cutoff_time:
                metrics_file.unlink()
                deleted_count += 1
        
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old metrics files")
    
    def generate_summary_report(self) -> Dict[str, Any]:
        """Generate summary performance report"""
        try:
            # Read recent metrics
            recent_files = sorted(self.metrics_dir.glob("metrics_*.json"))[-10:]  # Last 10 files
            
            if not recent_files:
                return {'error': 'No metrics files found'}
            
            metrics_data = []
            for file_path in recent_files:
                with open(file_path, 'r') as f:
                    metrics_data.append(json.load(f))
            
            # Calculate averages and trends
            system_metrics = [m['system'] for m in metrics_data if m.get('system')]
            app_metrics = [m['application'] for m in metrics_data if m.get('application')]
            
            report = {
                'timestamp': datetime.now().isoformat(),
                'period': f"Last {len(metrics_data)} measurements",
                'system_summary': {},
                'application_summary': {},
                'recommendations': []
            }
            
            if system_metrics:
                avg_cpu = sum(m['cpu_percent'] for m in system_metrics) / len(system_metrics)
                avg_memory = sum(m['memory_percent'] for m in system_metrics) / len(system_metrics)
                avg_disk = sum(m['disk_percent'] for m in system_metrics) / len(system_metrics)
                
                report['system_summary'] = {
                    'avg_cpu_percent': round(avg_cpu, 2),
                    'avg_memory_percent': round(avg_memory, 2),
                    'avg_disk_percent': round(avg_disk, 2),
                    'max_cpu_percent': max(m['cpu_percent'] for m in system_metrics),
                    'max_memory_percent': max(m['memory_percent'] for m in system_metrics)
                }
                
                # Generate recommendations
                if avg_cpu > 60:
                    report['recommendations'].append("Consider CPU optimization or scaling")
                if avg_memory > 70:
                    report['recommendations'].append("Monitor memory usage, consider increasing RAM")
                if avg_disk > 80:
                    report['recommendations'].append("Disk space is getting low, consider cleanup")
            
            if app_metrics:
                avg_response_time = sum(m['response_time'] for m in app_metrics) / len(app_metrics)
                
                report['application_summary'] = {
                    'avg_response_time': round(avg_response_time, 3),
                    'max_response_time': max(m['response_time'] for m in app_metrics),
                    'min_response_time': min(m['response_time'] for m in app_metrics)
                }
                
                if avg_response_time > 1.0:
                    report['recommendations'].append("Application response time is slow, investigate bottlenecks")
            
            return report
            
        except Exception as e:
            logger.error(f"Report generation error: {e}")
            return {'error': str(e)}
    
    def run_monitoring_cycle(self):
        """Run one complete monitoring cycle"""
        logger.info("Starting monitoring cycle")
        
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
            logger.info(f"System: CPU {system_metrics.cpu_percent:.1f}%, "
                       f"Memory {system_metrics.memory_percent:.1f}%, "
                       f"Disk {system_metrics.disk_percent:.1f}%")
        
        if app_metrics:
            logger.info(f"Application: Response time {app_metrics.response_time:.3f}s")
        
        if container_metrics:
            logger.info(f"Containers: {len(container_metrics)} monitored")
        
        logger.info("Monitoring cycle completed")
    
    def start_continuous_monitoring(self):
        """Start continuous monitoring loop"""
        interval = self.config['monitoring']['interval_seconds']
        logger.info(f"Starting continuous monitoring (interval: {interval}s)")
        
        try:
            while True:
                try:
                    self.run_monitoring_cycle()
                except Exception as e:
                    logger.error(f"Monitoring cycle error: {e}")
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
        except Exception as e:
            logger.error(f"Monitoring error: {e}")

def main():
    """Main monitoring function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Workplace Management System Monitor')
    parser.add_argument('--config', default='monitor_config.json', help='Config file path')
    parser.add_argument('--once', action='store_true', help='Run once instead of continuous')
    parser.add_argument('--report', action='store_true', help='Generate summary report')
    
    args = parser.parse_args()
    
    monitor = PerformanceMonitor(args.config)
    
    if args.report:
        report = monitor.generate_summary_report()
        print(json.dumps(report, indent=2))
    elif args.once:
        monitor.run_monitoring_cycle()
    else:
        monitor.start_continuous_monitoring()

if __name__ == '__main__':
    main()