# Quick Start Guide

Get started with Project Coordinator Assistant in 5 minutes.

---

## Prerequisites

- Python 3.8 or higher
- Basic command-line knowledge
- Text editor for viewing JSON files

---

## Step 1: Installation

```bash
# Clone repository
git clone https://github.com/Taimur265/Coord-Claude.git
cd Coord-Claude

# Install dependencies
pip install -r requirements.txt

# Verify installation
python coordinator_cli.py --help
```

You should see a help message listing all available commands.

---

## Step 2: Create Your First Meeting Agenda

Let's create a meeting agenda from scratch.

**Create input file:** `my_meeting.json`
```json
{
  "meeting": {
    "title": "Project Kickoff - Q4 Initiative",
    "purpose": "Align team on Q4 goals and deliverables",
    "date": "2025-11-25",
    "start_time": "10:00",
    "duration_minutes": 60,
    "participants": [
      "alice@company.com",
      "bob@company.com",
      "carol@company.com"
    ],
    "owner": "alice@company.com",
    "proposed_items": [
      "Review Q4 objectives",
      "Resource allocation discussion",
      "Timeline and milestones",
      "Risk identification",
      "Next steps"
    ],
    "timezone": "America/New_York"
  }
}
```

**Generate agenda:**
```bash
python coordinator_cli.py meeting-agenda \
  --input my_meeting.json \
  --output my_agenda.json
```

**View output:**
```bash
cat my_agenda.json
```

You'll see a structured agenda with:
- Meeting metadata (title, time, participants)
- Timeboxed agenda items with assigned owners
- Check-in and wrap-up items automatically added

---

## Step 3: Track Action Items

**Create action items file:** `action_items.json`
```json
{
  "action_items": [
    {
      "id": "ai_001",
      "title": "Finalize Q4 budget proposal",
      "owner": "alice@company.com",
      "due_date": "2025-11-28T17:00:00-05:00",
      "status": "todo",
      "priority": "high"
    },
    {
      "id": "ai_002",
      "title": "Schedule stakeholder interviews",
      "owner": "bob@company.com",
      "due_date": "2025-11-22T17:00:00-05:00",
      "status": "in_progress",
      "priority": "medium"
    },
    {
      "id": "ai_003",
      "title": "Review vendor contracts",
      "owner": "carol@company.com",
      "due_date": "2025-11-15T17:00:00-05:00",
      "status": "todo",
      "priority": "high"
    }
  ]
}
```

**Track status:**
```bash
python coordinator_cli.py track-actions \
  --input action_items.json \
  --output status_report.json
```

The output shows:
- Total action items
- Open vs. completed count
- **Overdue items** (ai_003 is overdue if today is after Nov 15)
- Blocked items

---

## Step 4: Prioritize What's Urgent

Use the same `action_items.json`:

```bash
python coordinator_cli.py prioritize \
  --input action_items.json \
  --output prioritized.json
```

**View prioritized list:**
```bash
cat prioritized.json
```

Items are sorted by urgency score with explanations:
- Overdue items appear first
- Due-soon items next
- High-priority items boosted
- Each item shows its score and reasoning

---

## Step 5: Generate Meeting Minutes

**Create meeting notes:** `kickoff_notes.txt`
```
Project Kickoff Meeting - Nov 25, 2025

Attendees: Alice, Bob, Carol

Review of Q4 Objectives:
- Focus on customer retention and feature parity
- Target 95% uptime SLA

Decision: We decided to prioritize mobile app development over desktop features for Q4.

Resource Allocation:
- Alice will lead budget planning
- Bob will manage vendor relationships
- Carol will own timeline coordination

Action Items:
- Alice will finalize budget proposal by November 28
- Bob will schedule stakeholder interviews by November 22
- Carol will send revised timeline to team by November 30

Risk: Potential delay in vendor contract renewal
```

**Generate minutes:**
```bash
python coordinator_cli.py meeting-minutes \
  --meeting-id kick_001 \
  --notes kickoff_notes.txt \
  --attendees alice bob carol \
  --output minutes.json
```

**View extracted data:**
```bash
cat minutes.json
```

The system extracts:
- Summary (first ~400 words)
- Decisions ("decided to prioritize mobile app...")
- Action items with owners and due dates
- Attendees list

---

## Step 6: Generate Weekly Summary

**Prepare weekly data:**

`weekly_tasks.json`:
```json
{
  "tasks": [
    {"id": "t1", "title": "Complete Q3 retrospective", "status": "done"},
    {"id": "t2", "title": "Onboard new engineer", "status": "done"},
    {"id": "t3", "title": "Update project documentation", "status": "in_progress"}
  ]
}
```

**Generate summary:**
```bash
python coordinator_cli.py weekly-summary \
  --project proj_q4 \
  --week 2025-11-15 \
  --tasks weekly_tasks.json \
  --actions action_items.json \
  --output weekly_summary.json
```

