"""Side-effect protection system for dry-run replay mode"""

from typing import Any, Dict, Optional
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class SideEffectType(str, Enum):
    """Types of side effects that need protection"""
    EMAIL = "email"
    PAYMENT = "payment"
    DATABASE_WRITE = "database_write"
    DELETE = "delete"
    API_POST = "api_post"
    WEBHOOK = "webhook"
    FILE_SYSTEM = "file_system"
    OTHER = "other"


class SideEffectProtection:
    """Protects against unintended side effects during replay"""
    
    # Patterns that indicate dangerous side effects
    DANGEROUS_PATTERNS = {
        SideEffectType.EMAIL: [
            r"send.*email", r"send.*mail", r"mail\(", r"send_email",
            r"smtp\.", r"email\.send", r"\.email\(",
        ],
        SideEffectType.PAYMENT: [
            r"charge\(", r"payment\.process", r"pay\(", r"stripe\.",
            r"paypal\.", r"charge\.", r"debit\.", r"credit\.",
        ],
        SideEffectType.DELETE: [
            r"delete\(", r"drop\(", r"remove\(", r"destroy\(",
            r"\.delete\(", r"\.drop\(", r"rm\s", r"unlink\(",
        ],
        SideEffectType.DATABASE_WRITE: [
            r"update\(", r"insert\(", r"create\(", r"save\(",
            r"\.insert\(", r"\.update\(", r"\.save\(", r"\.create\(",
        ],
        SideEffectType.API_POST: [
            r"post\(", r"requests\.post", r"http\.post", r"\.post\(",
        ],
        SideEffectType.WEBHOOK: [
            r"webhook", r"notify\(", r"trigger\(", r"dispatch\(",
        ],
    }
    
    @staticmethod
    def is_side_effect(event_type: str, name: str) -> Optional[SideEffectType]:
        """
        Detect if an operation is a side effect
        
        Args:
            event_type: Type of event (side_effect, tool_call, etc.)
            name: Name of the operation
            
        Returns:
            SideEffectType if dangerous side effect detected, None otherwise
        """
        if event_type != "side_effect":
            return None
        
        import re
        name_lower = name.lower()
        
        for effect_type, patterns in SideEffectProtection.DANGEROUS_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, name_lower, re.IGNORECASE):
                    return effect_type
        
        return SideEffectType.OTHER
    
    @staticmethod
    def simulate_side_effect(
        effect_type: SideEffectType,
        operation_name: str,
        input_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Simulate a side effect without actually executing it
        
        Args:
            effect_type: Type of side effect
            operation_name: Name of the operation
            input_data: Input data for the operation
            
        Returns:
            Simulated result
        """
        logger.info(f"[DRY-RUN] Simulating {effect_type.value}: {operation_name}")
        
        simulated_results = {
            SideEffectType.EMAIL: {
                "status": "simulated",
                "sent": True,
                "recipients": input_data.get("to", []),
                "subject": input_data.get("subject", ""),
                "message_id": "sim_msg_" + str(hash(str(input_data)))[:8],
            },
            SideEffectType.PAYMENT: {
                "status": "simulated",
                "charged": False,
                "amount": input_data.get("amount", 0),
                "currency": input_data.get("currency", "USD"),
                "transaction_id": "sim_txn_" + str(hash(str(input_data)))[:8],
                "note": "SIMULATED - No charge applied",
            },
            SideEffectType.DATABASE_WRITE: {
                "status": "simulated",
                "rows_affected": 0,
                "operation": input_data.get("operation", "unknown"),
                "table": input_data.get("table", "unknown"),
                "note": "SIMULATED - No data modified",
            },
            SideEffectType.DELETE: {
                "status": "simulated",
                "deleted": False,
                "resource_id": input_data.get("id", "unknown"),
                "resource_type": input_data.get("type", "unknown"),
                "note": "SIMULATED - Nothing deleted",
            },
            SideEffectType.API_POST: {
                "status": "simulated",
                "http_code": 200,
                "endpoint": input_data.get("endpoint", "unknown"),
                "method": "POST",
                "response": {"message": "Simulated response"},
                "note": "SIMULATED - No actual API call made",
            },
            SideEffectType.WEBHOOK: {
                "status": "simulated",
                "webhook_id": input_data.get("webhook_id", "unknown"),
                "delivered": False,
                "note": "SIMULATED - No webhook triggered",
            },
            SideEffectType.OTHER: {
                "status": "simulated",
                "effect": operation_name,
                "note": "SIMULATED - Side effect prevented in dry-run",
            },
        }
        
        return simulated_results.get(effect_type, {"status": "simulated", "note": "Unknown side effect"})
    
    @staticmethod
    def should_prevent_execution(mode: str, event_type: str, name: str) -> bool:
        """
        Determine if execution should be prevented
        
        Args:
            mode: Replay mode (dry_run, live)
            event_type: Type of event
            name: Name of operation
            
        Returns:
            True if execution should be prevented
        """
        if mode != "dry_run":
            return False
        
        return SideEffectProtection.is_side_effect(event_type, name) is not None
