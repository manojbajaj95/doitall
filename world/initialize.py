"""Initialize world data from dataset files."""

import json
from pathlib import Path
from typing import Dict, List, Any

from world.mcp_servers import docs_server, files_server, sheets_server


def load_dataset_file(domain: str, filename: str) -> str:
    """Load content from a dataset data file.

    Args:
        domain: Domain name (e.g., 'marketing', 'analytics')
        filename: Filename in the domain's data directory

    Returns:
        File content as string
    """
    file_path = Path(f"datasets/{domain}/data/{filename}")
    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    with open(file_path, "r") as f:
        return f.read()


def initialize_marketing_world():
    """Initialize world data for marketing domain."""
    print("Initializing marketing world data...")

    # Load product info and add to docs server
    product_info = load_dataset_file("marketing", "product_info.txt")
    create_document_tool = docs_server.mcp.get_tool("create_document")
    result = create_document_tool.fn(
        title="AquaPure Smart Bottle - Product Information",
        content=product_info,
        tags="product,marketing,aquapure,water-bottle"
    )
    print(f"  ✓ Created document: {json.loads(result)['title']}")

    # Load newsletter brief
    newsletter_brief = load_dataset_file("marketing", "newsletter_brief.txt")
    result = create_document_tool.fn(
        title="Fitness App Newsletter Brief",
        content=newsletter_brief,
        tags="newsletter,marketing,fitness,app"
    )
    print(f"  ✓ Created document: {json.loads(result)['title']}")

    # Load competitor info
    competitor_info = load_dataset_file("marketing", "competitor_info.txt")
    result = create_document_tool.fn(
        title="Meal Kit Delivery - Competitor Analysis Data",
        content=competitor_info,
        tags="competitors,marketing,meal-kit,analysis"
    )
    print(f"  ✓ Created document: {json.loads(result)['title']}")

    print("Marketing world data initialized successfully!")


def initialize_analytics_world():
    """Initialize world data for analytics domain."""
    print("Initializing analytics world data...")

    # Load CSV files and add to sheets server
    import csv
    from io import StringIO

    csv_files = [
        "sales_q4_2025.csv",
        "website_traffic.csv",
        "customer_survey.csv"
    ]

    create_sheet_tool = sheets_server.mcp.get_tool("create_sheet")

    for csv_file in csv_files:
        try:
            content = load_dataset_file("analytics", csv_file)
            # Parse CSV
            reader = csv.reader(StringIO(content))
            data = list(reader)

            # Create sheet
            result = create_sheet_tool.fn(
                name=csv_file.replace(".csv", "").replace("_", " ").title(),
                data=json.dumps(data)
            )
            print(f"  ✓ Created sheet: {json.loads(result)['name']}")
        except FileNotFoundError:
            print(f"  ⚠ Skipping {csv_file} (not found)")
            continue

    print("Analytics world data initialized successfully!")


def initialize_all_worlds():
    """Initialize world data for all domains."""
    print("\n" + "="*60)
    print("INITIALIZING WORLD DATA")
    print("="*60 + "\n")

    # Initialize marketing
    try:
        initialize_marketing_world()
    except Exception as e:
        print(f"Error initializing marketing world: {e}")

    print()

    # Initialize analytics
    try:
        initialize_analytics_world()
    except Exception as e:
        print(f"Error initializing analytics world: {e}")

    print("\n" + "="*60)
    print("WORLD INITIALIZATION COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    initialize_all_worlds()
