"""Sheets MCP server for spreadsheet operations."""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import re

from fastmcp import FastMCP

from world.config import SHEETS_DATA_DIR

# Initialize FastMCP server
mcp = FastMCP("Sheets Server")

# In-memory sheet storage
sheet_storage: Dict[str, Dict[str, Any]] = {}


def _initialize_storage():
    """Initialize sheet storage."""
    global sheet_storage

    # Load from disk if exists
    storage_file = SHEETS_DATA_DIR / "sheet_storage.json"
    if storage_file.exists():
        with open(storage_file, "r") as f:
            sheet_storage = json.load(f)
    else:
        # Initialize with empty storage
        sheet_storage = {}
        _save_storage()


def _save_storage():
    """Save sheet storage to disk."""
    storage_file = SHEETS_DATA_DIR / "sheet_storage.json"
    with open(storage_file, "w") as f:
        json.dump(sheet_storage, f, indent=2)


def _parse_range(range_str: str) -> tuple:
    """Parse A1 notation range (e.g., 'A1:B10' or 'A1')."""
    if ":" in range_str:
        start, end = range_str.split(":")
    else:
        start = end = range_str

    def parse_cell(cell):
        match = re.match(r"([A-Z]+)(\d+)", cell)
        if not match:
            raise ValueError(f"Invalid cell reference: {cell}")
        col_str, row_str = match.groups()
        # Convert column letters to index (A=0, B=1, ...)
        col = 0
        for char in col_str:
            col = col * 26 + (ord(char) - ord('A') + 1)
        col -= 1
        row = int(row_str) - 1
        return row, col

    start_row, start_col = parse_cell(start)
    end_row, end_col = parse_cell(end)

    return start_row, start_col, end_row, end_col


@mcp.tool()
def list_sheets() -> str:
    """List all spreadsheets in the system.

    Returns:
        JSON string with list of all spreadsheets
    """
    sheets = []
    for sheet_id, sheet_info in sheet_storage.items():
        rows = len(sheet_info["data"])
        cols = max(len(row) for row in sheet_info["data"]) if rows > 0 else 0

        sheets.append({
            "id": sheet_id,
            "name": sheet_info["name"],
            "rows": rows,
            "columns": cols,
            "created": sheet_info["created"],
            "modified": sheet_info["modified"],
        })

    return json.dumps({
        "sheets": sorted(sheets, key=lambda x: x["modified"], reverse=True),
        "count": len(sheets)
    }, indent=2)


@mcp.tool()
def get_sheet_data(sheet_id: str, range_notation: str = "A1:Z1000") -> str:
    """Get data from a spreadsheet range.

    Args:
        sheet_id: Spreadsheet ID
        range_notation: Range in A1 notation (e.g., 'A1:B10')

    Returns:
        JSON string with sheet data or error
    """
    if sheet_id not in sheet_storage:
        return json.dumps({"error": f"Sheet not found: {sheet_id}"})

    sheet = sheet_storage[sheet_id]

    try:
        start_row, start_col, end_row, end_col = _parse_range(range_notation)
    except ValueError as e:
        return json.dumps({"error": str(e)})

    # Extract data for the range
    result_data = []
    for row_idx in range(start_row, end_row + 1):
        if row_idx < len(sheet["data"]):
            row = sheet["data"][row_idx]
            result_row = []
            for col_idx in range(start_col, end_col + 1):
                if col_idx < len(row):
                    result_row.append(row[col_idx])
                else:
                    result_row.append("")
            result_data.append(result_row)
        else:
            result_data.append([""] * (end_col - start_col + 1))

    return json.dumps({
        "sheet_id": sheet_id,
        "sheet_name": sheet["name"],
        "range": range_notation,
        "data": result_data,
        "rows": len(result_data),
        "columns": len(result_data[0]) if result_data else 0
    }, indent=2)


@mcp.tool()
def create_sheet(name: str, data: Optional[str] = None) -> str:
    """Create a new spreadsheet.

    Args:
        name: Spreadsheet name
        data: Optional JSON array of arrays for initial data

    Returns:
        JSON string with created sheet info
    """
    sheet_id = str(uuid.uuid4())
    now = datetime.now().isoformat()

    initial_data = []
    if data:
        try:
            initial_data = json.loads(data)
        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid data format. Expected JSON array of arrays."})

    sheet_storage[sheet_id] = {
        "name": name,
        "data": initial_data,
        "created": now,
        "modified": now,
    }

    _save_storage()

    return json.dumps({
        "success": True,
        "id": sheet_id,
        "name": name,
        "message": f"Spreadsheet created successfully: {name}"
    })


@mcp.tool()
def update_sheet(sheet_id: str, range_notation: str, values: str) -> str:
    """Update cells in a spreadsheet.

    Args:
        sheet_id: Spreadsheet ID
        range_notation: Range in A1 notation (e.g., 'A1:B2')
        values: JSON array of arrays with new values

    Returns:
        JSON string with success message or error
    """
    if sheet_id not in sheet_storage:
        return json.dumps({"error": f"Sheet not found: {sheet_id}"})

    try:
        start_row, start_col, end_row, end_col = _parse_range(range_notation)
        new_values = json.loads(values)
    except ValueError as e:
        return json.dumps({"error": str(e)})
    except json.JSONDecodeError:
        return json.dumps({"error": "Invalid values format. Expected JSON array of arrays."})

    sheet = sheet_storage[sheet_id]

    # Ensure sheet has enough rows
    while len(sheet["data"]) <= end_row:
        sheet["data"].append([])

    # Update cells
    for row_offset, value_row in enumerate(new_values):
        row_idx = start_row + row_offset
        if row_idx > end_row:
            break

        # Ensure row has enough columns
        while len(sheet["data"][row_idx]) <= end_col:
            sheet["data"][row_idx].append("")

        for col_offset, value in enumerate(value_row):
            col_idx = start_col + col_offset
            if col_idx > end_col:
                break
            sheet["data"][row_idx][col_idx] = value

    sheet["modified"] = datetime.now().isoformat()
    _save_storage()

    return json.dumps({
        "success": True,
        "sheet_id": sheet_id,
        "range": range_notation,
        "message": "Sheet updated successfully"
    })


@mcp.tool()
def query_sheet(sheet_id: str, query: str) -> str:
    """Query/filter data in a spreadsheet.

    Args:
        sheet_id: Spreadsheet ID
        query: Search query (searches all cells)

    Returns:
        JSON string with matching rows
    """
    if sheet_id not in sheet_storage:
        return json.dumps({"error": f"Sheet not found: {sheet_id}"})

    sheet = sheet_storage[sheet_id]
    query_lower = query.lower()

    matching_rows = []
    for row_idx, row in enumerate(sheet["data"]):
        # Check if any cell in row contains query
        if any(query_lower in str(cell).lower() for cell in row):
            matching_rows.append({
                "row_index": row_idx + 1,  # 1-indexed for user display
                "data": row
            })

    return json.dumps({
        "sheet_id": sheet_id,
        "query": query,
        "results": matching_rows,
        "count": len(matching_rows)
    }, indent=2)


# Initialize storage on import
_initialize_storage()
