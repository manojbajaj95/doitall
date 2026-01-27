"""Files MCP server for file management operations."""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from fastmcp import FastMCP

from world.config import FILES_DATA_DIR

# Initialize FastMCP server
mcp = FastMCP("Files Server")

# In-memory file storage (simulated filesystem)
file_storage: Dict[str, Dict[str, Any]] = {}


def _initialize_storage():
    """Initialize file storage with example files."""
    global file_storage

    # Load from disk if exists
    storage_file = FILES_DATA_DIR / "file_storage.json"
    if storage_file.exists():
        with open(storage_file, "r") as f:
            file_storage = json.load(f)
    else:
        # Initialize with empty storage
        file_storage = {
            "/": {
                "type": "directory",
                "created": datetime.now().isoformat(),
                "modified": datetime.now().isoformat(),
            }
        }
        _save_storage()


def _save_storage():
    """Save file storage to disk."""
    storage_file = FILES_DATA_DIR / "file_storage.json"
    with open(storage_file, "w") as f:
        json.dump(file_storage, f, indent=2)


def _normalize_path(path: str) -> str:
    """Normalize file path."""
    if not path.startswith("/"):
        path = "/" + path
    return path


def _get_parent_path(path: str) -> str:
    """Get parent directory path."""
    parts = path.rstrip("/").split("/")
    if len(parts) <= 1:
        return "/"
    return "/".join(parts[:-1]) or "/"


@mcp.tool()
def list_files(path: str = "/") -> str:
    """List all files and directories in the specified path.

    Args:
        path: Directory path to list (default: "/")

    Returns:
        JSON string with list of files and directories
    """
    path = _normalize_path(path)

    if path not in file_storage:
        return json.dumps({"error": f"Directory not found: {path}"})

    if file_storage[path]["type"] != "directory":
        return json.dumps({"error": f"Not a directory: {path}"})

    # Find all files in this directory
    files = []
    for file_path, file_info in file_storage.items():
        if file_path == path:
            continue
        if _get_parent_path(file_path) == path:
            files.append({
                "name": file_path.split("/")[-1],
                "path": file_path,
                "type": file_info["type"],
                "size": file_info.get("size", 0),
                "created": file_info["created"],
                "modified": file_info["modified"],
            })

    return json.dumps({
        "path": path,
        "files": sorted(files, key=lambda x: (x["type"] == "file", x["name"]))
    }, indent=2)


@mcp.tool()
def read_file(file_path: str) -> str:
    """Read content of a file.

    Args:
        file_path: Path to the file to read

    Returns:
        File content as string or error message
    """
    file_path = _normalize_path(file_path)

    if file_path not in file_storage:
        return json.dumps({"error": f"File not found: {file_path}"})

    if file_storage[file_path]["type"] != "file":
        return json.dumps({"error": f"Not a file: {file_path}"})

    return json.dumps({
        "path": file_path,
        "content": file_storage[file_path]["content"],
        "size": file_storage[file_path]["size"],
        "modified": file_storage[file_path]["modified"],
    }, indent=2)


@mcp.tool()
def write_file(file_path: str, content: str) -> str:
    """Write content to a file. Creates the file if it doesn't exist.

    Args:
        file_path: Path to the file to write
        content: Content to write to the file

    Returns:
        Success message or error
    """
    file_path = _normalize_path(file_path)

    # Ensure parent directory exists
    parent_path = _get_parent_path(file_path)
    if parent_path not in file_storage:
        return json.dumps({"error": f"Parent directory not found: {parent_path}"})

    # Create or update file
    now = datetime.now().isoformat()
    file_storage[file_path] = {
        "type": "file",
        "content": content,
        "size": len(content),
        "created": file_storage.get(file_path, {}).get("created", now),
        "modified": now,
    }

    _save_storage()

    return json.dumps({
        "success": True,
        "path": file_path,
        "size": len(content),
        "message": f"File written successfully: {file_path}"
    })


@mcp.tool()
def search_files(query: str, path: str = "/") -> str:
    """Search for files by name or content.

    Args:
        query: Search query (searches in file names and content)
        path: Directory path to search in (default: "/")

    Returns:
        JSON string with list of matching files
    """
    path = _normalize_path(path)
    query_lower = query.lower()

    matching_files = []

    for file_path, file_info in file_storage.items():
        if file_info["type"] != "file":
            continue

        # Check if path is under search path
        if not file_path.startswith(path):
            continue

        # Search in file name
        if query_lower in file_path.lower():
            matching_files.append({
                "path": file_path,
                "match_type": "name",
                "size": file_info["size"],
                "modified": file_info["modified"],
            })
            continue

        # Search in file content
        if query_lower in file_info.get("content", "").lower():
            matching_files.append({
                "path": file_path,
                "match_type": "content",
                "size": file_info["size"],
                "modified": file_info["modified"],
            })

    return json.dumps({
        "query": query,
        "search_path": path,
        "results": matching_files,
        "count": len(matching_files)
    }, indent=2)


@mcp.tool()
def create_directory(path: str) -> str:
    """Create a new directory.

    Args:
        path: Path to the directory to create

    Returns:
        Success message or error
    """
    path = _normalize_path(path)

    if path in file_storage:
        return json.dumps({"error": f"Path already exists: {path}"})

    # Ensure parent directory exists
    parent_path = _get_parent_path(path)
    if parent_path not in file_storage:
        return json.dumps({"error": f"Parent directory not found: {parent_path}"})

    # Create directory
    now = datetime.now().isoformat()
    file_storage[path] = {
        "type": "directory",
        "created": now,
        "modified": now,
    }

    _save_storage()

    return json.dumps({
        "success": True,
        "path": path,
        "message": f"Directory created successfully: {path}"
    })


# Initialize storage on import
_initialize_storage()
