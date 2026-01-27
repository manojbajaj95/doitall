"""Chat MCP server for messaging and conversation operations."""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

from fastmcp import FastMCP

from world.config import CHAT_DATA_DIR

# Initialize FastMCP server
mcp = FastMCP("Chat Server")

# In-memory chat storage
conversation_storage: Dict[str, Dict[str, Any]] = {}


def _initialize_storage():
    """Initialize conversation storage."""
    global conversation_storage

    # Load from disk if exists
    storage_file = CHAT_DATA_DIR / "conversation_storage.json"
    if storage_file.exists():
        with open(storage_file, "r") as f:
            conversation_storage = json.load(f)
    else:
        # Initialize with empty storage
        conversation_storage = {}
        _save_storage()


def _save_storage():
    """Save conversation storage to disk."""
    storage_file = CHAT_DATA_DIR / "conversation_storage.json"
    with open(storage_file, "w") as f:
        json.dump(conversation_storage, f, indent=2)


@mcp.tool()
def list_conversations() -> str:
    """List all conversations.

    Returns:
        JSON string with list of all conversations
    """
    conversations = []
    for conv_id, conv_info in conversation_storage.items():
        messages = conv_info["messages"]
        last_message = messages[-1] if messages else None

        conversations.append({
            "id": conv_id,
            "title": conv_info["title"],
            "participants": conv_info["participants"],
            "message_count": len(messages),
            "last_message": {
                "text": last_message["content"][:50] + "..." if last_message and len(last_message["content"]) > 50 else last_message["content"] if last_message else "",
                "timestamp": last_message["timestamp"] if last_message else conv_info["created"]
            } if last_message else None,
            "created": conv_info["created"]
        })

    return json.dumps({
        "conversations": sorted(conversations, key=lambda x: x["last_message"]["timestamp"] if x["last_message"] else x["created"], reverse=True),
        "count": len(conversations)
    }, indent=2)


@mcp.tool()
def get_conversation(conversation_id: str) -> str:
    """Get all messages in a conversation.

    Args:
        conversation_id: Conversation ID

    Returns:
        JSON string with conversation messages or error
    """
    if conversation_id not in conversation_storage:
        return json.dumps({"error": f"Conversation not found: {conversation_id}"})

    conv = conversation_storage[conversation_id]
    return json.dumps({
        "id": conversation_id,
        "title": conv["title"],
        "participants": conv["participants"],
        "messages": conv["messages"],
        "created": conv["created"],
        "message_count": len(conv["messages"])
    }, indent=2)


@mcp.tool()
def create_conversation(title: str, participants: str) -> str:
    """Create a new conversation.

    Args:
        title: Conversation title
        participants: Comma-separated list of participant names/IDs

    Returns:
        JSON string with created conversation info
    """
    conv_id = str(uuid.uuid4())
    now = datetime.now().isoformat()

    participant_list = [p.strip() for p in participants.split(",")]

    conversation_storage[conv_id] = {
        "title": title,
        "participants": participant_list,
        "messages": [],
        "created": now
    }

    _save_storage()

    return json.dumps({
        "success": True,
        "id": conv_id,
        "title": title,
        "participants": participant_list,
        "message": f"Conversation created successfully: {title}"
    })


@mcp.tool()
def send_message(conversation_id: str, content: str, sender: Optional[str] = None) -> str:
    """Send a message in a conversation.

    Args:
        conversation_id: Conversation ID
        content: Message content
        sender: Optional sender name/ID (defaults to "user")

    Returns:
        JSON string with success message or error
    """
    if conversation_id not in conversation_storage:
        return json.dumps({"error": f"Conversation not found: {conversation_id}"})

    message_id = str(uuid.uuid4())
    now = datetime.now().isoformat()

    message = {
        "id": message_id,
        "sender": sender or "user",
        "content": content,
        "timestamp": now
    }

    conversation_storage[conversation_id]["messages"].append(message)
    _save_storage()

    return json.dumps({
        "success": True,
        "conversation_id": conversation_id,
        "message_id": message_id,
        "message": "Message sent successfully"
    })


@mcp.tool()
def search_messages(query: str, conversation_id: Optional[str] = None) -> str:
    """Search messages by content.

    Args:
        query: Search query
        conversation_id: Optional conversation ID to search within

    Returns:
        JSON string with matching messages
    """
    query_lower = query.lower()
    matching_messages = []

    conversations_to_search = {conversation_id: conversation_storage[conversation_id]} if conversation_id and conversation_id in conversation_storage else conversation_storage

    for conv_id, conv_info in conversations_to_search.items():
        for message in conv_info["messages"]:
            if query_lower in message["content"].lower():
                matching_messages.append({
                    "conversation_id": conv_id,
                    "conversation_title": conv_info["title"],
                    "message_id": message["id"],
                    "sender": message["sender"],
                    "content": message["content"],
                    "timestamp": message["timestamp"]
                })

    return json.dumps({
        "query": query,
        "results": sorted(matching_messages, key=lambda x: x["timestamp"], reverse=True),
        "count": len(matching_messages)
    }, indent=2)


@mcp.tool()
def delete_conversation(conversation_id: str) -> str:
    """Delete a conversation and all its messages.

    Args:
        conversation_id: Conversation ID

    Returns:
        JSON string with success message or error
    """
    if conversation_id not in conversation_storage:
        return json.dumps({"error": f"Conversation not found: {conversation_id}"})

    title = conversation_storage[conversation_id]["title"]
    del conversation_storage[conversation_id]

    _save_storage()

    return json.dumps({
        "success": True,
        "id": conversation_id,
        "message": f"Conversation deleted successfully: {title}"
    })


# Initialize storage on import
_initialize_storage()
