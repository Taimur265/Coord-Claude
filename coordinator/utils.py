"""
Utility functions for Project Coordinator Assistant.
Includes validators, date helpers, and common operations.
"""

import uuid
import json
import csv
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from dateutil import parser as date_parser
import pytz


def generate_id(prefix: str = "") -> str:
    """Generate unique ID with optional prefix"""
    unique = str(uuid.uuid4())[:8]
    return f"{prefix}{unique}" if prefix else unique


def generate_trace_id() -> str:
    """Generate trace ID for audit logging"""
    return f"trace_{uuid.uuid4().hex}"


def now_iso(timezone: str = "UTC") -> str:
    """Get current timestamp in ISO8601 format"""
    tz = pytz.timezone(timezone)
    return datetime.now(tz).isoformat()


def today_date(timezone: str = "UTC") -> str:
    """Get today's date in YYYY-MM-DD format"""
    tz = pytz.timezone(timezone)
    return datetime.now(tz).strftime("%Y-%m-%d")


def parse_date(date_str: str) -> datetime:
    """Parse ISO8601 or common date formats to datetime"""
    if not date_str:
        raise ValueError("Empty date string")
    try:
        return date_parser.isoparse(date_str)
    except:
        # Fallback to flexible parser
        return date_parser.parse(date_str)


def is_overdue(due_date_str: Optional[str], today_str: str) -> bool:
    """Check if due date is overdue compared to today"""
    if not due_date_str:
        return False
    try:
        due = parse_date(due_date_str).date()
        today = parse_date(today_str).date()
        return due < today
    except:
        return False


def days_until(target_date_str: str, from_date_str: str) -> int:
    """Calculate days between two dates (negative if past)"""
    try:
        target = parse_date(target_date_str).date()
        from_date = parse_date(from_date_str).date()
        return (target - from_date).days
    except:
        return 999  # Far future for invalid dates


def compute_reminder_time(
    due_date_str: str,
    offset_spec: str,
    timezone: str = "UTC"
) -> Tuple[str, Optional[str]]:
    """
    Compute absolute reminder time from relative offset.

    Args:
        due_date_str: ISO8601 due date
        offset_spec: e.g., "2 days before", "1 hour before", "at due"
        timezone: Target timezone

    Returns:
        (ISO8601 send_at, error_message or None)
    """
    try:
        due_dt = parse_date(due_date_str)
        offset_spec = offset_spec.lower().strip()

        if "at due" in offset_spec or offset_spec == "due":
            send_at = due_dt
        elif "before" in offset_spec:
            parts = offset_spec.split()
            if len(parts) >= 2:
                amount = int(parts[0])
                unit = parts[1]

                if "day" in unit:
                    send_at = due_dt - timedelta(days=amount)
                elif "hour" in unit:
                    send_at = due_dt - timedelta(hours=amount)
                elif "week" in unit:
                    send_at = due_dt - timedelta(weeks=amount)
                else:
                    return "", f"Unknown time unit: {unit}"
            else:
                return "", f"Invalid offset format: {offset_spec}"
        else:
            return "", f"Unsupported offset specification: {offset_spec}"

        # Convert to target timezone
        tz = pytz.timezone(timezone)
        if send_at.tzinfo is None:
            send_at = tz.localize(send_at)
        else:
            send_at = send_at.astimezone(tz)

        return send_at.isoformat(), None

    except Exception as e:
        return "", f"Error computing reminder time: {str(e)}"


def validate_required_fields(
    data: Dict[str, Any],
    required_fields: List[str],
    context: str = ""
) -> List[str]:
    """
    Validate required fields are present and non-empty.

    Returns:
        List of missing/empty field names
    """
    missing = []
    for field in required_fields:
        if field not in data or data[field] is None or data[field] == "":
            missing.append(field)
    return missing


def sanitize_text(text: str, max_length: Optional[int] = None) -> str:
    """Sanitize and truncate text"""
    text = text.strip()
    if max_length and len(text) > max_length:
        text = text[:max_length-3] + "..."
    return text


def ingest_csv_to_dict(
    csv_path: str,
    field_mapping: Optional[Dict[str, str]] = None
) -> List[Dict[str, Any]]:
    """
    Ingest CSV file and convert to list of dictionaries.

    Args:
        csv_path: Path to CSV file
        field_mapping: Optional mapping of CSV headers to canonical fields
                      e.g., {"Task Name": "title", "Due": "due_date"}

    Returns:
        List of dictionaries with mapped field names
    """
    results = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if field_mapping:
                mapped_row = {}
                for csv_field, canonical_field in field_mapping.items():
                    if csv_field in row:
                        mapped_row[canonical_field] = row[csv_field]
                results.append(mapped_row)
            else:
                results.append(dict(row))
    return results


def load_json(file_path: str) -> Dict[str, Any]:
    """Load JSON file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_json(data: Any, file_path: str, indent: int = 2) -> None:
    """Save data to JSON file"""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)


def words_count(text: str) -> int:
    """Estimate word count"""
    return len(text.split())


def truncate_to_words(text: str, max_words: int) -> str:
    """Truncate text to maximum word count"""
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]) + "..."


class Logger:
    """Simple logger for coordinator operations"""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.entries: List[Dict[str, Any]] = []

    def log(self, level: str, message: str, **kwargs):
        """Log a message with optional context"""
        if self.enabled:
            entry = {
                "timestamp": now_iso(),
                "level": level,
                "message": message,
                **kwargs
            }
            self.entries.append(entry)
            print(f"[{level}] {message}")

    def info(self, message: str, **kwargs):
        self.log("INFO", message, **kwargs)

    def warning(self, message: str, **kwargs):
        self.log("WARNING", message, **kwargs)

    def error(self, message: str, **kwargs):
        self.log("ERROR", message, **kwargs)

    def get_logs(self) -> List[Dict[str, Any]]:
        """Retrieve all log entries"""
        return self.entries
