"""Calendar MCP server for scheduling and event operations."""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import uuid

from fastmcp import FastMCP

from world.config import CALENDAR_DATA_DIR

# Initialize FastMCP server
mcp = FastMCP("Calendar Server")

# In-memory event storage
event_storage: Dict[str, Dict[str, Any]] = {}


def _initialize_storage():
    """Initialize event storage."""
    global event_storage

    # Load from disk if exists
    storage_file = CALENDAR_DATA_DIR / "event_storage.json"
    if storage_file.exists():
        with open(storage_file, "r") as f:
            event_storage = json.load(f)
    else:
        # Initialize with empty storage
        event_storage = {}
        _save_storage()


def _save_storage():
    """Save event storage to disk."""
    storage_file = CALENDAR_DATA_DIR / "event_storage.json"
    with open(storage_file, "w") as f:
        json.dump(event_storage, f, indent=2)


def _parse_date(date_str: str) -> datetime:
    """Parse date string in ISO format."""
    try:
        return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    except ValueError:
        # Try common date formats
        for fmt in ["%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"]:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        raise ValueError(f"Unable to parse date: {date_str}")


@mcp.tool()
def list_events(start_date: Optional[str] = None, end_date: Optional[str] = None) -> str:
    """List calendar events within a date range.

    Args:
        start_date: Start date (ISO format, optional)
        end_date: End date (ISO format, optional)

    Returns:
        JSON string with list of events
    """
    events = []

    # Parse date filters if provided
    start_dt = _parse_date(start_date) if start_date else None
    end_dt = _parse_date(end_date) if end_date else None

    for event_id, event_info in event_storage.items():
        event_start = _parse_date(event_info["start"])

        # Apply date filters
        if start_dt and event_start < start_dt:
            continue
        if end_dt and event_start > end_dt:
            continue

        events.append({
            "id": event_id,
            "title": event_info["title"],
            "start": event_info["start"],
            "end": event_info["end"],
            "attendees": event_info.get("attendees", []),
            "location": event_info.get("location", ""),
        })

    return json.dumps({
        "events": sorted(events, key=lambda x: x["start"]),
        "count": len(events),
        "start_date": start_date,
        "end_date": end_date
    }, indent=2)


@mcp.tool()
def get_event(event_id: str) -> str:
    """Get detailed information about a specific event.

    Args:
        event_id: Event ID

    Returns:
        JSON string with event details or error
    """
    if event_id not in event_storage:
        return json.dumps({"error": f"Event not found: {event_id}"})

    event = event_storage[event_id]
    return json.dumps({
        "id": event_id,
        "title": event["title"],
        "description": event.get("description", ""),
        "start": event["start"],
        "end": event["end"],
        "location": event.get("location", ""),
        "attendees": event.get("attendees", []),
        "reminders": event.get("reminders", []),
        "recurrence": event.get("recurrence", None),
        "created": event["created"],
        "modified": event["modified"]
    }, indent=2)


@mcp.tool()
def create_event(title: str, start: str, end: str, attendees: Optional[str] = None,
                 location: Optional[str] = None, description: Optional[str] = None) -> str:
    """Create a new calendar event.

    Args:
        title: Event title
        start: Start date/time (ISO format)
        end: End date/time (ISO format)
        attendees: Optional comma-separated list of attendee emails
        location: Optional location
        description: Optional description

    Returns:
        JSON string with created event info
    """
    event_id = str(uuid.uuid4())
    now = datetime.now().isoformat()

    # Validate dates
    try:
        start_dt = _parse_date(start)
        end_dt = _parse_date(end)

        if end_dt <= start_dt:
            return json.dumps({"error": "End time must be after start time"})

    except ValueError as e:
        return json.dumps({"error": str(e)})

    attendee_list = []
    if attendees:
        attendee_list = [email.strip() for email in attendees.split(",")]

    event_storage[event_id] = {
        "title": title,
        "description": description or "",
        "start": start_dt.isoformat(),
        "end": end_dt.isoformat(),
        "location": location or "",
        "attendees": attendee_list,
        "reminders": [],
        "recurrence": None,
        "created": now,
        "modified": now
    }

    _save_storage()

    return json.dumps({
        "success": True,
        "id": event_id,
        "title": title,
        "start": start_dt.isoformat(),
        "message": f"Event created successfully: {title}"
    })


@mcp.tool()
def update_event(event_id: str, title: Optional[str] = None, start: Optional[str] = None,
                 end: Optional[str] = None, attendees: Optional[str] = None,
                 location: Optional[str] = None, description: Optional[str] = None) -> str:
    """Update an existing calendar event.

    Args:
        event_id: Event ID
        title: Optional new title
        start: Optional new start date/time (ISO format)
        end: Optional new end date/time (ISO format)
        attendees: Optional comma-separated list of attendee emails
        location: Optional new location
        description: Optional new description

    Returns:
        JSON string with success message or error
    """
    if event_id not in event_storage:
        return json.dumps({"error": f"Event not found: {event_id}"})

    event = event_storage[event_id]

    if title is not None:
        event["title"] = title

    if description is not None:
        event["description"] = description

    if location is not None:
        event["location"] = location

    if attendees is not None:
        event["attendees"] = [email.strip() for email in attendees.split(",")]

    if start is not None:
        try:
            start_dt = _parse_date(start)
            event["start"] = start_dt.isoformat()
        except ValueError as e:
            return json.dumps({"error": f"Invalid start date: {str(e)}"})

    if end is not None:
        try:
            end_dt = _parse_date(end)
            event["end"] = end_dt.isoformat()
        except ValueError as e:
            return json.dumps({"error": f"Invalid end date: {str(e)}"})

    # Validate start/end relationship
    if _parse_date(event["end"]) <= _parse_date(event["start"]):
        return json.dumps({"error": "End time must be after start time"})

    event["modified"] = datetime.now().isoformat()
    _save_storage()

    return json.dumps({
        "success": True,
        "id": event_id,
        "message": f"Event updated successfully: {event['title']}"
    })


@mcp.tool()
def search_events(query: str) -> str:
    """Search events by title, description, or location.

    Args:
        query: Search query

    Returns:
        JSON string with matching events
    """
    query_lower = query.lower()
    matching_events = []

    for event_id, event_info in event_storage.items():
        # Search in title, description, and location
        if (query_lower in event_info["title"].lower() or
            query_lower in event_info.get("description", "").lower() or
            query_lower in event_info.get("location", "").lower()):

            matching_events.append({
                "id": event_id,
                "title": event_info["title"],
                "start": event_info["start"],
                "end": event_info["end"],
                "location": event_info.get("location", ""),
            })

    return json.dumps({
        "query": query,
        "results": sorted(matching_events, key=lambda x: x["start"]),
        "count": len(matching_events)
    }, indent=2)


@mcp.tool()
def delete_event(event_id: str) -> str:
    """Delete a calendar event.

    Args:
        event_id: Event ID

    Returns:
        JSON string with success message or error
    """
    if event_id not in event_storage:
        return json.dumps({"error": f"Event not found: {event_id}"})

    title = event_storage[event_id]["title"]
    del event_storage[event_id]

    _save_storage()

    return json.dumps({
        "success": True,
        "id": event_id,
        "message": f"Event deleted successfully: {title}"
    })


# Initialize storage on import
_initialize_storage()
