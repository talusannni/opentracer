# app/services/audit_service.py

from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog
from datetime import datetime
from app.core.logging import logger
import json
import secrets

class AuditService:
    """Audit logging service"""
    
    @staticmethod
    async def log_event(
        db: Session,
        user_id: str,
        action: str,
        resource_type: str,
        resource_id: str = None,
        details: dict = None,
        ip_address: str = None,
        user_agent: str = None,
        status: str = "success"
    ):
        """Log an audit event"""
        try:
            audit_log = AuditLog(
                id=secrets.token_urlsafe(16),
                user_id=user_id,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                details=json.dumps(details) if details else None,
                ip_address=ip_address,
                user_agent=user_agent,
                timestamp=datetime.utcnow(),
                status=status
            )
            
            db.add(audit_log)
            db.commit()
            
            logger.info(f"Audit log: {action} on {resource_type} by user {user_id}")
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to log audit event: {str(e)}")
            # Don't raise exception - audit logging shouldn't break the main flow
    
    @staticmethod
    async def log_authentication_event(
        db: Session,
        user_id: str,
        action: str,  # login, logout, failed_login
        ip_address: str = None,
        user_agent: str = None,
        details: dict = None
    ):
        """Log authentication events"""
        await AuditService.log_event(
            db=db,
            user_id=user_id,
            action=action,
            resource_type="authentication",
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
            status="success" if action != "failed_login" else "failure"
        )
    
    @staticmethod
    async def log_trace_event(
        db: Session,
        user_id: str,
        action: str,  # create, read, update, delete
        resource_id: str = None,
        details: dict = None,
        ip_address: str = None
    ):
        """Log trace-related events"""
        await AuditService.log_event(
            db=db,
            user_id=user_id,
            action=action,
            resource_type="trace",
            resource_id=resource_id,
            details=details,
            ip_address=ip_address
        )
    
    @staticmethod
    async def log_api_key_event(
        db: Session,
        user_id: str,
        action: str,  # create, revoke, use
        resource_id: str = None,
        details: dict = None,
        ip_address: str = None
    ):
        """Log API key events"""
        await AuditService.log_event(
            db=db,
            user_id=user_id,
            action=action,
            resource_type="api_key",
            resource_id=resource_id,
            details=details,
            ip_address=ip_address
        )
    
    @staticmethod
    async def get_user_audit_logs(
        db: Session,
        user_id: str,
        limit: int = 100,
        offset: int = 0
    ) -> list:
        """Get audit logs for a specific user"""
        try:
            logs = db.query(AuditLog).filter(
                AuditLog.user_id == user_id
            ).order_by(
                AuditLog.timestamp.desc()
            ).offset(offset).limit(limit).all()
            
            return [
                {
                    "id": log.id,
                    "action": log.action,
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "details": json.loads(log.details) if log.details else None,
                    "ip_address": log.ip_address,
                    "timestamp": log.timestamp,
                    "status": log.status
                }
                for log in logs
            ]
            
        except Exception as e:
            logger.error(f"Failed to get audit logs for user {user_id}: {str(e)}")
            return []
    
    @staticmethod
    async def get_system_audit_logs(
        db: Session,
        limit: int = 100,
        offset: int = 0,
        action_filter: str = None
    ) -> list:
        """Get system-wide audit logs (admin only)"""
        try:
            query = db.query(AuditLog)
            
            if action_filter:
                query = query.filter(AuditLog.action == action_filter)
            
            logs = query.order_by(
                AuditLog.timestamp.desc()
            ).offset(offset).limit(limit).all()
            
            return [
                {
                    "id": log.id,
                    "user_id": log.user_id,
                    "action": log.action,
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "details": json.loads(log.details) if log.details else None,
                    "ip_address": log.ip_address,
                    "timestamp": log.timestamp,
                    "status": log.status
                }
                for log in logs
            ]
            
        except Exception as e:
            logger.error(f"Failed to get system audit logs: {str(e)}")
            return []
    
    @staticmethod
    async def cleanup_old_logs(db: Session, days_to_keep: int = 90):
        """Clean up old audit logs"""
        try:
            cutoff_date = datetime.utcnow() - datetime.timedelta(days=days_to_keep)
            
            deleted_count = db.query(AuditLog).filter(
                AuditLog.timestamp < cutoff_date
            ).delete()
            
            db.commit()
            logger.info(f"Cleaned up {deleted_count} old audit logs")
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to cleanup old audit logs: {str(e)}")
