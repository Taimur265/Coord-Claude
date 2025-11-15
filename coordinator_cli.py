#!/usr/bin/env python3
"""
Project Coordinator Assistant - CLI Interface

Usage:
    python coordinator_cli.py <command> [options]

Commands:
    ingest-tasks        Normalize and validate tasks from JSON/CSV
    meeting-agenda      Generate meeting agenda
    meeting-minutes     Generate meeting minutes from notes
    track-actions       Track and update action items
    prioritize          Prioritize action items by urgency
    weekly-summary      Generate weekly status summary
    create-reminder     Create reminder for action item
    audit-log           View audit log entries

Examples:
    python coordinator_cli.py meeting-agenda --input data/meeting_request.json
    python coordinator_cli.py track-actions --input data/action_items.json
    python coordinator_cli.py weekly-summary --project proj_001 --week 2025-11-15
"""

import sys
import argparse
import json
from typing import Dict, Any
from coordinator.core import (
    ingest_tasks, generate_meeting_agenda, generate_meeting_minutes,
    track_action_items, prioritize_followups, generate_weekly_summary,
    create_reminder
)
from coordinator.audit import get_audit_logger
from coordinator.utils import load_json, save_json, today_date


def main():
    parser = argparse.ArgumentParser(
        description="Project Coordinator Assistant CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # ========================================================================
    # INGEST-TASKS
    # ========================================================================
    ingest_parser = subparsers.add_parser(
        'ingest-tasks',
        help='Normalize and validate tasks'
    )
    ingest_parser.add_argument(
        '--input', '-i',
        required=True,
        help='Input JSON file with tasks array'
    )
    ingest_parser.add_argument(
        '--output', '-o',
        help='Output JSON file (default: stdout)'
    )
    ingest_parser.add_argument(
        '--project-id', '-p',
        default='default',
        help='Project ID'
    )

    # ========================================================================
    # MEETING-AGENDA
    # ========================================================================
    agenda_parser = subparsers.add_parser(
        'meeting-agenda',
        help='Generate meeting agenda'
    )
    agenda_parser.add_argument(
        '--input', '-i',
        required=True,
        help='Input JSON file with meeting request'
    )
    agenda_parser.add_argument(
        '--output', '-o',
        help='Output JSON file (default: stdout)'
    )

    # ========================================================================
    # MEETING-MINUTES
    # ========================================================================
    minutes_parser = subparsers.add_parser(
        'meeting-minutes',
        help='Generate meeting minutes from notes'
    )
    minutes_parser.add_argument(
        '--meeting-id', '-m',
        required=True,
        help='Meeting ID'
    )
    minutes_parser.add_argument(
        '--notes', '-n',
        required=True,
        help='Path to notes text file or JSON with notes_text field'
    )
    minutes_parser.add_argument(
        '--attendees', '-a',
        nargs='+',
        help='List of attendees'
    )
    minutes_parser.add_argument(
        '--output', '-o',
        help='Output JSON file (default: stdout)'
    )

    # ========================================================================
    # TRACK-ACTIONS
    # ========================================================================
    track_parser = subparsers.add_parser(
        'track-actions',
        help='Track and update action items'
    )
    track_parser.add_argument(
        '--input', '-i',
        required=True,
        help='Input JSON file with action_items array'
    )
    track_parser.add_argument(
        '--updates', '-u',
        help='Optional JSON file with status updates'
    )
    track_parser.add_argument(
        '--output', '-o',
        help='Output JSON file (default: stdout)'
    )

    # ========================================================================
    # PRIORITIZE
    # ========================================================================
    prioritize_parser = subparsers.add_parser(
        'prioritize',
        help='Prioritize action items'
    )
    prioritize_parser.add_argument(
        '--input', '-i',
        required=True,
        help='Input JSON file with action_items array'
    )
    prioritize_parser.add_argument(
        '--output', '-o',
        help='Output JSON file (default: stdout)'
    )

    # ========================================================================
    # WEEKLY-SUMMARY
    # ========================================================================
    weekly_parser = subparsers.add_parser(
        'weekly-summary',
        help='Generate weekly status summary'
    )
    weekly_parser.add_argument(
        '--project', '-p',
        required=True,
        help='Project ID'
    )
    weekly_parser.add_argument(
        '--week', '-w',
        help='Week start date (YYYY-MM-DD), default: today'
    )
    weekly_parser.add_argument(
        '--tasks', '-t',
        help='Tasks JSON file'
    )
    weekly_parser.add_argument(
        '--actions', '-a',
        help='Action items JSON file'
    )
    weekly_parser.add_argument(
        '--milestones', '-m',
        help='Milestones JSON file'
    )
    weekly_parser.add_argument(
        '--output', '-o',
        help='Output JSON file (default: stdout)'
    )

    # ========================================================================
    # CREATE-REMINDER
    # ========================================================================
    reminder_parser = subparsers.add_parser(
        'create-reminder',
        help='Create reminder for action item'
    )
    reminder_parser.add_argument(
        '--action-id',
        required=True,
        help='Action item ID'
    )
    reminder_parser.add_argument(
        '--owner',
        required=True,
        help='Reminder target (email/name)'
    )
    reminder_parser.add_argument(
        '--when',
        required=True,
        help='When to send (e.g., "2 days before", "1 hour before")'
    )
    reminder_parser.add_argument(
        '--actions-file',
        required=True,
        help='JSON file with action items'
    )
    reminder_parser.add_argument(
        '--output', '-o',
        help='Output JSON file (default: stdout)'
    )

    # ========================================================================
    # AUDIT-LOG
    # ========================================================================
    audit_parser = subparsers.add_parser(
        'audit-log',
        help='View audit log entries'
    )
    audit_parser.add_argument(
        '--function',
        help='Filter by function name'
    )
    audit_parser.add_argument(
        '--limit',
        type=int,
        default=10,
        help='Maximum entries to show'
    )

    # Parse arguments
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Execute command
    try:
        result = execute_command(args)
        output_result(result, args.output if hasattr(args, 'output') else None)
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)


