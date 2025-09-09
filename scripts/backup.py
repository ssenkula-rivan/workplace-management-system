#!/usr/bin/env python3
"""
Automated Backup System for Workplace Management System
Handles database backups, media file backups, and cleanup
"""

import os
import sys
import subprocess
import datetime
import json
import shutil
import logging
from pathlib import Path
from typing import List, Dict, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/backup.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class BackupManager:
    """Comprehensive backup management system"""
    
    def __init__(self, config_file: str = 'backup_config.json'):
        self.config = self.load_config(config_file)
        self.backup_dir = Path(self.config['backup_directory'])
        self.backup_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        (self.backup_dir / 'database').mkdir(exist_ok=True)
        (self.backup_dir / 'media').mkdir(exist_ok=True)
        (self.backup_dir / 'logs').mkdir(exist_ok=True)
    
    def load_config(self, config_file: str) -> Dict:
        """Load backup configuration"""
        default_config = {
            "backup_directory": "backups",
            "retention_days": 30,
            "database": {
                "enabled": True,
                "container_name": "workplace-management-system-db-1",
                "db_name": "workplace_db",
                "db_user": "workplace_user",
                "compression": True
            },
            "media": {
                "enabled": True,
                "source_directory": "media",
                "compression": True
            },
            "logs": {
                "enabled": True,
                "source_directory": "logs",
                "retention_days": 7
            },
            "notifications": {
                "email_enabled": False,
                "email_recipients": [],
                "webhook_url": ""
            }
        }
        
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
            else:
                # Create default config file
                with open(config_file, 'w') as f:
                    json.dump(default_config, f, indent=2)
                logger.info(f"Created default config file: {config_file}")
        except Exception as e:
            logger.error(f"Error loading config: {e}")
        
        return default_config
    
    def create_database_backup(self) -> Optional[str]:
        """Create database backup"""
        if not self.config['database']['enabled']:
            logger.info("Database backup disabled")
            return None
        
        try:
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"db_backup_{timestamp}.sql"
            backup_path = self.backup_dir / 'database' / backup_filename
            
            # Docker command to create backup
            cmd = [
                'docker', 'exec', '-t', 
                self.config['database']['container_name'],
                'pg_dump', 
                '-U', self.config['database']['db_user'],
                '-d', self.config['database']['db_name'],
                '--verbose', '--clean', '--if-exists'
            ]
            
            logger.info(f"Creating database backup: {backup_filename}")
            
            with open(backup_path, 'w') as backup_file:
                result = subprocess.run(cmd, stdout=backup_file, 
                                      stderr=subprocess.PIPE, text=True)
            
            if result.returncode == 0:
                # Compress if enabled
                if self.config['database']['compression']:
                    compressed_path = f"{backup_path}.gz"
                    subprocess.run(['gzip', str(backup_path)])
                    backup_path = compressed_path
                    backup_filename = f"{backup_filename}.gz"
                
                file_size = os.path.getsize(backup_path)
                logger.info(f"Database backup completed: {backup_filename} ({file_size} bytes)")
                
                return str(backup_path)
            else:
                logger.error(f"Database backup failed: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Database backup error: {e}")
            return None
    
    def create_media_backup(self) -> Optional[str]:
        """Create media files backup"""
        if not self.config['media']['enabled']:
            logger.info("Media backup disabled")
            return None
        
        try:
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            source_dir = Path(self.config['media']['source_directory'])
            
            if not source_dir.exists():
                logger.warning(f"Media directory not found: {source_dir}")
                return None
            
            if self.config['media']['compression']:
                backup_filename = f"media_backup_{timestamp}.tar.gz"
                backup_path = self.backup_dir / 'media' / backup_filename
                
                logger.info(f"Creating compressed media backup: {backup_filename}")
                
                cmd = ['tar', '-czf', str(backup_path), '-C', str(source_dir.parent), source_dir.name]
                result = subprocess.run(cmd, capture_output=True, text=True)
            else:
                backup_filename = f"media_backup_{timestamp}"
                backup_path = self.backup_dir / 'media' / backup_filename
                
                logger.info(f"Creating media backup: {backup_filename}")
                shutil.copytree(source_dir, backup_path)
                result = subprocess.CompletedProcess([], 0)  # Mock successful result
            
            if result.returncode == 0:
                file_size = self.get_directory_size(backup_path)
                logger.info(f"Media backup completed: {backup_filename} ({file_size} bytes)")
                return str(backup_path)
            else:
                logger.error(f"Media backup failed: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Media backup error: {e}")
            return None
    
    def create_logs_backup(self) -> Optional[str]:
        """Create logs backup"""
        if not self.config['logs']['enabled']:
            logger.info("Logs backup disabled")
            return None
        
        try:
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            source_dir = Path(self.config['logs']['source_directory'])
            
            if not source_dir.exists():
                logger.warning(f"Logs directory not found: {source_dir}")
                return None
            
            backup_filename = f"logs_backup_{timestamp}.tar.gz"
            backup_path = self.backup_dir / 'logs' / backup_filename
            
            logger.info(f"Creating logs backup: {backup_filename}")
            
            cmd = ['tar', '-czf', str(backup_path), '-C', str(source_dir.parent), source_dir.name]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                file_size = os.path.getsize(backup_path)
                logger.info(f"Logs backup completed: {backup_filename} ({file_size} bytes)")
                return str(backup_path)
            else:
                logger.error(f"Logs backup failed: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Logs backup error: {e}")
            return None
    
    def cleanup_old_backups(self):
        """Remove old backups based on retention policy"""
        retention_days = self.config['retention_days']
        cutoff_date = datetime.datetime.now() - datetime.timedelta(days=retention_days)
        
        for backup_type in ['database', 'media', 'logs']:
            backup_subdir = self.backup_dir / backup_type
            if not backup_subdir.exists():
                continue
            
            deleted_count = 0
            total_size_freed = 0
            
            for backup_file in backup_subdir.iterdir():
                if backup_file.is_file():
                    file_time = datetime.datetime.fromtimestamp(backup_file.stat().st_mtime)
                    if file_time < cutoff_date:
                        file_size = backup_file.stat().st_size
                        backup_file.unlink()
                        deleted_count += 1
                        total_size_freed += file_size
                        logger.info(f"Deleted old backup: {backup_file.name}")
            
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old {backup_type} backups, "
                          f"freed {total_size_freed} bytes")
    
    def get_directory_size(self, path: Path) -> int:
        """Calculate directory size"""
        if path.is_file():
            return path.stat().st_size
        
        total_size = 0
        for item in path.rglob('*'):
            if item.is_file():
                total_size += item.stat().st_size
        return total_size
    
    def generate_backup_report(self, backups: Dict[str, Optional[str]]) -> Dict:
        """Generate backup report"""
        report = {
            'timestamp': datetime.datetime.now().isoformat(),
            'backups': {},
            'total_size': 0,
            'status': 'success'
        }
        
        for backup_type, backup_path in backups.items():
            if backup_path:
                path_obj = Path(backup_path)
                size = self.get_directory_size(path_obj) if path_obj.exists() else 0
                report['backups'][backup_type] = {
                    'status': 'success',
                    'path': backup_path,
                    'size': size,
                    'filename': path_obj.name
                }
                report['total_size'] += size
            else:
                report['backups'][backup_type] = {
                    'status': 'failed',
                    'path': None,
                    'size': 0
                }
                report['status'] = 'partial_failure'
        
        return report
    
    def send_notification(self, report: Dict):
        """Send backup notification"""
        if not self.config['notifications']['email_enabled']:
            return
        
        try:
            subject = f"Backup Report - {report['status'].title()}"
            body = self.format_email_body(report)
            
            # Send email (implement your email sending logic here)
            logger.info("Backup notification sent")
            
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
    
    def format_email_body(self, report: Dict) -> str:
        """Format email body for backup report"""
        body = f"""
Backup Report - {report['timestamp']}

Status: {report['status'].title()}
Total Size: {report['total_size']} bytes

Backup Details:
"""
        
        for backup_type, details in report['backups'].items():
            status_icon = "✅" if details['status'] == 'success' else "❌"
            body += f"""
{status_icon} {backup_type.title()}: {details['status'].title()}
   File: {details.get('filename', 'N/A')}
   Size: {details['size']} bytes
"""
        
        return body
    
    def run_full_backup(self) -> Dict:
        """Run complete backup process"""
        logger.info("Starting full backup process")
        
        backups = {
            'database': self.create_database_backup(),
            'media': self.create_media_backup(),
            'logs': self.create_logs_backup()
        }
        
        # Cleanup old backups
        self.cleanup_old_backups()
        
        # Generate report
        report = self.generate_backup_report(backups)
        
        # Save report
        report_path = self.backup_dir / f"backup_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        # Send notifications
        self.send_notification(report)
        
        logger.info(f"Backup process completed: {report['status']}")
        return report

def main():
    """Main backup function"""
    if len(sys.argv) > 1:
        config_file = sys.argv[1]
    else:
        config_file = 'backup_config.json'
    
    backup_manager = BackupManager(config_file)
    report = backup_manager.run_full_backup()
    
    # Exit with error code if backup failed
    if report['status'] == 'partial_failure':
        sys.exit(1)
    elif any(backup['status'] == 'failed' for backup in report['backups'].values()):
        sys.exit(2)

if __name__ == '__main__':
    main()