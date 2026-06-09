# app/monitoring/alerts.py

import asyncio
import json
import os
import smtplib
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

try:
    from email.mime.text import MimeText
    from email.mime.multipart import MimeMultipart
    EMAIL_AVAILABLE = True
except ImportError:
    EMAIL_AVAILABLE = False
    MimeText = None
    MimeMultipart = None

from app.core.config import settings
from app.core.logging import logger

class AlertSeverity:
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"

class AlertLevel:
    IMMEDIATE = "immediate"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class Alert:
    """Alert data structure"""
    
    def __init__(
        self,
        title: str,
        message: str,
        severity: str,
        level: str,
        source: str,
        timestamp: datetime = None,
        metadata: Dict[str, Any] = None
    ):
        self.title = title
        self.message = message
        self.severity = severity
        self.level = level
        self.source = source
        self.timestamp = timestamp or datetime.utcnow()
        self.metadata = metadata or {}
        self.id = f"{source}_{int(self.timestamp.timestamp())}"

class AlertManager:
    """Manages alert generation, routing, and delivery"""
    
    def __init__(self):
        self.active_alerts = {}
        self.alert_history = []
        self.alert_rules = self._load_default_rules()
        self.notification_channels = self._setup_notification_channels()
    
    def _load_default_rules(self) -> List[Dict]:
        """Load default alerting rules"""
        return [
            {
                "name": "high_cpu_usage",
                "condition": "cpu_percent > 80",
                "severity": AlertSeverity.WARNING,
                "level": AlertLevel.HIGH,
                "message": "CPU usage is {cpu_percent}%",
                "cooldown": 300  # 5 minutes
            },
            {
                "name": "high_memory_usage",
                "condition": "memory_percent > 85",
                "severity": AlertSeverity.WARNING,
                "level": AlertLevel.HIGH,
                "message": "Memory usage is {memory_percent}%",
                "cooldown": 300
            },
            {
                "name": "database_unhealthy",
                "condition": "database_status != 'healthy'",
                "severity": AlertSeverity.CRITICAL,
                "level": AlertLevel.IMMEDIATE,
                "message": "Database health check failed: {database_status}",
                "cooldown": 60
            },
            {
                "name": "cache_unhealthy",
                "condition": "cache_status == 'unhealthy'",
                "severity": AlertSeverity.WARNING,
                "level": AlertLevel.MEDIUM,
                "message": "Cache health check failed",
                "cooldown": 300
            },
            {
                "name": "high_error_rate",
                "condition": "error_rate > 0.1",
                "severity": AlertSeverity.WARNING,
                "level": AlertLevel.HIGH,
                "message": "Error rate is {error_rate:.2%}",
                "cooldown": 600
            },
            {
                "name": "slow_response_time",
                "condition": "avg_response_time > 5.0",
                "severity": AlertSeverity.WARNING,
                "level": AlertLevel.MEDIUM,
                "message": "Average response time is {avg_response_time:.2f}s",
                "cooldown": 300
            }
        ]
    
    def _setup_notification_channels(self) -> List[Dict]:
        """Setup notification channels"""
        channels = []
        
        # Email channel
        if settings.ENVIRONMENT == "production":
            channels.append({
                "type": "email",
                "enabled": os.getenv("ALERT_EMAIL_ENABLED", "false").lower() == "true",
                "config": {
                    "smtp_server": os.getenv("SMTP_SERVER", "smtp.gmail.com"),
                    "smtp_port": int(os.getenv("SMTP_PORT", "587")),
                    "username": os.getenv("SMTP_USERNAME"),
                    "password": os.getenv("SMTP_PASSWORD"),
                    "from_email": os.getenv("ALERT_FROM_EMAIL"),
                    "to_emails": os.getenv("ALERT_TO_EMAILS", "").split(",")
                }
            })
        
        # Webhook channel
        webhook_url = os.getenv("ALERT_WEBHOOK_URL")
        if webhook_url:
            channels.append({
                "type": "webhook",
                "enabled": True,
                "config": {"url": webhook_url}
            })
        
        return channels
    
    async def check_alerts(self, health_data: Dict[str, Any]):
        """Check all alert conditions"""
        try:
            metrics = self._extract_metrics(health_data)
            
            for rule in self.alert_rules:
                if self._evaluate_condition(rule["condition"], metrics):
                    await self._trigger_alert(rule, metrics)
        
        except Exception as e:
            logger.error(f"Error checking alerts: {str(e)}")
    
    def _extract_metrics(self, health_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract metrics from health data"""
        metrics = {}
        
        # System metrics
        system = health_data.get("checks", {}).get("system", {})
        metrics["cpu_percent"] = system.get("cpu_percent", 0)
        metrics["memory_percent"] = system.get("memory_percent", 0)
        
        # Database metrics
        database = health_data.get("checks", {}).get("database", {})
        metrics["database_status"] = database.get("status", "unknown")
        
        # Cache metrics
        cache = health_data.get("checks", {}).get("cache", {})
        metrics["cache_status"] = cache.get("status", "unknown")
        
        # Application metrics (would be populated from metrics collector)
        metrics["error_rate"] = 0.05  # Placeholder
        metrics["avg_response_time"] = 2.5  # Placeholder
        
        return metrics
    
    def _evaluate_condition(self, condition: str, metrics: Dict[str, Any]) -> bool:
        """Evaluate alert condition"""
        try:
            # Simple condition evaluation (in production, use a safer method)
            context = metrics.copy()
            return eval(condition, {"__builtins__": {}}, context)
        except Exception as e:
            logger.error(f"Error evaluating condition '{condition}': {str(e)}")
            return False
    
    async def _trigger_alert(self, rule: Dict, metrics: Dict[str, Any]):
        """Trigger an alert"""
        alert_id = f"{rule['name']}_{int(datetime.utcnow().timestamp())}"
        
        # Check cooldown
        if self._is_in_cooldown(rule["name"], rule.get("cooldown", 300)):
            return
        
        # Create alert
        message = rule["message"].format(**metrics)
        
        alert = Alert(
            title=f"CortexTrace Alert: {rule['name']}",
            message=message,
            severity=rule["severity"],
            level=rule["level"],
            source=rule["name"],
            metadata={
                "rule": rule["name"],
                "metrics": metrics
            }
        )
        
        # Store alert
        self.active_alerts[alert_id] = alert
        self.alert_history.append(alert)
        
        # Keep history manageable
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-1000:]
        
        # Send notifications
        await self._send_notifications(alert)
        
        logger.warning(f"Alert triggered: {alert.title} - {alert.message}")
    
    def _is_in_cooldown(self, rule_name: str, cooldown_seconds: int) -> bool:
        """Check if rule is in cooldown period"""
        cutoff_time = datetime.utcnow() - timedelta(seconds=cooldown_seconds)
        
        for alert in reversed(self.alert_history):
            if alert.source == rule_name and alert.timestamp > cutoff_time:
                return True
        
        return False
    
    async def _send_notifications(self, alert: Alert):
        """Send alert notifications"""
        for channel in self.notification_channels:
            if not channel.get("enabled", False):
                continue
            
            try:
                if channel["type"] == "email":
                    await self._send_email_notification(alert, channel["config"])
                elif channel["type"] == "webhook":
                    await self._send_webhook_notification(alert, channel["config"])
            except Exception as e:
                logger.error(f"Failed to send {channel['type']} notification: {str(e)}")
    
    async def _send_email_notification(self, alert: Alert, config: Dict):
        """Send email notification"""
        try:
            msg = MimeMultipart()
            msg['From'] = config['from_email']
            msg['To'] = ', '.join(config['to_emails'])
            msg['Subject'] = f"[{alert.severity.upper()}] {alert.title}"
            
            body = f"""
Alert Details:
- Title: {alert.title}
- Severity: {alert.severity}
- Level: {alert.level}
- Time: {alert.timestamp}
- Message: {alert.message}
- Source: {alert.source}

Metadata:
{json.dumps(alert.metadata, indent=2)}
"""
            
            msg.attach(MimeText(body, 'plain'))
            
            server = smtplib.SMTP(config['smtp_server'], config['smtp_port'])
            server.starttls()
            server.login(config['username'], config['password'])
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Email alert sent for {alert.title}")
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {str(e)}")
    
    async def _send_webhook_notification(self, alert: Alert, config: Dict):
        """Send webhook notification"""
        try:
            import aiohttp
            
            payload = {
                "alert_id": alert.id,
                "title": alert.title,
                "message": alert.message,
                "severity": alert.severity,
                "level": alert.level,
                "source": alert.source,
                "timestamp": alert.timestamp.isoformat(),
                "metadata": alert.metadata
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(config['url'], json=payload) as response:
                    if response.status == 200:
                        logger.info(f"Webhook alert sent for {alert.title}")
                    else:
                        logger.error(f"Webhook alert failed: {response.status}")
                        
        except Exception as e:
            logger.error(f"Failed to send webhook alert: {str(e)}")
    
    def get_active_alerts(self) -> List[Dict]:
        """Get active alerts"""
        return [
            {
                "id": alert.id,
                "title": alert.title,
                "message": alert.message,
                "severity": alert.severity,
                "level": alert.level,
                "source": alert.source,
                "timestamp": alert.timestamp.isoformat()
            }
            for alert in self.active_alerts.values()
        ]
    
    def get_alert_history(self, limit: int = 100) -> List[Dict]:
        """Get alert history"""
        return [
            {
                "id": alert.id,
                "title": alert.title,
                "message": alert.message,
                "severity": alert.severity,
                "level": alert.level,
                "source": alert.source,
                "timestamp": alert.timestamp.isoformat()
            }
            for alert in reversed(self.alert_history[-limit:])
        ]
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert"""
        if alert_id in self.active_alerts:
            del self.active_alerts[alert_id]
            return True
        return False

# Global alert manager
alert_manager = AlertManager()
