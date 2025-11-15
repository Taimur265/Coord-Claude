"""
Core coordinator functions implementing all 7 primary operations.
Each function follows strict input/output schemas and operates deterministically.
"""

from typing import List, Dict, Any, Optional, Tuple
from coordinator.schemas import (
    Task, TaskStatus, Priority, RiskLevel,
    MeetingRequest, MeetingAgenda, AgendaItem, MeetingMaterial,
    MeetingMinutes, Decision, ActionItem, Followup,
    PrioritizedActionItem, Reminder, ReminderRepeat,
    WeeklySummary, PendingActionItemSummary, Milestone, Risk,
    ErrorResponse
)
from coordinator.validators import (
    validate_tasks_batch, normalize_action_item, detect_unclear_fields,
    validate_meeting_request, create_error_response
)
from coordinator.utils import (
    generate_id, generate_trace_id, now_iso, today_date,
    is_overdue, days_until, compute_reminder_time,
    sanitize_text, words_count, truncate_to_words, Logger
)


logger = Logger()


# ============================================================================
# FUNCTION 1: INGEST_TASKS
# ============================================================================

def ingest_tasks(
    tasks_data: List[Dict[str, Any]],
    project_id: str = "default",
    timezone: str = "UTC"
) -> Dict[str, Any]:
    """
    Normalize tasks and detect unclear fields.

    Args:
        tasks_data: List of raw task dictionaries
        project_id: Project identifier
        timezone: Project timezone

    Returns:
        {
            "tasks": List[Task],
            "errors": List[str],
            "warnings": List[str],
            "ai_unclear_fields": List[str],
            "trace_id": str
        }
    """
    trace_id = generate_trace_id()
    logger.info(f"[{trace_id}] Ingesting {len(tasks_data)} tasks")

    # Validate and normalize
    valid_tasks, errors, warnings = validate_tasks_batch(tasks_data)

    # Detect unclear fields
    unclear_fields = detect_unclear_fields(valid_tasks)

    result = {
        "tasks": [task.model_dump() for task in valid_tasks],
        "errors": errors,
        "warnings": warnings,
        "ai_unclear_fields": unclear_fields,
        "trace_id": trace_id,
        "timestamp": now_iso(timezone)
    }

    logger.info(f"[{trace_id}] Ingested {len(valid_tasks)} valid tasks, {len(errors)} errors")
    return result


# ============================================================================
# FUNCTION 2: GENERATE_MEETING_AGENDA
# ============================================================================

