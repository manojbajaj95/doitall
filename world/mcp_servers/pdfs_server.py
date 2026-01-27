"""PDFs MCP server for PDF document operations."""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

from fastmcp import FastMCP

from world.config import PDFS_DATA_DIR

# Initialize FastMCP server
mcp = FastMCP("PDFs Server")

# In-memory PDF storage
pdf_storage: Dict[str, Dict[str, Any]] = {}


def _initialize_storage():
    """Initialize PDF storage."""
    global pdf_storage

    # Load from disk if exists
    storage_file = PDFS_DATA_DIR / "pdf_storage.json"
    if storage_file.exists():
        with open(storage_file, "r") as f:
            pdf_storage = json.load(f)
    else:
        # Initialize with empty storage
        pdf_storage = {}
        _save_storage()


def _save_storage():
    """Save PDF storage to disk."""
    storage_file = PDFS_DATA_DIR / "pdf_storage.json"
    with open(storage_file, "w") as f:
        json.dump(pdf_storage, f, indent=2)


@mcp.tool()
def list_pdfs() -> str:
    """List all PDF documents in the system.

    Returns:
        JSON string with list of all PDFs
    """
    pdfs = []
    for pdf_id, pdf_info in pdf_storage.items():
        pdfs.append({
            "id": pdf_id,
            "title": pdf_info["title"],
            "filename": pdf_info["filename"],
            "pages": pdf_info["pages"],
            "size_kb": pdf_info["size_kb"],
            "created": pdf_info["created"],
            "modified": pdf_info["modified"],
            "tags": pdf_info.get("tags", []),
        })

    return json.dumps({
        "pdfs": sorted(pdfs, key=lambda x: x["modified"], reverse=True),
        "count": len(pdfs)
    }, indent=2)


@mcp.tool()
def get_pdf_text(pdf_id: str, page: Optional[int] = None) -> str:
    """Extract text content from a PDF document.

    Args:
        pdf_id: PDF document ID
        page: Optional specific page number (1-indexed), returns all pages if not specified

    Returns:
        JSON string with extracted text or error
    """
    if pdf_id not in pdf_storage:
        return json.dumps({"error": f"PDF not found: {pdf_id}"})

    pdf = pdf_storage[pdf_id]
    page_contents = pdf["page_contents"]

    if page is not None:
        if page < 1 or page > len(page_contents):
            return json.dumps({"error": f"Invalid page number: {page}. PDF has {len(page_contents)} pages."})

        return json.dumps({
            "pdf_id": pdf_id,
            "title": pdf["title"],
            "page": page,
            "text": page_contents[page - 1]
        }, indent=2)
    else:
        # Return all pages
        return json.dumps({
            "pdf_id": pdf_id,
            "title": pdf["title"],
            "pages": [
                {"page_number": i + 1, "text": content}
                for i, content in enumerate(page_contents)
            ],
            "total_pages": len(page_contents)
        }, indent=2)


@mcp.tool()
def search_pdfs(query: str) -> str:
    """Search PDF documents by title, content, or tags.

    Args:
        query: Search query

    Returns:
        JSON string with matching PDFs
    """
    query_lower = query.lower()
    matching_pdfs = []

    for pdf_id, pdf_info in pdf_storage.items():
        matches = []

        # Search in title
        if query_lower in pdf_info["title"].lower():
            matches.append("title")

        # Search in filename
        if query_lower in pdf_info["filename"].lower():
            matches.append("filename")

        # Search in tags
        if any(query_lower in tag.lower() for tag in pdf_info.get("tags", [])):
            matches.append("tags")

        # Search in content (all pages)
        page_matches = []
        for page_num, content in enumerate(pdf_info["page_contents"], 1):
            if query_lower in content.lower():
                # Find snippet around match
                content_lower = content.lower()
                match_pos = content_lower.find(query_lower)
                start = max(0, match_pos - 50)
                end = min(len(content), match_pos + 50)
                snippet = "..." + content[start:end] + "..."

                page_matches.append({
                    "page": page_num,
                    "snippet": snippet
                })

        if page_matches:
            matches.append("content")
            matching_pdfs.append({
                "id": pdf_id,
                "title": pdf_info["title"],
                "filename": pdf_info["filename"],
                "match_types": matches,
                "page_matches": page_matches[:3],  # Limit to first 3 matches
                "total_page_matches": len(page_matches)
            })
        elif matches:
            matching_pdfs.append({
                "id": pdf_id,
                "title": pdf_info["title"],
                "filename": pdf_info["filename"],
                "match_types": matches
            })

    return json.dumps({
        "query": query,
        "results": matching_pdfs,
        "count": len(matching_pdfs)
    }, indent=2)


@mcp.tool()
def add_pdf(title: str, filename: str, page_contents: str, tags: Optional[str] = None) -> str:
    """Add a new PDF document to the system.

    Args:
        title: PDF title
        filename: Original filename
        page_contents: JSON array of strings, each string is content of one page
        tags: Optional comma-separated tags

    Returns:
        JSON string with created PDF info
    """
    pdf_id = str(uuid.uuid4())
    now = datetime.now().isoformat()

    try:
        pages = json.loads(page_contents)
        if not isinstance(pages, list):
            return json.dumps({"error": "page_contents must be a JSON array of strings"})
    except json.JSONDecodeError:
        return json.dumps({"error": "Invalid page_contents format. Expected JSON array of strings."})

    tag_list = []
    if tags:
        tag_list = [tag.strip() for tag in tags.split(",")]

    # Estimate size (simplified)
    total_chars = sum(len(page) for page in pages)
    size_kb = round(total_chars / 1024, 2)

    pdf_storage[pdf_id] = {
        "title": title,
        "filename": filename,
        "pages": len(pages),
        "page_contents": pages,
        "size_kb": size_kb,
        "tags": tag_list,
        "created": now,
        "modified": now
    }

    _save_storage()

    return json.dumps({
        "success": True,
        "id": pdf_id,
        "title": title,
        "pages": len(pages),
        "message": f"PDF added successfully: {title}"
    })


@mcp.tool()
def get_pdf_metadata(pdf_id: str) -> str:
    """Get metadata about a PDF document without retrieving full content.

    Args:
        pdf_id: PDF document ID

    Returns:
        JSON string with PDF metadata or error
    """
    if pdf_id not in pdf_storage:
        return json.dumps({"error": f"PDF not found: {pdf_id}"})

    pdf = pdf_storage[pdf_id]
    return json.dumps({
        "id": pdf_id,
        "title": pdf["title"],
        "filename": pdf["filename"],
        "pages": pdf["pages"],
        "size_kb": pdf["size_kb"],
        "tags": pdf.get("tags", []),
        "created": pdf["created"],
        "modified": pdf["modified"]
    }, indent=2)


@mcp.tool()
def delete_pdf(pdf_id: str) -> str:
    """Delete a PDF document.

    Args:
        pdf_id: PDF document ID

    Returns:
        JSON string with success message or error
    """
    if pdf_id not in pdf_storage:
        return json.dumps({"error": f"PDF not found: {pdf_id}"})

    title = pdf_storage[pdf_id]["title"]
    del pdf_storage[pdf_id]

    _save_storage()

    return json.dumps({
        "success": True,
        "id": pdf_id,
        "message": f"PDF deleted successfully: {title}"
    })


# Initialize storage on import
_initialize_storage()
