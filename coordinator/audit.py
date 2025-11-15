"""
Audit logging for Project Coordinator Assistant.
Maintains traceable record of all operations.
"""

import os
import json
from typing import Dict, Any, Optional, List
from coordinator.schemas import AuditLogEntry
from coordinator.utils import generate_trace_id, now_iso, save_json, load_json


class AuditLogger:
    """Manages audit trail for all coordinator operations"""

    def __init__(self, log_dir: str = "./data/audit"):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        self.current_log_file = os.path.join(log_dir, "audit.jsonl")

    def log_operation(
        self,
        function_name: str,
        input_data: Dict[str, Any],
        output_data: Dict[str, Any],
        ai_assumption: Optional[str] = None,
        trace_id: Optional[str] = None
    ) -> str:
        """
        Log a coordinator operation to audit trail.

        Args:
            function_name: Name of function executed
            input_data: Input parameters (sanitized)
            output_data: Output result (sanitized)
            ai_assumption: Optional AI assumption note
            trace_id: Optional existing trace ID

        Returns:
            trace_id for this operation
        """
        if trace_id is None:
            trace_id = generate_trace_id()

        entry = AuditLogEntry(
            trace_id=trace_id,
            timestamp=now_iso(),
            function_name=function_name,
            input_data=self._sanitize(input_data),
            output_data=self._sanitize(output_data),
            ai_assumption=ai_assumption
        )

        # Append to JSONL file
        with open(self.current_log_file, 'a', encoding='utf-8') as f:
            f.write(entry.model_dump_json() + '\n')

        return trace_id

    def get_logs(
        self,
        function_name: Optional[str] = None,
        limit: int = 100
    ) -> List[AuditLogEntry]:
        """
        Retrieve audit logs with optional filtering.

        Args:
            function_name: Filter by function name
            limit: Maximum entries to return

        Returns:
            List of AuditLogEntry objects
        """
        if not os.path.exists(self.current_log_file):
            return []

        entries = []
        with open(self.current_log_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    entry_data = json.loads(line)
                    entry = AuditLogEntry(**entry_data)

                    if function_name is None or entry.function_name == function_name:
                        entries.append(entry)

                    if len(entries) >= limit:
                        break

        # Return most recent first
        return list(reversed(entries))

    def get_by_trace_id(self, trace_id: str) -> Optional[AuditLogEntry]:
        """Get audit log entry by trace ID"""
        if not os.path.exists(self.current_log_file):
            return None

        with open(self.current_log_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    entry_data = json.loads(line)
                    if entry_data.get("trace_id") == trace_id:
                        return AuditLogEntry(**entry_data)

        return None

    def _sanitize(self, data: Any, max_str_length: int = 1000) -> Any:
        """Sanitize data for logging (truncate long strings)"""
        if isinstance(data, str):
            if len(data) > max_str_length:
                return data[:max_str_length] + "... [truncated]"
            return data
        elif isinstance(data, dict):
            return {k: self._sanitize(v, max_str_length) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._sanitize(item, max_str_length) for item in data]
        else:
            return data


# Global audit logger instance
_audit_logger = None


def get_audit_logger(log_dir: str = "./data/audit") -> AuditLogger:
    """Get or create global audit logger instance"""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger(log_dir)
    return _audit_logger
