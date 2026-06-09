# app/monitoring/metrics.py

import time
import psutil
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Request, Response
from app.core.logging import logger

# Request metrics
REQUEST_COUNT = Counter(
    'cortextrace_requests_total',
    'Total number of requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'cortextrace_request_duration_seconds',
    'Request duration in seconds',
    ['method', 'endpoint']
)

# Application metrics
ACTIVE_CONNECTIONS = Gauge(
    'cortextrace_active_connections',
    'Number of active connections'
)

TRACE_EVENTS_TOTAL = Counter(
    'cortextrace_trace_events_total',
    'Total number of trace events processed',
    ['status', 'type']
)

REPLAY_EXECUTIONS_TOTAL = Counter(
    'cortextrace_replay_executions_total',
    'Total number of replay executions',
    ['mode', 'status']
)

# System metrics
CPU_USAGE = Gauge('cortextrace_cpu_usage_percent', 'CPU usage percentage')
MEMORY_USAGE = Gauge('cortextrace_memory_usage_bytes', 'Memory usage in bytes')
DISK_USAGE = Gauge('cortextrace_disk_usage_bytes', 'Disk usage in bytes')

# Database metrics
DATABASE_CONNECTIONS = Gauge('cortextrace_database_connections', 'Active database connections')
DATABASE_QUERY_DURATION = Histogram(
    'cortextrace_database_query_duration_seconds',
    'Database query duration in seconds'
)

# Cache metrics
CACHE_HITS = Counter('cortextrace_cache_hits_total', 'Total cache hits')
CACHE_MISSES = Counter('cortextrace_cache_misses_total', 'Total cache misses')

class MetricsCollector:
    """Collects and manages application metrics"""
    
    def __init__(self):
        self.start_time = time.time()
    
    def record_request(self, method: str, endpoint: str, status_code: int, duration: float):
        """Record request metrics"""
        REQUEST_COUNT.labels(
            method=method,
            endpoint=endpoint,
            status=str(status_code)
        ).inc()
        
        REQUEST_DURATION.labels(
            method=method,
            endpoint=endpoint
        ).observe(duration)
    
    def record_trace_event(self, status: str, event_type: str):
        """Record trace event metrics"""
        TRACE_EVENTS_TOTAL.labels(
            status=status,
            type=event_type
        ).inc()
    
    def record_replay_execution(self, mode: str, status: str):
        """Record replay execution metrics"""
        REPLAY_EXECUTIONS_TOTAL.labels(
            mode=mode,
            status=status
        ).inc()
    
    def record_cache_hit(self):
        """Record cache hit"""
        CACHE_HITS.inc()
    
    def record_cache_miss(self):
        """Record cache miss"""
        CACHE_MISSES.inc()
    
    def update_system_metrics(self):
        """Update system resource metrics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            CPU_USAGE.set(cpu_percent)
            
            # Memory usage
            memory = psutil.virtual_memory()
            MEMORY_USAGE.set(memory.used)
            
            # Disk usage
            disk = psutil.disk_usage('/')
            DISK_USAGE.set(disk.used)
            
        except Exception as e:
            logger.error(f"Failed to update system metrics: {str(e)}")
    
    def update_database_metrics(self, connection_count: int):
        """Update database metrics"""
        DATABASE_CONNECTIONS.set(connection_count)
    
    def get_uptime(self) -> float:
        """Get application uptime in seconds"""
        return time.time() - self.start_time

# Global metrics collector
metrics = MetricsCollector()

async def metrics_middleware(request: Request, call_next):
    """Middleware to collect request metrics"""
    start_time = time.time()
    
    try:
        response = await call_next(request)
        
        # Record metrics
        duration = time.time() - start_time
        metrics.record_request(
            method=request.method,
            endpoint=request.url.path,
            status_code=response.status_code,
            duration=duration
        )
        
        # Update system metrics periodically
        if int(time.time()) % 10 == 0:  # Every 10 seconds
            metrics.update_system_metrics()
        
        return response
        
    except Exception as e:
        # Record error metrics
        duration = time.time() - start_time
        metrics.record_request(
            method=request.method,
            endpoint=request.url.path,
            status_code=500,
            duration=duration
        )
        raise

class HealthChecker:
    """Health checking utilities"""
    
    @staticmethod
    async def check_database() -> dict:
        """Check database health"""
        try:
            from app.db.production import get_database_health
            return await get_database_health()
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    @staticmethod
    async def check_cache() -> dict:
        """Check cache health"""
        try:
            from app.core.cache import cache
            if cache.enabled:
                stats = await cache.get_stats()
                return {
                    "status": "healthy",
                    "type": stats.get("type", "unknown"),
                    "keys": stats.get("keys", 0)
                }
            else:
                return {
                    "status": "disabled",
                    "message": "Cache is disabled"
                }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    @staticmethod
    async def check_system() -> dict:
        """Check system resources"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                "status": "healthy",
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "disk_percent": (disk.used / disk.total) * 100,
                "uptime_seconds": metrics.get_uptime()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    @staticmethod
    async def check_application() -> dict:
        """Check application health"""
        try:
            # Check if application is responsive
            return {
                "status": "healthy",
                "version": "1.0.0",
                "uptime_seconds": metrics.get_uptime()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    @staticmethod
    async def get_overall_health() -> dict:
        """Get overall health status"""
        checks = {
            "application": await HealthChecker.check_application(),
            "database": await HealthChecker.check_database(),
            "cache": await HealthChecker.check_cache(),
            "system": await HealthChecker.check_system()
        }
        
        # Determine overall status
        overall_status = "healthy"
        unhealthy_services = []
        
        for service, health in checks.items():
            if health.get("status") == "unhealthy":
                overall_status = "unhealthy"
                unhealthy_services.append(service)
            elif health.get("status") == "degraded":
                if overall_status == "healthy":
                    overall_status = "degraded"
                unhealthy_services.append(service)
        
        return {
            "status": overall_status,
            "checks": checks,
            "unhealthy_services": unhealthy_services,
            "timestamp": time.time()
        }
