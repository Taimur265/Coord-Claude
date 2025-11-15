# API Reference

Complete reference for all Project Coordinator Assistant functions.

---

## Table of Contents

1. [ingest_tasks](#1-ingest_tasks)
2. [generate_meeting_agenda](#2-generate_meeting_agenda)
3. [generate_meeting_minutes](#3-generate_meeting_minutes)
4. [track_action_items](#4-track_action_items)
5. [prioritize_followups](#5-prioritize_followups)
6. [generate_weekly_summary](#6-generate_weekly_summary)
7. [create_reminder](#7-create_reminder)

---

## 1. ingest_tasks

Normalize and validate tasks, detect unclear fields.

### Signature
```python
def ingest_tasks(
    tasks_data: List[Dict[str, Any]],
    project_id: str = "default",
    timezone: str = "UTC"
) -> Dict[str, Any]
```

### Parameters
- `tasks_data` (List[Dict]): Array of task dictionaries
- `project_id` (str, optional): Project identifier. Default: "default"
- `timezone` (str, optional): Project timezone. Default: "UTC"

### Input Schema
```json
{
  "tasks": [
    {
      "id": "task_001",              // Optional (auto-generated if missing)
      "title": "string",             // Required
      "description": "string",       // Optional
      "status": "todo|in_progress|done|blocked",  // Optional, default: "todo"
      "due_date": "ISO8601",         // Optional
      "owner": "string",             // Optional
      "dependencies": ["task_id"],   // Optional
      "tags": ["string"]             // Optional
    }
  ]
}
```

### Output Schema
```json
{
  "tasks": [/* normalized Task objects */],
  "errors": ["error message 1", "error message 2"],
  "warnings": ["warning 1"],
  "ai_unclear_fields": [
    "Task task_001: has due date '2025-11-20' but no owner"
  ],
  "trace_id": "trace_abc123",
  "timestamp": "2025-11-15T12:00:00Z"
}
```

### CLI Usage
```bash
python coordinator_cli.py ingest-tasks \
  --input data/tasks.json \
  --project-id proj_001 \
  --output output/validated_tasks.json
```

### Example
```python
from coordinator.core import ingest_tasks

tasks = [
    {"title": "Review documentation", "due_date": "2025-11-20T17:00:00Z"},
    {"title": "Update test suite", "owner": "bob@example.com"}
]

result = ingest_tasks(tasks, project_id="proj_001", timezone="America/New_York")

print(f"Valid tasks: {len(result['tasks'])}")
print(f"Warnings: {result['warnings']}")
```

---

## 2. generate_meeting_agenda

Generate structured meeting agenda with timeboxed items.

### Signature
```python
def generate_meeting_agenda(
    meeting_request: Dict[str, Any],
    preferences: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]
```

### Parameters
- `meeting_request` (Dict): Meeting details (title, purpose, participants, etc.)
- `preferences` (Dict, optional): Generation preferences (timebox_defaults_minutes, max_items)

### Input Schema
```json
{
  "meeting": {
    "id": "meet_001",              // Optional
    "title": "string",             // Required
    "purpose": "string",           // Required
    "date": "YYYY-MM-DD",          // Required
    "start_time": "HH:MM",         // Required
    "duration_minutes": 45,        // Required
    "participants": ["alice", "bob"],  // Required
    "owner": "alice",              // Required
    "proposed_items": ["Item 1", "Item 2"],  // Optional
    "materials": [                 // Optional
      {"name": "Doc", "url": "https://..."}
    ],
    "timezone": "UTC"              // Optional
  },
  "preferences": {
    "timebox_defaults_minutes": 5,
    "max_items": 8
  }
}
```

### Output Schema
```json
{
  "meeting_id": "meet_001",
  "title": "Weekly Sync",
  "date": "2025-11-20",
  "start_time": "09:00",
  "duration_minutes": 45,
  "timezone": "UTC",
  "agenda_items": [
    {
      "item_id": "agenda_xyz",
      "title": "Check-in / Updates",
      "owner": "alice",
      "timebox_minutes": 5,
      "notes": "Quick round-robin updates"
    }
  ],
  "participants": ["alice", "bob"],
  "pre_read": [{"name": "Sprint Board", "url": "https://..."}]
}
```

### CLI Usage
```bash
python coordinator_cli.py meeting-agenda \
  --input data/meeting_request.json \
  --output output/agenda.json
```

### Rules
- Always includes "Check-in / Updates" (5 min) at start
- Always includes "Action Items & Next Steps" (5 min) at end
- Proposed items limited to `max_items - 2`
- Owners assigned round-robin from participants
- Default timebox: `timebox_defaults_minutes` (default: 5)

---

## 3. generate_meeting_minutes

Extract meeting minutes, decisions, and action items from notes/transcript.

### Signature
```python
def generate_meeting_minutes(
    meeting_id: str,
    notes_text: str,
    context: Dict[str, Any],
    attendees: Optional[List[str]] = None
) -> Dict[str, Any]
```

### Parameters
- `meeting_id` (str): Meeting identifier
- `notes_text` (str): Raw notes or transcript text
- `context` (Dict): Context with 'today' date
- `attendees` (List[str], optional): List of attendees (extracted if not provided)

### Input Schema
```json
{
  "meeting_id": "meet_001",
  "notes_text": "Meeting notes here...\nDecision: Chose option A\nAlice will send report by Nov 20",
  "attachments": [],
  "context": {"today": "2025-11-15"}
}
```

### Output Schema
```json
{
  "meeting_id": "meet_001",
  "date": "2025-11-15",
  "attendees": ["alice", "bob"],
  "summary": "Meeting summary text (max 400 words)...",
  "decisions": [
    {
      "id": "dec_xyz",
      "decision_text": "Chose option A for deployment",
      "made_by": "team"
    }
  ],
  "action_items": [
    {
      "id": "ai_xyz",
      "title": "Send report",
      "owner": "alice",
      "due_date": "2025-11-20T17:00:00Z",
      "status": "todo",
      "priority": "medium",
      "origin": "meet_001"
    }
  ],
  "followups": [],
  "transcript_excerpt": "First 500 chars of notes...",
  "ai_assumption": "Attendees list not provided; extracted from notes where possible"
}
```

### CLI Usage
```bash
python coordinator_cli.py meeting-minutes \
  --meeting-id meet_001 \
  --notes data/meeting_notes.txt \
  --attendees alice bob carol \
  --output output/minutes.json
```

### Extraction Patterns (MVP Version)
**Note:** This is a simplified parser. Production version should use LLM (Claude API).

- **Decisions:** Lines containing "Decision:", "Decided:"
- **Action items:** Patterns like "X will Y by Z"
- **Owners:** Extracted from "NAME will TASK" patterns
- **Due dates:** Extracted from "by DATE" patterns

---

## 4. track_action_items

Track action items, detect overdue, apply status updates.

### Signature
```python
def track_action_items(
    action_items: List[Dict[str, Any]],
    updates: Optional[List[Dict[str, Any]]] = None,
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]
```

### Parameters
- `action_items` (List[Dict]): Array of action item dictionaries
- `updates` (List[Dict], optional): Status updates to apply
- `context` (Dict, optional): Context with 'today' date

### Input Schema
```json
{
  "action_items": [/* ActionItem schema objects */],
  "updates": [
    {"id": "ai_001", "status": "done"},
    {"id": "ai_002", "owner": "bob@example.com"}
  ],
  "context": {"today": "2025-11-15"}
}
```

### Output Schema
```json
{
  "action_items": [/* Updated ActionItem objects */],
  "summary": {
    "total": 10,
    "open": 7,
    "overdue": 2,
    "completed": 2,
    "blocked": 1
  },
  "trace_id": "trace_xyz",
  "timestamp": "2025-11-15T12:00:00Z"
}
```

### CLI Usage
```bash
# Track without updates
python coordinator_cli.py track-actions \
  --input data/action_items.json

# Track with updates
python coordinator_cli.py track-actions \
  --input data/action_items.json \
  --updates data/updates.json
```

### Overdue Logic
Item is overdue if:
- `status` is "todo" or "in_progress" AND
- `due_date < today`

---

## 5. prioritize_followups

Score and prioritize action items by urgency.

### Signature
```python
def prioritize_followups(
    action_items: List[Dict[str, Any]],
    context: Dict[str, Any]
) -> Dict[str, Any]
```

### Parameters
- `action_items` (List[Dict]): Array of action item dictionaries
- `context` (Dict): Context with 'today' date

### Scoring Rules
| Condition | Points |
|-----------|--------|
| Overdue (due < today) | +30 |
| Due within 48 hours | +25 |
| Priority = "high" | +20 |
| Status = "blocked" | +15 |
| Status = "in_progress" | +10 |
| Owner missing | -10 |

### Output Schema
```json
{
  "prioritized_action_items": [
    {
      "id": "ai_001",
      "title": "Critical task",
      "score": 55,
      "priority_reason": "Score 55: overdue, high priority, in progress",
      /* ... other ActionItem fields ... */
    }
  ],
  "trace_id": "trace_xyz"
}
```

Items sorted by score descending (highest priority first).

### CLI Usage
```bash
python coordinator_cli.py prioritize \
  --input data/action_items.json \
  --output output/prioritized.json
```

---

## 6. generate_weekly_summary

Generate weekly status summary for stakeholders.

### Signature
```python
def generate_weekly_summary(
    project_id: str,
    week_start: str,
    tasks: List[Dict[str, Any]],
    action_items: List[Dict[str, Any]],
    meetings: Optional[List[Dict[str, Any]]] = None,
    milestones: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]
```

### Parameters
- `project_id` (str): Project identifier
- `week_start` (str): Week start date (YYYY-MM-DD)
- `tasks` (List[Dict]): Array of tasks
- `action_items` (List[Dict]): Array of action items
- `meetings` (List[Dict], optional): Meetings this week
- `milestones` (List[Dict], optional): Upcoming milestones

### Output Schema
```json
{
  "project_id": "proj_001",
  "week_start": "2025-11-15",
  "progress_bullets": [
    "✓ Completed wireframe designs",
    "✓ Set up CI/CD pipeline",
    "✓ Onboarded 2 new team members"
  ],
  "top_pending_action_items": [
    {
      "id": "ai_001",
      "title": "Get stakeholder approval",
      "owner": "alice",
      "due_date": "2025-11-20T17:00:00Z"
    }
  ],
  "top_risks": [
    {
      "id": "risk_xyz",
      "title": "Blocked: Color scheme approval",
      "level": "high",
      "reason": "Action item ai_003 is blocked"
    }
  ],
  "upcoming_milestones": [
    {
      "id": "ms_001",
      "title": "Beta launch",
      "due_date": "2025-12-01T00:00:00Z"
    }
  ],
  "recommendations": [
    "Review and reassign 3 overdue action items",
    "Unblock 1 blocked task immediately"
  ]
}
```

### Constraints
- `progress_bullets`: Max 3
- `top_risks`: Exactly 3 (padded with "No risks" if needed)
- `recommendations`: Max 5

### CLI Usage
```bash
python coordinator_cli.py weekly-summary \
  --project proj_001 \
  --week 2025-11-15 \
  --tasks data/tasks.json \
  --actions data/action_items.json \
  --milestones data/milestones.json \
  --output output/weekly_summary.json
```

---

## 7. create_reminder

Create time-based reminder for action item.

### Signature
```python
def create_reminder(
    action_item_id: str,
    owner: str,
    when: str,
    action_items: List[Dict[str, Any]],
    timezone: str = "UTC"
) -> Dict[str, Any]
```

### Parameters
- `action_item_id` (str): Action item ID to remind about
- `owner` (str): Target person (email or name)
- `when` (str): Relative time spec (e.g., "2 days before", "1 hour before", "at due")
- `action_items` (List[Dict]): List of action items (to find target item)
- `timezone` (str, optional): Target timezone. Default: "UTC"

### Supported `when` Formats
- `"2 days before"` → 2 days before due date
- `"1 hour before"` → 1 hour before due date
- `"1 week before"` → 1 week before due date
- `"at due"` → At due date/time

### Output Schema
```json
{
  "reminder_id": "rem_xyz",
  "target": "alice@example.com",
  "message": "Reminder: 'Send report' is due 2 days before",
  "send_at": "2025-11-18T17:00:00-05:00",
  "related_action_item": "ai_001",
  "repeat": "none"
}
```

### Error Cases
Returns `ErrorResponse` if:
- Action item not found
- Action item has no `due_date`
- Invalid `when` format

```json
{
  "error": "invalid_input",
  "message": "Cannot compute reminder: missing due_date for action_item ai_001"
}
```

### CLI Usage
```bash
python coordinator_cli.py create-reminder \
  --action-id ai_001 \
  --owner alice@example.com \
  --when "2 days before" \
  --actions-file data/action_items.json
```

---

## Error Handling

All functions return standardized error responses:

```json
{
  "error": "invalid_input",
  "message": "Missing required field 'title' in task"
}
```

### Error Types
- `invalid_input`: Missing/invalid required fields
- `validation_error`: Schema validation failure
- `not_found`: Resource not found

---

## Audit Logging

All operations are automatically logged to `data/audit/audit.jsonl`:

```json
{
  "trace_id": "trace_abc123",
  "timestamp": "2025-11-15T12:00:00Z",
  "function_name": "generate_meeting_agenda",
  "input_data": {"title": "Weekly Sync", "...": "..."},
  "output_data": {"meeting_id": "meet_001", "...": "..."},
  "ai_assumption": "Assigned owners round-robin from participants"
}
```

View audit logs:
```bash
python coordinator_cli.py audit-log --limit 20
python coordinator_cli.py audit-log --function generate_meeting_minutes --limit 10
```

---

## Type Definitions

See `coordinator/schemas.py` for complete Pydantic model definitions:

- `Task`
- `ActionItem`
- `MeetingAgenda`
- `MeetingMinutes`
- `WeeklySummary`
- `Reminder`
- And more...

All schemas enforce strict validation at runtime.
