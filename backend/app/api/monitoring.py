# app/api/monitoring.py

from fastapi import APIRouter, Depends, HTTPException, status, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.db.database import get_db
from app.monitoring.metrics import metrics, HealthChecker
from app.monitoring.alerts import alert_manager
from app.core.auth import require_permissions
from app.core.logging import logger

router = APIRouter()

@router.get(
    "/metrics",
    response_class=PlainTextResponse,
    summary="Prometheus metrics",
    description="Export Prometheus metrics for monitoring and alerting.",
    tags=["Monitoring"],
    responses={
        200: {"description": "Metrics exported successfully"},
        401: {"description": "Authentication required"}
    }
)
async def get_metrics(
    current_user = Depends(require_permissions(["monitoring:read"]))
):
    """Get Prometheus metrics"""
    try:
        from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
        metrics_data = generate_latest()
        return Response(content=metrics_data, media_type=CONTENT_TYPE_LATEST)
    except Exception as e:
        logger.error(f"Failed to generate metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate metrics"
        )

@router.get(
    "/health",
    summary="Health check endpoint",
    description="Comprehensive health check for monitoring systems.",
    tags=["Monitoring"],
    responses={
        200: {"description": "Health check completed"},
        503: {"description": "Service unhealthy"}
    }
)
async def health_check():
    """Health check endpoint (no auth required for load balancers)"""
    try:
        health_data = await HealthChecker.get_overall_health()
        
        if health_data["status"] == "healthy":
            return health_data
        else:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=health_data
            )
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Health check failed"
        )

@router.get(
    "/health/detailed",
    summary="Detailed health check",
    description="Detailed health check with all components.",
    tags=["Monitoring"],
    responses={
        200: {"description": "Detailed health check completed"},
        401: {"description": "Authentication required"}
    }
)
async def detailed_health_check(
    current_user = Depends(require_permissions(["monitoring:read"]))
):
    """Detailed health check"""
    try:
        return await HealthChecker.get_overall_health()
    except Exception as e:
        logger.error(f"Detailed health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Health check failed"
        )

@router.get(
    "/alerts",
    summary="Get active alerts",
    description="Get currently active alerts.",
    tags=["Monitoring"],
    responses={
        200: {"description": "Active alerts retrieved"},
        401: {"description": "Authentication required"}
    }
)
async def get_active_alerts(
    current_user = Depends(require_permissions(["monitoring:read"]))
):
    """Get active alerts"""
    try:
        return {
            "alerts": alert_manager.get_active_alerts(),
            "total": len(alert_manager.active_alerts),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get active alerts: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve alerts"
        )

@router.get(
    "/alerts/history",
    summary="Get alert history",
    description="Get historical alerts.",
    tags=["Monitoring"],
    responses={
        200: {"description": "Alert history retrieved"},
        401: {"description": "Authentication required"}
    }
)
async def get_alert_history(
    limit: int = 100,
    hours: int = 24,
    current_user = Depends(require_permissions(["monitoring:read"]))
):
    """Get alert history"""
    try:
        # Filter by time if specified
        if hours > 0:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            filtered_history = [
                alert for alert in alert_manager.alert_history
                if alert.timestamp > cutoff_time
            ]
        else:
            filtered_history = alert_manager.alert_history
        
        return {
            "alerts": alert_manager.get_alert_history(limit),
            "total": len(filtered_history),
            "hours": hours,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get alert history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve alert history"
        )

@router.post(
    "/alerts/{alert_id}/acknowledge",
    summary="Acknowledge alert",
    description="Acknowledge and dismiss an active alert.",
    tags=["Monitoring"],
    responses={
        200: {"description": "Alert acknowledged"},
        401: {"description": "Authentication required"},
        404: {"description": "Alert not found"}
    }
)
async def acknowledge_alert(
    alert_id: str,
    current_user = Depends(require_permissions(["monitoring:write"]))
):
    """Acknowledge an alert"""
    try:
        success = alert_manager.acknowledge_alert(alert_id)
        if success:
            return {"message": "Alert acknowledged", "alert_id": alert_id}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to acknowledge alert {alert_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to acknowledge alert"
        )

@router.get(
    "/status",
    summary="Get application status",
    description="Get comprehensive application status and statistics.",
    tags=["Monitoring"],
    responses={
        200: {"description": "Status retrieved successfully"},
        401: {"description": "Authentication required"}
    }
)
async def get_application_status(
    current_user = Depends(require_permissions(["monitoring:read"]))
):
    """Get application status"""
    try:
        # Get health data
        health_data = await HealthChecker.get_overall_health()
        
        # Get metrics summary
        uptime_seconds = metrics.get_uptime()
        
        # Get alert summary
        active_alerts = alert_manager.get_active_alerts()
        
        return {
            "status": health_data["status"],
            "uptime_seconds": uptime_seconds,
            "version": "1.0.0",
            "environment": "production",
            "checks": health_data["checks"],
            "alerts": {
                "active_count": len(active_alerts),
                "critical_count": len([a for a in active_alerts if a["severity"] == "critical"]),
                "warning_count": len([a for a in active_alerts if a["severity"] == "warning"])
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get application status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve status"
        )

@router.get(
    "/performance",
    summary="Get performance metrics",
    description="Get detailed performance metrics and statistics.",
    tags=["Monitoring"],
    responses={
        200: {"description": "Performance metrics retrieved"},
        401: {"description": "Authentication required"}
    }
)
async def get_performance_metrics(
    hours: int = 1,
    current_user = Depends(require_permissions(["monitoring:read"]))
):
    """Get performance metrics"""
    try:
        # This would typically pull from a time series database
        # For now, return current metrics
        
        health_data = await HealthChecker.get_overall_health()
        system = health_data["checks"].get("system", {})
        
        return {
            "time_range_hours": hours,
            "metrics": {
                "cpu_percent": system.get("cpu_percent", 0),
                "memory_percent": system.get("memory_percent", 0),
                "disk_percent": system.get("disk_percent", 0),
                "uptime_seconds": metrics.get_uptime()
            },
            "performance": {
                "avg_response_time": 2.5,  # Would come from metrics
                "requests_per_second": 10.0,  # Would come from metrics
                "error_rate": 0.05  # Would come from metrics
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get performance metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve performance metrics"
        )

@router.post(
    "/test-alert",
    summary="Test alert system",
    description="Trigger a test alert to verify alerting system.",
    tags=["Monitoring"],
    responses={
        200: {"description": "Test alert triggered"},
        401: {"description": "Authentication required"}
    }
)
async def test_alert(
    severity: str = "warning",
    current_user = Depends(require_permissions(["monitoring:write"]))
):
    """Trigger a test alert"""
    try:
        from app.monitoring.alerts import Alert, AlertSeverity
        
        test_alert = Alert(
            title="Test Alert",
            message="This is a test alert to verify the monitoring system.",
            severity=severity,
            level="medium",
            source="test",
            metadata={"triggered_by": current_user.id}
        )
        
        # Send notification
        await alert_manager._send_notifications(test_alert)
        
        return {"message": "Test alert triggered successfully", "alert_id": test_alert.id}
        
    except Exception as e:
        logger.error(f"Failed to trigger test alert: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to trigger test alert"
        )