**View summary:**
```bash
cat weekly_summary.json
```

Output includes:
- **Progress bullets** (top 3 completed items)
- **Top risks** (blocked, overdue items)
- **Pending action items** (with owners and due dates)
- **Recommendations** (actionable next steps)

Perfect for sending to stakeholders!

---

## Step 7: Set Up Reminders

Create a reminder 2 days before an action item is due:

```bash
python coordinator_cli.py create-reminder \
  --action-id ai_001 \
  --owner alice@company.com \
  --when "2 days before" \
  --actions-file action_items.json \
  --output reminder.json
```

**View reminder:**
```bash
cat reminder.json
```

The `send_at` field shows when to send the reminder in ISO8601 format.

You can integrate this with:
- Google Calendar (create event with reminder)
- Email scheduler (send email at `send_at` time)
- Slack bot (post reminder message)

---

## Common Workflows

### Workflow 1: Weekly Team Sync

**Before meeting:**
1. Generate agenda from meeting request
2. Share agenda with team

**During meeting:**
3. Take notes in text file

**After meeting:**
4. Generate meeting minutes from notes
5. Extract action items
6. Set reminders for owners
7. Update team tracker (Trello/Asana)

```bash
# Before
python coordinator_cli.py meeting-agenda --input meeting_req.json --output agenda.json

# After
python coordinator_cli.py meeting-minutes --meeting-id sync_001 --notes notes.txt --output minutes.json
python coordinator_cli.py create-reminder --action-id ai_001 --owner alice --when "1 day before" --actions-file minutes.json
```

---

### Workflow 2: Weekly Status Reporting

**Every Friday:**
1. Track all action items (get overdue count)
2. Prioritize followups
3. Generate weekly summary
4. Email summary to stakeholders

```bash
python coordinator_cli.py track-actions --input actions.json --output tracked.json
python coordinator_cli.py prioritize --input actions.json --output prioritized.json
python coordinator_cli.py weekly-summary --project proj_001 --week 2025-11-15 --tasks tasks.json --actions actions.json --output summary.json
```

---

### Workflow 3: Onboarding New Project

**Initial setup:**
1. Ingest tasks from CSV export (Trello/Asana/Jira)
2. Validate tasks, identify missing owners
3. Create initial meeting agenda
4. Set up recurring reminders

```bash
# Map CSV columns to canonical schema (use Python script)
python -c "
from coordinator.utils import ingest_csv_to_dict, save_json
tasks = ingest_csv_to_dict('export.csv', {
    'Task Name': 'title',
    'Assignee': 'owner',
    'Due Date': 'due_date',
    'Status': 'status'
})
save_json({'tasks': tasks}, 'imported_tasks.json')
"

# Validate
python coordinator_cli.py ingest-tasks --input imported_tasks.json --output validated.json

# Review warnings
cat validated.json | grep ai_unclear_fields
```

---

## Tips & Best Practices

### 1. Use ISO8601 Dates
Always use ISO8601 format for dates:
- ✅ `2025-11-25T17:00:00-05:00`
- ✅ `2025-11-25T17:00:00Z`
- ❌ `Nov 25, 2025 5:00 PM`

### 2. Set Timezones
Specify timezone in meeting requests and project context:
```json
{
  "meeting": {
    "timezone": "America/New_York"
  }
}
```

### 3. Use Descriptive IDs
Use prefixes for clarity:
- Tasks: `task_001`, `task_redesign_homepage`
- Meetings: `meet_001`, `meet_weekly_sync`
- Action items: `ai_001`, `ai_budget_approval`

### 4. Tag Everything
Use tags for filtering and reporting:
```json
{
  "tags": ["design", "high-priority", "Q4", "stakeholder-review"]
}
```

### 5. Review Unclear Fields
Always check `ai_unclear_fields` in outputs:
```bash
cat output.json | jq '.ai_unclear_fields'
```

Fix tasks with missing owners or unclear due dates.

### 6. Audit Regularly
Review audit logs weekly:
```bash
python coordinator_cli.py audit-log --limit 50 > weekly_audit.json
```

---

## Next Steps

- **Read full documentation:** See `docs/API_REFERENCE.md`
- **Explore sample data:** Check `data/sample_*.json` files
- **Run tests:** `python -m unittest tests.test_core_functions -v`
- **Integrate with your tools:** CSV import, calendar export, Slack notifications

---

## Troubleshooting

**Problem:** `ModuleNotFoundError: No module named 'pydantic'`
**Solution:** Run `pip install -r requirements.txt`

**Problem:** Date parsing errors
**Solution:** Ensure dates are in ISO8601 format (YYYY-MM-DDTHH:MM:SSZ)

**Problem:** "Missing required field" errors
**Solution:** Check API reference for required fields in each schema

**Problem:** Timezone issues
**Solution:** Always specify timezone explicitly in meeting requests and project context

---

**You're ready to coordinate like a pro! 🚀**
