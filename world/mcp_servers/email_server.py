"""Email MCP server for email operations."""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

from fastmcp import FastMCP

from world.config import EMAIL_DATA_DIR

# Initialize FastMCP server
mcp = FastMCP("Email Server")

# In-memory email storage
email_storage: Dict[str, Dict[str, Any]] = {
    "inbox": [],
    "sent": [],
    "drafts": [],
    "trash": []
}


def _initialize_storage():
    """Initialize email storage."""
    global email_storage

    # Load from disk if exists
    storage_file = EMAIL_DATA_DIR / "email_storage.json"
    if storage_file.exists():
        with open(storage_file, "r") as f:
            email_storage = json.load(f)
    else:
        # Initialize with default folders
        email_storage = {
            "inbox": [],
            "sent": [],
            "drafts": [],
            "trash": []
        }
        _save_storage()


def _save_storage():
    """Save email storage to disk."""
    storage_file = EMAIL_DATA_DIR / "email_storage.json"
    with open(storage_file, "w") as f:
        json.dump(email_storage, f, indent=2)


@mcp.tool()
def list_emails(folder: str = "inbox") -> str:
    """List emails in a specific folder.

    Args:
        folder: Folder name (inbox, sent, drafts, trash)

    Returns:
        JSON string with list of emails
    """
    if folder not in email_storage:
        return json.dumps({"error": f"Unknown folder: {folder}"})

    emails = []
    for email in email_storage[folder]:
        emails.append({
            "id": email["id"],
            "from": email["from"],
            "to": email["to"],
            "subject": email["subject"],
            "date": email["date"],
            "read": email.get("read", False),
            "has_attachments": len(email.get("attachments", [])) > 0
        })

    return json.dumps({
        "folder": folder,
        "emails": sorted(emails, key=lambda x: x["date"], reverse=True),
        "count": len(emails)
    }, indent=2)


@mcp.tool()
def get_email(email_id: str) -> str:
    """Get full content of a specific email.

    Args:
        email_id: Email ID

    Returns:
        JSON string with email content or error
    """
    # Search in all folders
    for folder, emails in email_storage.items():
        for email in emails:
            if email["id"] == email_id:
                # Mark as read if in inbox
                if folder == "inbox" and not email.get("read", False):
                    email["read"] = True
                    _save_storage()

                return json.dumps({
                    "id": email["id"],
                    "from": email["from"],
                    "to": email["to"],
                    "cc": email.get("cc", []),
                    "subject": email["subject"],
                    "body": email["body"],
                    "date": email["date"],
                    "folder": folder,
                    "read": email.get("read", False),
                    "attachments": email.get("attachments", [])
                }, indent=2)

    return json.dumps({"error": f"Email not found: {email_id}"})


@mcp.tool()
def send_email(to: str, subject: str, body: str, cc: Optional[str] = None) -> str:
    """Send an email.

    Args:
        to: Recipient email address(es), comma-separated
        subject: Email subject
        body: Email body
        cc: Optional CC recipients, comma-separated

    Returns:
        JSON string with success message
    """
    email_id = str(uuid.uuid4())
    now = datetime.now().isoformat()

    to_list = [addr.strip() for addr in to.split(",")]
    cc_list = []
    if cc:
        cc_list = [addr.strip() for addr in cc.split(",")]

    email = {
        "id": email_id,
        "from": "user@doitall.com",  # Default sender
        "to": to_list,
        "cc": cc_list,
        "subject": subject,
        "body": body,
        "date": now,
        "read": True,
        "attachments": []
    }

    email_storage["sent"].append(email)
    _save_storage()

    return json.dumps({
        "success": True,
        "id": email_id,
        "to": to_list,
        "subject": subject,
        "message": "Email sent successfully"
    })


@mcp.tool()
def search_emails(query: str, folder: Optional[str] = None) -> str:
    """Search emails by subject, body, sender, or recipient.

    Args:
        query: Search query
        folder: Optional folder to search in (searches all if not specified)

    Returns:
        JSON string with matching emails
    """
    query_lower = query.lower()
    matching_emails = []

    folders_to_search = [folder] if folder else email_storage.keys()

    for folder_name in folders_to_search:
        if folder_name not in email_storage:
            continue

        for email in email_storage[folder_name]:
            # Search in subject, body, from, and to fields
            if (query_lower in email["subject"].lower() or
                query_lower in email["body"].lower() or
                query_lower in email["from"].lower() or
                any(query_lower in addr.lower() for addr in email["to"])):

                matching_emails.append({
                    "id": email["id"],
                    "from": email["from"],
                    "to": email["to"],
                    "subject": email["subject"],
                    "date": email["date"],
                    "folder": folder_name,
                    "snippet": email["body"][:100] + "..." if len(email["body"]) > 100 else email["body"]
                })

    return json.dumps({
        "query": query,
        "results": sorted(matching_emails, key=lambda x: x["date"], reverse=True),
        "count": len(matching_emails)
    }, indent=2)


@mcp.tool()
def save_draft(to: str, subject: str, body: str, cc: Optional[str] = None) -> str:
    """Save an email as a draft.

    Args:
        to: Recipient email address(es), comma-separated
        subject: Email subject
        body: Email body
        cc: Optional CC recipients, comma-separated

    Returns:
        JSON string with success message
    """
    email_id = str(uuid.uuid4())
    now = datetime.now().isoformat()

    to_list = [addr.strip() for addr in to.split(",")]
    cc_list = []
    if cc:
        cc_list = [addr.strip() for addr in cc.split(",")]

    email = {
        "id": email_id,
        "from": "user@doitall.com",
        "to": to_list,
        "cc": cc_list,
        "subject": subject,
        "body": body,
        "date": now,
        "read": False,
        "attachments": []
    }

    email_storage["drafts"].append(email)
    _save_storage()

    return json.dumps({
        "success": True,
        "id": email_id,
        "message": "Draft saved successfully"
    })


@mcp.tool()
def delete_email(email_id: str) -> str:
    """Move an email to trash or permanently delete if already in trash.

    Args:
        email_id: Email ID

    Returns:
        JSON string with success message or error
    """
    # Search in all folders
    for folder, emails in email_storage.items():
        for i, email in enumerate(emails):
            if email["id"] == email_id:
                if folder == "trash":
                    # Permanently delete
                    emails.pop(i)
                    _save_storage()
                    return json.dumps({
                        "success": True,
                        "message": "Email permanently deleted"
                    })
                else:
                    # Move to trash
                    emails.pop(i)
                    email_storage["trash"].append(email)
                    _save_storage()
                    return json.dumps({
                        "success": True,
                        "message": "Email moved to trash"
                    })

    return json.dumps({"error": f"Email not found: {email_id}"})


# Initialize storage on import
_initialize_storage()
