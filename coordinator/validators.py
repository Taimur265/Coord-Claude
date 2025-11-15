"""
Input validators and normalization functions.
Ensures all data conforms to canonical schemas.
"""

from typing import List, Dict, Any, Optional, Tuple
from coordinator.schemas import (
    Task, TaskStatus, ActionItem, Priority,
    ErrorResponse, WarningResponse
)
from coordinator.utils import (
    generate_id, parse_date, validate_required_fields,
    sanitize_text, Logger
)


logger = Logger()


def validate_task(task_data: Dict[str, Any]) -> Tuple[Optional[Task], Optional[str]]:
    """
    Validate and normalize a single task.

    Returns:
        (Task object, error_message) - one will be None
    """
    try:
        # Ensure required fields
        if 'id' not in task_data or not task_data['id']:
            task_data['id'] = generate_id("task_")

        if 'title' not in task_data or not task_data['title']:
            return None, "Task missing required field 'title'"

        # Normalize status
        if 'status' in task_data:
            status_str = task_data['status'].lower()
            if status_str not in [s.value for s in TaskStatus]:
                logger.warning(f"Invalid status '{status_str}', defaulting to 'todo'")
                task_data['status'] = TaskStatus.TODO

        # Validate date format if present
        if 'due_date' in task_data and task_data['due_date']:
            try:
                parse_date(task_data['due_date'])
            except Exception as e:
                return None, f"Invalid date format in 'due_date': {task_data['due_date']}"

        # Create Task object (pydantic will validate)
        task = Task(**task_data)
        return task, None

    except Exception as e:
        return None, f"Task validation error: {str(e)}"


def validate_tasks_batch(
    tasks_data: List[Dict[str, Any]]
) -> Tuple[List[Task], List[str], List[str]]:
    """
    Validate batch of tasks.

    Returns:
        (valid_tasks, errors, warnings)
    """
    valid_tasks = []
    errors = []
    warnings = []

    for idx, task_data in enumerate(tasks_data):
        task, error = validate_task(task_data)
        if error:
            errors.append(f"Task {idx}: {error}")
        else:
            valid_tasks.append(task)

            # Check for unclear fields (warnings)
            if not task.owner and task.due_date:
                warnings.append(
                    f"Task '{task.id}' has due date but no owner assigned"
                )

    return valid_tasks, errors, warnings


def normalize_action_item(
    action_data: Dict[str, Any],
    origin: str = "manual"
) -> Tuple[Optional[ActionItem], Optional[str]]:
    """
    Normalize action item data to canonical schema.

    Returns:
        (ActionItem object, error_message) - one will be None
    """
    try:
        # Ensure ID
        if 'id' not in action_data or not action_data['id']:
            action_data['id'] = generate_id("ai_")

        # Ensure title
        if 'title' not in action_data or not action_data['title']:
            return None, "Action item missing required field 'title'"

        # Set origin
        action_data['origin'] = action_data.get('origin', origin)

        # Normalize priority
        if 'priority' in action_data:
            priority_str = action_data['priority'].lower()
            if priority_str not in [p.value for p in Priority]:
                action_data['priority'] = Priority.MEDIUM

        # Validate date
        if 'due_date' in action_data and action_data['due_date']:
            try:
                parse_date(action_data['due_date'])
            except Exception:
                return None, f"Invalid date format in 'due_date': {action_data['due_date']}"

        action_item = ActionItem(**action_data)
        return action_item, None

    except Exception as e:
        return None, f"Action item validation error: {str(e)}"


def detect_unclear_fields(tasks: List[Task]) -> List[str]:
    """
    Detect tasks with missing critical information.

    Returns:
        List of field warnings
    """
    unclear = []

    for task in tasks:
        if not task.title or len(task.title.strip()) < 3:
            unclear.append(f"Task {task.id}: title is too short or missing")

        if task.due_date and not task.owner:
            unclear.append(f"Task {task.id}: has due date '{task.due_date}' but no owner")

        if task.status == TaskStatus.BLOCKED and not task.description:
            unclear.append(f"Task {task.id}: blocked status but no description of blocker")

    return unclear


def validate_meeting_request(meeting_data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Validate meeting request data.

    Returns:
        (is_valid, error_message)
    """
    required = ['title', 'purpose', 'date', 'start_time', 'duration_minutes', 'participants', 'owner']
    missing = validate_required_fields(meeting_data, required, "meeting request")

    if missing:
        return False, f"Missing required fields in meeting request: {', '.join(missing)}"

    # Validate date format
    try:
        date_str = meeting_data['date']
        # Check YYYY-MM-DD format
        parts = date_str.split('-')
        if len(parts) != 3:
            return False, f"Invalid date format '{date_str}'. Expected YYYY-MM-DD"
    except Exception as e:
        return False, f"Invalid date: {str(e)}"

    # Validate time format
    try:
        time_str = meeting_data['start_time']
        parts = time_str.split(':')
        if len(parts) != 2:
            return False, f"Invalid time format '{time_str}'. Expected HH:MM"
        hour, minute = int(parts[0]), int(parts[1])
        if not (0 <= hour < 24 and 0 <= minute < 60):
            return False, f"Invalid time values in '{time_str}'"
    except Exception as e:
        return False, f"Invalid start time: {str(e)}"

    # Validate duration
    if meeting_data['duration_minutes'] <= 0:
        return False, "Duration must be positive"

    # Validate participants
    if not isinstance(meeting_data['participants'], list) or len(meeting_data['participants']) == 0:
        return False, "Participants must be a non-empty list"

    return True, None


def create_error_response(error_type: str, message: str) -> Dict[str, Any]:
    """Create standardized error response"""
    return ErrorResponse(error=error_type, message=message).model_dump()


def create_warning_response(warning_type: str, assumption: str) -> Dict[str, Any]:
    """Create standardized warning response"""
    return WarningResponse(warning=warning_type, ai_assumption=assumption).model_dump()
