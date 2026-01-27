"""Shared utilities for generating fake data across all apps."""

from faker import Faker
from world.config import FAKE_DATA_SEED


# Initialize Faker with seed for reproducibility
fake = Faker()
if FAKE_DATA_SEED:
    Faker.seed(FAKE_DATA_SEED)


def generate_email_address(name: Optional[str] = None) -> str:
    """Generate a realistic email address.

    Args:
        name: Optional name to base email on

    Returns:
        Email address string
    """
    if name:
        # Create email from name
        parts = name.lower().split()
        if len(parts) >= 2:
            return f"{parts[0]}.{parts[1]}@{fake.free_email_domain()}"
        return f"{parts[0]}@{fake.free_email_domain()}"
    return fake.email()


def generate_phone_number() -> str:
    """Generate a realistic phone number."""
    return fake.phone_number()


def generate_company_name() -> str:
    """Generate a realistic company name."""
    return fake.company()


def generate_address() -> str:
    """Generate a realistic address."""
    return fake.address()


def generate_paragraph(sentences: int = 3) -> str:
    """Generate a paragraph of fake text.

    Args:
        sentences: Number of sentences

    Returns:
        Paragraph string
    """
    return " ".join(fake.sentences(sentences))


def generate_sentence() -> str:
    """Generate a single sentence."""
    return fake.sentence()


def generate_text(max_chars: int = 500) -> str:
    """Generate fake text up to max characters.

    Args:
        max_chars: Maximum characters

    Returns:
        Text string
    """
    return fake.text(max_chars)


def generate_name() -> str:
    """Generate a full name."""
    return fake.name()


def generate_job_title() -> str:
    """Generate a job title."""
    return fake.job()


def generate_url() -> str:
    """Generate a URL."""
    return fake.url()


def generate_date_between(start_date: str = "-30d", end_date: str = "today") -> str:
    """Generate a date between two dates.

    Args:
        start_date: Start date string (e.g., '-30d', '-1y')
        end_date: End date string (e.g., 'today', '+1y')

    Returns:
        ISO format date string
    """
    return fake.date_between(start_date=start_date, end_date=end_date).isoformat()


def generate_datetime_between(start_date: str = "-30d", end_date: str = "today") -> str:
    """Generate a datetime between two dates.

    Args:
        start_date: Start date string
        end_date: End date string

    Returns:
        ISO format datetime string
    """
    return fake.date_time_between(start_date=start_date, end_date=end_date).isoformat()


# Typing import
from typing import Optional
