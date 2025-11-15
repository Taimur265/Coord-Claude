"""
Canonical data schemas for Project Coordinator Assistant.
All inputs and outputs must conform to these schemas.
"""

from typing import List, Optional, Dict, Any, Literal
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from enum import Enum


# ============================================================================
# ENUMS AND CONSTANTS
# ============================================================================

class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    BLOCKED = "blocked"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ReminderRepeat(str, Enum):
    NONE = "none"
    DAILY = "daily"
    WEEKLY = "weekly"
    CUSTOM = "custom"


# ============================================================================
# INPUT SCHEMAS
# ============================================================================

class Task(BaseModel):
    """Canonical task schema"""
    id: str
    title: str
    description: str = ""
    status: TaskStatus = TaskStatus.TODO
    due_date: Optional[str] = None  # ISO8601
    owner: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)

    @field_validator('due_date')
    @classmethod
    def validate_date(cls, v):
        if v is not None and v != "":
            try:
                datetime.fromisoformat(v.replace('Z', '+00:00'))
            except ValueError:
                raise ValueError(f"Invalid ISO8601 date format: {v}")
        return v


class ProjectMetadata(BaseModel):
    """Project metadata container"""
    id: str
    name: str
    timezone: str = "UTC"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CalendarEvent(BaseModel):
    """Calendar event representation"""
    id: Optional[str] = None
    title: str
    start: str  # ISO8601
    duration_minutes: int
    participants: List[str] = Field(default_factory=list)


class ProjectContext(BaseModel):
    """Context for project operations"""
    today: str  # YYYY-MM-DD
    calendar_events: List[CalendarEvent] = Field(default_factory=list)


class ProjectInput(BaseModel):
    """Primary input schema for project and tasks"""
    project: ProjectMetadata
    tasks: List[Task]
    context: ProjectContext


class MeetingMaterial(BaseModel):
    """Meeting pre-read material"""
    name: str
    url: str


class MeetingPreferences(BaseModel):
    """Meeting generation preferences"""
    timebox_defaults_minutes: int = 5
    max_items: int = 8


class MeetingRequest(BaseModel):
    """Meeting creation request schema"""
    id: Optional[str] = None
    title: str
    purpose: str
    date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    duration_minutes: int
    participants: List[str]
    owner: str
    proposed_items: List[str] = Field(default_factory=list)
    materials: List[MeetingMaterial] = Field(default_factory=list)
    timezone: str = "UTC"


class MeetingCreationRequest(BaseModel):
    """Complete meeting creation request"""
    meeting: MeetingRequest
    preferences: MeetingPreferences = Field(default_factory=MeetingPreferences)


class MeetingNotesInput(BaseModel):
    """Meeting notes/transcript ingestion"""
    meeting_id: str
    notes_text: str
    attachments: List[Dict[str, str]] = Field(default_factory=list)
    context: ProjectContext


# ============================================================================
# OUTPUT SCHEMAS
# ============================================================================

class Risk(BaseModel):
    """Risk item"""
    id: str
    title: str
    level: RiskLevel
    short_reason: Optional[str] = None
    reason: Optional[str] = None  # For detailed context


class UpcomingMeeting(BaseModel):
    """Upcoming meeting summary"""
    meeting_id: str
    title: str
    start: str  # ISO8601
    duration_minutes: int


class CoordinatorOverview(BaseModel):
    """Dashboard snapshot (Output Schema A)"""
    project_id: str
    date: str  # YYYY-MM-DD
    open_action_items_count: int
    overdue_items_count: int
    upcoming_meetings: List[UpcomingMeeting]
    top_3_risks: List[Risk]


class AgendaItem(BaseModel):
    """Single agenda item"""
    item_id: str
    title: str
    owner: str
    timebox_minutes: int
    notes: str = ""


class MeetingAgenda(BaseModel):
    """Meeting agenda (Output Schema B)"""
    meeting_id: str
    title: str
    date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    duration_minutes: int
    timezone: str
    agenda_items: List[AgendaItem]
    participants: List[str]
    pre_read: List[MeetingMaterial] = Field(default_factory=list)


class Decision(BaseModel):
    """Meeting decision"""
    id: str
    decision_text: str
    made_by: str


class ActionItem(BaseModel):
    """Action item (Output Schema D)"""
    id: str
    title: str
    description: str = ""
    owner: Optional[str] = None
    due_date: Optional[str] = None  # ISO8601
    status: TaskStatus = TaskStatus.TODO
    priority: Priority = Priority.MEDIUM
    origin: str  # meeting_id or "manual"
    tags: List[str] = Field(default_factory=list)


class Followup(BaseModel):
    """Meeting follow-up item"""
    id: str
    title: str
    owner: str
    due_date: Optional[str] = None  # ISO8601
    note: str = ""


class MeetingMinutes(BaseModel):
    """Meeting minutes (Output Schema C)"""
    meeting_id: str
    date: str  # YYYY-MM-DD
    attendees: List[str]
    summary: str = Field(..., max_length=1200)  # ~400 words
    decisions: List[Decision] = Field(default_factory=list)
    action_items: List[ActionItem] = Field(default_factory=list)
    followups: List[Followup] = Field(default_factory=list)
    transcript_excerpt: str = ""


class PendingActionItemSummary(BaseModel):
    """Summary of pending action item"""
    id: str
    title: str
    owner: Optional[str] = None
    due_date: Optional[str] = None


class Milestone(BaseModel):
    """Project milestone"""
    id: str
    title: str
    due_date: str  # ISO8601


class WeeklySummary(BaseModel):
    """Weekly status summary (Output Schema E)"""
    project_id: str
    week_start: str  # YYYY-MM-DD
    progress_bullets: List[str] = Field(max_length=3)
    top_pending_action_items: List[PendingActionItemSummary]
    top_risks: List[Risk]
    upcoming_milestones: List[Milestone]
    recommendations: List[str] = Field(max_length=5)


class Reminder(BaseModel):
    """Reminder for scheduler integration (Output Schema F)"""
    reminder_id: str
    target: str  # email or id
    message: str
    send_at: str  # ISO8601
    related_action_item: str
    repeat: ReminderRepeat = ReminderRepeat.NONE


# ============================================================================
# PRIORITIZATION SCHEMAS
# ============================================================================

class PrioritizedActionItem(ActionItem):
    """Action item with priority score"""
    score: int = 0
    priority_reason: str = ""


# ============================================================================
# ERROR SCHEMAS
# ============================================================================

class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    message: str


class WarningResponse(BaseModel):
    """Warning with AI assumption"""
    warning: str
    ai_assumption: str


# ============================================================================
# AUDIT SCHEMAS
# ============================================================================

class AuditLogEntry(BaseModel):
    """Audit trail entry"""
    trace_id: str
    timestamp: str  # ISO8601
    function_name: str
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    ai_assumption: Optional[str] = None