def execute_command(args) -> Dict[str, Any]:
    """Execute the requested command and return result"""

    audit = get_audit_logger()

    # ========================================================================
    # INGEST-TASKS
    # ========================================================================
    if args.command == 'ingest-tasks':
        input_data = load_json(args.input)
        tasks = input_data.get('tasks', input_data) if isinstance(input_data, dict) else input_data

        result = ingest_tasks(tasks, project_id=args.project_id)
        audit.log_operation('ingest_tasks', {'tasks_count': len(tasks)}, result)
        return result

    # ========================================================================
    # MEETING-AGENDA
    # ========================================================================
    elif args.command == 'meeting-agenda':
        input_data = load_json(args.input)

        meeting_request = input_data.get('meeting', input_data)
        preferences = input_data.get('preferences', {})

        result = generate_meeting_agenda(meeting_request, preferences)
        audit.log_operation('generate_meeting_agenda', meeting_request, result)
        return result

    # ========================================================================
    # MEETING-MINUTES
    # ========================================================================
    elif args.command == 'meeting-minutes':
        # Load notes
        if args.notes.endswith('.json'):
            notes_data = load_json(args.notes)
            notes_text = notes_data.get('notes_text', notes_data.get('text', ''))
        else:
            with open(args.notes, 'r', encoding='utf-8') as f:
                notes_text = f.read()

        context = {'today': today_date()}
        result = generate_meeting_minutes(
            args.meeting_id,
            notes_text,
            context,
            attendees=args.attendees
        )
        audit.log_operation('generate_meeting_minutes', {'meeting_id': args.meeting_id}, result)
        return result

    # ========================================================================
    # TRACK-ACTIONS
    # ========================================================================
    elif args.command == 'track-actions':
        input_data = load_json(args.input)
        action_items = input_data.get('action_items', input_data)

        updates = None
        if args.updates:
            updates_data = load_json(args.updates)
            updates = updates_data.get('updates', updates_data)

        context = {'today': today_date()}
        result = track_action_items(action_items, updates, context)
        audit.log_operation('track_action_items', {'count': len(action_items)}, result)
        return result

    # ========================================================================
    # PRIORITIZE
    # ========================================================================
    elif args.command == 'prioritize':
        input_data = load_json(args.input)
        action_items = input_data.get('action_items', input_data)

        context = {'today': today_date()}
        result = prioritize_followups(action_items, context)
        audit.log_operation('prioritize_followups', {'count': len(action_items)}, result)
        return result

    # ========================================================================
    # WEEKLY-SUMMARY
    # ========================================================================
    elif args.command == 'weekly-summary':
        week_start = args.week or today_date()

        tasks = []
        if args.tasks:
            tasks_data = load_json(args.tasks)
            tasks = tasks_data.get('tasks', tasks_data)

        actions = []
        if args.actions:
            actions_data = load_json(args.actions)
            actions = actions_data.get('action_items', actions_data)

        milestones = []
        if args.milestones:
            milestones_data = load_json(args.milestones)
            milestones = milestones_data.get('milestones', milestones_data)

        result = generate_weekly_summary(
            args.project,
            week_start,
            tasks,
            actions,
            milestones=milestones
        )
        audit.log_operation('generate_weekly_summary', {'project_id': args.project}, result)
        return result

    # ========================================================================
    # CREATE-REMINDER
    # ========================================================================
    elif args.command == 'create-reminder':
        actions_data = load_json(args.actions_file)
        action_items = actions_data.get('action_items', actions_data)

        result = create_reminder(
            args.action_id,
            args.owner,
            args.when,
            action_items
        )
        audit.log_operation('create_reminder', {'action_id': args.action_id}, result)
        return result

    # ========================================================================
    # AUDIT-LOG
    # ========================================================================
    elif args.command == 'audit-log':
        entries = audit.get_logs(function_name=args.function, limit=args.limit)
        return {
            'audit_entries': [entry.model_dump() for entry in entries],
            'count': len(entries)
        }

    else:
        raise ValueError(f"Unknown command: {args.command}")


def output_result(result: Any, output_file: str = None):
    """Output result to file or stdout"""
    output_json = json.dumps(result, indent=2, ensure_ascii=False)

    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(output_json)
        print(f"Output written to: {output_file}")
    else:
        print(output_json)


if __name__ == '__main__':
    main()