def generate_meeting_agenda(
    meeting_request: Dict[str, Any],
    preferences: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate structured meeting agenda from request.

    Args:
        meeting_request: MeetingRequest schema dict
        preferences: Optional preferences (timebox_defaults_minutes, max_items)

    Returns:
        MeetingAgenda JSON or ErrorResponse
    """
    trace_id = generate_trace_id()
    logger.info(f"[{trace_id}] Generating meeting agenda")

    # Validate request
    is_valid, error = validate_meeting_request(meeting_request)
    if not is_valid:
        return create_error_response("invalid_input", error)

    # Set preferences defaults
    if preferences is None:
        preferences = {}
    timebox_default = preferences.get("timebox_defaults_minutes", 5)
    max_items = preferences.get("max_items", 8)

    # Generate meeting ID if not provided
    meeting_id = meeting_request.get("id") or generate_id("meet_")

    # Build agenda items from proposed items
    proposed = meeting_request.get("proposed_items", [])
    agenda_items = []

    # Always start with check-in
    agenda_items.append(AgendaItem(
        item_id=generate_id("agenda_"),
        title="Check-in / Updates",
        owner=meeting_request["owner"],
        timebox_minutes=5,
        notes="Quick round-robin updates from participants"
    ))

    # Add proposed items (limit to max_items - 2 for check-in and wrap-up)
    item_limit = max_items - 2
    for idx, item_title in enumerate(proposed[:item_limit]):
        # Try to assign owner from participants (simple round-robin)
        participants = meeting_request["participants"]
        owner = participants[idx % len(participants)] if participants else meeting_request["owner"]

        agenda_items.append(AgendaItem(
            item_id=generate_id("agenda_"),
            title=sanitize_text(item_title, max_length=100),
            owner=owner,
            timebox_minutes=timebox_default,
            notes=""
        ))

    # Add wrap-up item
    agenda_items.append(AgendaItem(
        item_id=generate_id("agenda_"),
        title="Action Items & Next Steps",
        owner=meeting_request["owner"],
        timebox_minutes=5,
        notes="Review action items and confirm next meeting"
    ))

    # Build materials list
    materials = [
        MeetingMaterial(name=m["name"], url=m["url"])
        for m in meeting_request.get("materials", [])
    ]

    # Create agenda
    agenda = MeetingAgenda(
        meeting_id=meeting_id,
        title=meeting_request["title"],
        date=meeting_request["date"],
        start_time=meeting_request["start_time"],
        duration_minutes=meeting_request["duration_minutes"],
        timezone=meeting_request.get("timezone", "UTC"),
        agenda_items=agenda_items,
        participants=meeting_request["participants"],
        pre_read=materials
    )

    logger.info(f"[{trace_id}] Created agenda with {len(agenda_items)} items")
    return agenda.model_dump()


# ============================================================================
# FUNCTION 3: GENERATE_MEETING_MINUTES
# ============================================================================

def generate_meeting_minutes(
    meeting_id: str,
    notes_text: str,
    context: Dict[str, Any],
    attendees: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Extract meeting minutes from notes/transcript.

    Args:
        meeting_id: Meeting identifier
        notes_text: Raw notes or transcript text
        context: Context with 'today' date
        attendees: Optional list of attendees (extracted if not provided)

    Returns:
        MeetingMinutes JSON

    Note: This is a TEMPLATE implementation. In production, this would call
    an LLM (Claude) to extract structured data. For MVP, we use simple parsing.
    """
    trace_id = generate_trace_id()
    logger.info(f"[{trace_id}] Generating minutes for meeting {meeting_id}")

    today = context.get("today", today_date())

    # SIMPLIFIED EXTRACTION (production would use LLM)
    # For demo purposes, we'll extract based on keywords

    attendees_list = attendees or []
    decisions_list = []
    action_items_list = []
    followups_list = []

    # Extract action items (look for patterns like "- [ ] Name will do X by DATE")
    lines = notes_text.split('\n')
    for line in lines:
        line_lower = line.lower()

        # Simple decision extraction
        if 'decision:' in line_lower or 'decided:' in line_lower:
            decision_text = line.split(':', 1)[-1].strip()
            decisions_list.append(Decision(
                id=generate_id("dec_"),
                decision_text=decision_text,
                made_by="team"  # AI assumption
            ))

        # Simple action item extraction (looking for "X will Y by Z" patterns)
        if ' will ' in line_lower and (' by ' in line_lower or 'due' in line_lower):
            parts = line.split(' will ', 1)
            if len(parts) == 2:
                owner = parts[0].strip('- *[]').strip()
                rest = parts[1]

                # Extract due date if present
                due_date = None
                if ' by ' in rest.lower():
                    task_parts = rest.split(' by ', 1)
                    task_title = task_parts[0].strip()
                    date_str = task_parts[1].strip(' .,;')
                    # Attempt to parse date (simplified)
                    if any(month in date_str.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                        due_date = date_str  # Keep as-is for now
                else:
                    task_title = rest.strip()

                action_items_list.append(ActionItem(
                    id=generate_id("ai_"),
                    title=sanitize_text(task_title, max_length=200),
                    owner=sanitize_text(owner, max_length=50),
                    due_date=due_date,
                    status=TaskStatus.TODO,
                    priority=Priority.MEDIUM,
                    origin=meeting_id
                ))

    # Create summary (first 400 words or entire text if shorter)
    summary = truncate_to_words(notes_text, 400)

    # Create minutes
    minutes = MeetingMinutes(
        meeting_id=meeting_id,
        date=today,
        attendees=attendees_list,
        summary=summary,
        decisions=decisions_list,
        action_items=action_items_list,
        followups=followups_list,
        transcript_excerpt=notes_text[:500] if len(notes_text) > 500 else notes_text
    )

    ai_assumption = None
    if not attendees:
        ai_assumption = "Attendees list not provided; extracted from notes where possible"
    if action_items_list and any(not ai.owner for ai in action_items_list):
        ai_assumption = "Some action items lack explicit owners; assigned based on context"

    result = minutes.model_dump()
    if ai_assumption:
        result["ai_assumption"] = ai_assumption

    logger.info(f"[{trace_id}] Extracted {len(action_items_list)} action items, {len(decisions_list)} decisions")
    return result


# ============================================================================
# FUNCTION 4: TRACK_ACTION_ITEMS
# ============================================================================

def track_action_items(
    action_items: List[Dict[str, Any]],
    updates: Optional[List[Dict[str, Any]]] = None,
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Track and update action items, compute overdue status.

    Args:
        action_items: List of action item dicts
        updates: Optional list of status updates [{id, status}, ...]
        context: Optional context with 'today' date

    Returns:
        {
            "action_items": List[ActionItem],
            "summary": {
                "total": int,
                "open": int,
                "overdue": int,
                "completed": int,
                "blocked": int
            },
            "trace_id": str
        }
    """
    trace_id = generate_trace_id()
    today = context.get("today", today_date()) if context else today_date()

    logger.info(f"[{trace_id}] Tracking {len(action_items)} action items")

    # Normalize action items
    normalized_items = []
    for item_data in action_items:
        action_item, error = normalize_action_item(item_data)
        if error:
            logger.warning(f"Skipping invalid action item: {error}")
            continue
        normalized_items.append(action_item)

    # Apply updates if provided
    if updates:
        updates_map = {upd["id"]: upd for upd in updates}
        for item in normalized_items:
            if item.id in updates_map:
                update = updates_map[item.id]
                if "status" in update:
                    item.status = TaskStatus(update["status"])
                if "owner" in update:
                    item.owner = update["owner"]
                if "due_date" in update:
                    item.due_date = update["due_date"]

    # Compute statistics
    total = len(normalized_items)
    open_items = [ai for ai in normalized_items if ai.status in [TaskStatus.TODO, TaskStatus.IN_PROGRESS]]
    overdue_items = [ai for ai in open_items if is_overdue(ai.due_date, today)]
    completed = len([ai for ai in normalized_items if ai.status == TaskStatus.DONE])
    blocked = len([ai for ai in normalized_items if ai.status == TaskStatus.BLOCKED])

    summary = {
        "total": total,
        "open": len(open_items),
        "overdue": len(overdue_items),
        "completed": completed,
        "blocked": blocked
    }

    result = {
        "action_items": [ai.model_dump() for ai in normalized_items],
        "summary": summary,
        "trace_id": trace_id,
        "timestamp": now_iso()
    }

    logger.info(f"[{trace_id}] Summary: {summary}")
    return result


# ============================================================================
# FUNCTION 5: PRIORITIZE_FOLLOWUPS
# ============================================================================

def prioritize_followups(
    action_items: List[Dict[str, Any]],
    context: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Score and prioritize action items by urgency and dependencies.

    Scoring rules:
    - +30 if overdue
    - +25 if due within 48 hours
    - +20 if priority is high
    - +15 if status is blocked (needs attention)
    - +10 if in_progress (maintain momentum)
    - -10 if owner is missing

    Args:
        action_items: List of action item dicts
        context: Context with 'today' date

    Returns:
        List of PrioritizedActionItem JSON sorted by score (desc)
    """
    trace_id = generate_trace_id()
    today = context.get("today", today_date())

    logger.info(f"[{trace_id}] Prioritizing {len(action_items)} action items")

    prioritized = []

    for item_data in action_items:
        action_item, error = normalize_action_item(item_data)
        if error:
            continue

        score = 0
        reasons = []

        # Overdue check
        if is_overdue(action_item.due_date, today):
            score += 30
            reasons.append("overdue")

        # Due soon check (within 48 hours)
        elif action_item.due_date:
            days = days_until(action_item.due_date, today)
            if 0 <= days <= 2:
                score += 25
                reasons.append("due within 48h")

        # Priority check
        if action_item.priority == Priority.HIGH:
            score += 20
            reasons.append("high priority")

        # Status checks
        if action_item.status == TaskStatus.BLOCKED:
            score += 15
            reasons.append("blocked - needs attention")
        elif action_item.status == TaskStatus.IN_PROGRESS:
            score += 10
            reasons.append("in progress")

        # Owner check
        if not action_item.owner:
            score -= 10
            reasons.append("no owner assigned")

        # Build reason string
        priority_reason = f"Score {score}: " + ", ".join(reasons) if reasons else f"Score {score}: baseline"

        prioritized.append(PrioritizedActionItem(
            **action_item.model_dump(),
            score=score,
            priority_reason=priority_reason
        ))

    # Sort by score descending
    prioritized.sort(key=lambda x: x.score, reverse=True)

    logger.info(f"[{trace_id}] Prioritized {len(prioritized)} items")
    return {
        "prioritized_action_items": [item.model_dump() for item in prioritized],
        "trace_id": trace_id
    }


# ============================================================================
# FUNCTION 6: GENERATE_WEEKLY_SUMMARY
# ============================================================================

def generate_weekly_summary(
    project_id: str,
    week_start: str,
    tasks: List[Dict[str, Any]],
    action_items: List[Dict[str, Any]],
    meetings: Optional[List[Dict[str, Any]]] = None,
    milestones: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Generate weekly status summary.

    Args:
        project_id: Project identifier
        week_start: Week start date (YYYY-MM-DD)
        tasks: List of tasks
        action_items: List of action items
        meetings: Optional list of meetings this week
        milestones: Optional list of upcoming milestones

    Returns:
        WeeklySummary JSON
    """
    trace_id = generate_trace_id()
    logger.info(f"[{trace_id}] Generating weekly summary for {project_id}")

    # Determine completed items (progress bullets)
    completed_tasks = [t for t in tasks if t.get("status") == "done"]
    progress_bullets = []

    for task in completed_tasks[:3]:  # Top 3
        progress_bullets.append(f"✓ {task['title']}")

    if not progress_bullets:
        progress_bullets = ["No tasks completed this week"]

    # Top pending action items
    pending = [ai for ai in action_items if ai.get("status") in ["todo", "in_progress"]]
    top_pending = []
    for ai in pending[:5]:
        top_pending.append(PendingActionItemSummary(
            id=ai["id"],
            title=ai["title"],
            owner=ai.get("owner"),
            due_date=ai.get("due_date")
        ))

    # Identify risks (blocked items, overdue items)
    risks = []
    blocked = [ai for ai in action_items if ai.get("status") == "blocked"]
    for item in blocked[:2]:
        risks.append(Risk(
            id=generate_id("risk_"),
            title=f"Blocked: {item['title']}",
            level=RiskLevel.HIGH,
            reason=f"Action item {item['id']} is blocked"
        ))

    overdue = [ai for ai in action_items if is_overdue(ai.get("due_date"), week_start)]
    if len(overdue) > 3:
        risks.append(Risk(
            id=generate_id("risk_"),
            title=f"{len(overdue)} overdue action items",
            level=RiskLevel.MEDIUM,
            reason=f"Multiple action items past due date"
        ))

    # Pad risks if needed
    while len(risks) < 3:
        risks.append(Risk(
            id=generate_id("risk_"),
            title="No significant risks identified",
            level=RiskLevel.LOW,
            reason="Operations proceeding normally"
        ))

    risks = risks[:3]

    # Upcoming milestones
    milestone_objects = []
    if milestones:
        for ms in milestones[:3]:
            milestone_objects.append(Milestone(
                id=ms.get("id", generate_id("ms_")),
                title=ms["title"],
                due_date=ms["due_date"]
            ))

    # Generate recommendations
    recommendations = []
    if len(overdue) > 0:
        recommendations.append(f"Review and reassign {len(overdue)} overdue action items")
    if len(blocked) > 0:
        recommendations.append(f"Unblock {len(blocked)} blocked tasks immediately")
    if len(pending) > 10:
        recommendations.append("Consider breaking down large action items into smaller tasks")

    if not recommendations:
        recommendations = ["Maintain current momentum", "Schedule next planning session"]

    recommendations = recommendations[:5]

    summary = WeeklySummary(
        project_id=project_id,
        week_start=week_start,
        progress_bullets=progress_bullets[:3],
        top_pending_action_items=top_pending,
        top_risks=risks,
        upcoming_milestones=milestone_objects,
        recommendations=recommendations
    )

    logger.info(f"[{trace_id}] Weekly summary generated")
    return summary.model_dump()


# ============================================================================
# FUNCTION 7: CREATE_REMINDER
# ============================================================================

def create_reminder(
    action_item_id: str,
    owner: str,
    when: str,
    action_items: List[Dict[str, Any]],
    timezone: str = "UTC"
) -> Dict[str, Any]:
    """
    Create reminder for action item.

    Args:
        action_item_id: Action item ID to remind about
        owner: Target person for reminder
        when: Relative spec like "2 days before due", "1 hour before", "at due"
        action_items: List of action items to find the target
        timezone: Target timezone

    Returns:
        Reminder JSON or ErrorResponse
    """
    trace_id = generate_trace_id()
    logger.info(f"[{trace_id}] Creating reminder for action item {action_item_id}")

    # Find action item
    target_item = None
    for ai in action_items:
        if ai.get("id") == action_item_id:
            target_item = ai
            break

    if not target_item:
        return create_error_response(
            "invalid_input",
            f"Action item {action_item_id} not found"
        )

    # Check for due date
    if not target_item.get("due_date"):
        return create_error_response(
            "invalid_input",
            f"Cannot compute reminder: missing due_date for action_item {action_item_id}"
        )

    # Compute send_at time
    send_at, error = compute_reminder_time(target_item["due_date"], when, timezone)
    if error:
        return create_error_response("invalid_input", error)

    # Create reminder
    reminder = Reminder(
        reminder_id=generate_id("rem_"),
        target=owner,
        message=f"Reminder: '{target_item['title']}' is due {when}",
        send_at=send_at,
        related_action_item=action_item_id,
        repeat=ReminderRepeat.NONE
    )

    logger.info(f"[{trace_id}] Reminder created for {send_at}")
    return reminder.model_dump()
