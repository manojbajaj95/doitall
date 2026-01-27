"""World configuration for MCP servers and data generation."""

import os
from pathlib import Path
from typing import Dict, List, Any

# World data storage paths
WORLD_DATA_DIR = Path(__file__).parent / "data"
WORLD_DATA_DIR.mkdir(exist_ok=True)

# Data subdirectories for each app
FILES_DATA_DIR = WORLD_DATA_DIR / "files"
DOCS_DATA_DIR = WORLD_DATA_DIR / "docs"
SHEETS_DATA_DIR = WORLD_DATA_DIR / "sheets"
EMAIL_DATA_DIR = WORLD_DATA_DIR / "email"
CALENDAR_DATA_DIR = WORLD_DATA_DIR / "calendar"
CHAT_DATA_DIR = WORLD_DATA_DIR / "chat"
PDFS_DATA_DIR = WORLD_DATA_DIR / "pdfs"

# Create all data directories
for data_dir in [FILES_DATA_DIR, DOCS_DATA_DIR, SHEETS_DATA_DIR,
                 EMAIL_DATA_DIR, CALENDAR_DATA_DIR, CHAT_DATA_DIR, PDFS_DATA_DIR]:
    data_dir.mkdir(parents=True, exist_ok=True)

# Fake data generation settings
FAKE_DATA_SEED = 42  # For reproducible data generation
CONSISTENCY_MODE = True  # Keep data consistent across runs

# MCP server settings
MCP_SERVERS_ENABLED = [
    "files",
    "docs",
    "sheets",
    "email",
    "calendar",
    "chat",
    "pdfs"
]

# Configuration for each MCP server
MCP_SERVER_CONFIG: Dict[str, Dict[str, Any]] = {
    "files": {
        "port": 8001,
        "data_dir": FILES_DATA_DIR,
        "max_file_size_mb": 10,
    },
    "docs": {
        "port": 8002,
        "data_dir": DOCS_DATA_DIR,
        "max_docs": 100,
    },
    "sheets": {
        "port": 8003,
        "data_dir": SHEETS_DATA_DIR,
        "max_sheets": 50,
    },
    "email": {
        "port": 8004,
        "data_dir": EMAIL_DATA_DIR,
        "max_emails": 200,
    },
    "calendar": {
        "port": 8005,
        "data_dir": CALENDAR_DATA_DIR,
        "max_events": 100,
    },
    "chat": {
        "port": 8006,
        "data_dir": CHAT_DATA_DIR,
        "max_conversations": 50,
    },
    "pdfs": {
        "port": 8007,
        "data_dir": PDFS_DATA_DIR,
        "max_pdfs": 50,
    },
}


def get_server_config(server_name: str) -> Dict[str, Any]:
    """Get configuration for a specific MCP server.

    Args:
        server_name: Name of the server (e.g., 'files', 'docs')

    Returns:
        Configuration dictionary for the server
    """
    if server_name not in MCP_SERVER_CONFIG:
        raise ValueError(f"Unknown server: {server_name}")

    return MCP_SERVER_CONFIG[server_name]


def get_all_server_configs() -> Dict[str, Dict[str, Any]]:
    """Get all MCP server configurations.

    Returns:
        Dictionary mapping server names to their configurations
    """
    return MCP_SERVER_CONFIG
