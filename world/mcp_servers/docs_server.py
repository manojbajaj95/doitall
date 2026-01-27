"""Docs MCP server for document management operations."""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

from fastmcp import FastMCP

from world.config import DOCS_DATA_DIR

# Initialize FastMCP server
mcp = FastMCP("Docs Server")

# In-memory document storage
document_storage: Dict[str, Dict[str, Any]] = {}


def _initialize_storage():
    """Initialize document storage with example documents."""
    global document_storage

    # Load from disk if exists
    storage_file = DOCS_DATA_DIR / "doc_storage.json"
    if storage_file.exists():
        with open(storage_file, "r") as f:
            document_storage = json.load(f)
    else:
        # Initialize with empty storage
        document_storage = {}
        _save_storage()


def _save_storage():
    """Save document storage to disk."""
    storage_file = DOCS_DATA_DIR / "doc_storage.json"
    with open(storage_file, "w") as f:
        json.dump(document_storage, f, indent=2)


@mcp.tool()
def list_documents() -> str:
    """List all documents in the system.

    Returns:
        JSON string with list of all documents
    """
    documents = []
    for doc_id, doc_info in document_storage.items():
        documents.append({
            "id": doc_id,
            "title": doc_info["title"],
            "created": doc_info["created"],
            "modified": doc_info["modified"],
            "size": len(doc_info["content"]),
            "tags": doc_info.get("tags", []),
        })

    return json.dumps({
        "documents": sorted(documents, key=lambda x: x["modified"], reverse=True),
        "count": len(documents)
    }, indent=2)


@mcp.tool()
def get_document(doc_id: str) -> str:
    """Get full content of a specific document.

    Args:
        doc_id: Document ID

    Returns:
        JSON string with document content or error
    """
    if doc_id not in document_storage:
        return json.dumps({"error": f"Document not found: {doc_id}"})

    doc = document_storage[doc_id]
    return json.dumps({
        "id": doc_id,
        "title": doc["title"],
        "content": doc["content"],
        "created": doc["created"],
        "modified": doc["modified"],
        "tags": doc.get("tags", []),
        "metadata": doc.get("metadata", {}),
    }, indent=2)


@mcp.tool()
def create_document(title: str, content: str, tags: Optional[str] = None) -> str:
    """Create a new document.

    Args:
        title: Document title
        content: Document content
        tags: Optional comma-separated tags

    Returns:
        JSON string with created document info
    """
    doc_id = str(uuid.uuid4())
    now = datetime.now().isoformat()

    tag_list = []
    if tags:
        tag_list = [tag.strip() for tag in tags.split(",")]

    document_storage[doc_id] = {
        "title": title,
        "content": content,
        "created": now,
        "modified": now,
        "tags": tag_list,
        "metadata": {}
    }

    _save_storage()

    return json.dumps({
        "success": True,
        "id": doc_id,
        "title": title,
        "message": f"Document created successfully: {title}"
    })


@mcp.tool()
def update_document(doc_id: str, title: Optional[str] = None, content: Optional[str] = None, tags: Optional[str] = None) -> str:
    """Update an existing document.

    Args:
        doc_id: Document ID
        title: Optional new title
        content: Optional new content
        tags: Optional comma-separated tags

    Returns:
        JSON string with success message or error
    """
    if doc_id not in document_storage:
        return json.dumps({"error": f"Document not found: {doc_id}"})

    doc = document_storage[doc_id]

    if title is not None:
        doc["title"] = title

    if content is not None:
        doc["content"] = content

    if tags is not None:
        doc["tags"] = [tag.strip() for tag in tags.split(",")]

    doc["modified"] = datetime.now().isoformat()

    _save_storage()

    return json.dumps({
        "success": True,
        "id": doc_id,
        "message": f"Document updated successfully: {doc['title']}"
    })


@mcp.tool()
def search_documents(query: str) -> str:
    """Search documents by title, content, or tags.

    Args:
        query: Search query

    Returns:
        JSON string with matching documents
    """
    query_lower = query.lower()
    matching_docs = []

    for doc_id, doc_info in document_storage.items():
        # Search in title
        if query_lower in doc_info["title"].lower():
            matching_docs.append({
                "id": doc_id,
                "title": doc_info["title"],
                "match_type": "title",
                "modified": doc_info["modified"],
                "snippet": doc_info["content"][:200] + "..." if len(doc_info["content"]) > 200 else doc_info["content"]
            })
            continue

        # Search in content
        if query_lower in doc_info["content"].lower():
            # Find snippet around match
            content_lower = doc_info["content"].lower()
            match_pos = content_lower.find(query_lower)
            start = max(0, match_pos - 100)
            end = min(len(doc_info["content"]), match_pos + 100)
            snippet = "..." + doc_info["content"][start:end] + "..."

            matching_docs.append({
                "id": doc_id,
                "title": doc_info["title"],
                "match_type": "content",
                "modified": doc_info["modified"],
                "snippet": snippet
            })
            continue

        # Search in tags
        if any(query_lower in tag.lower() for tag in doc_info.get("tags", [])):
            matching_docs.append({
                "id": doc_id,
                "title": doc_info["title"],
                "match_type": "tag",
                "modified": doc_info["modified"],
                "tags": doc_info["tags"]
            })

    return json.dumps({
        "query": query,
        "results": matching_docs,
        "count": len(matching_docs)
    }, indent=2)


@mcp.tool()
def delete_document(doc_id: str) -> str:
    """Delete a document.

    Args:
        doc_id: Document ID

    Returns:
        JSON string with success message or error
    """
    if doc_id not in document_storage:
        return json.dumps({"error": f"Document not found: {doc_id}"})

    title = document_storage[doc_id]["title"]
    del document_storage[doc_id]

    _save_storage()

    return json.dumps({
        "success": True,
        "id": doc_id,
        "message": f"Document deleted successfully: {title}"
    })


# Initialize storage on import
_initialize_storage()
