import hashlib
from datetime import datetime
from typing import Optional

def get_text_hash(text: str) -> str:
    """
    Returns a SHA-256 hash representation of text.
    """
    if not text:
        return ""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def normalize_timestamp(ts_str: Optional[str]) -> str:
    """
    Ensures input timestamps are in standardized ISO 8601 format.
    """
    if not ts_str:
        return datetime.now().isoformat()
    try:
        # Standardize strings (truncating nano-second resolution if needed)
        cleaned = ts_str.split(".")[0]
        # Parse and return ISO format
        dt = datetime.fromisoformat(cleaned)
        return dt.isoformat()
    except Exception:
        return datetime.now().isoformat()

def format_currency(amount: float) -> str:
    """
    Formats decimal values into currency strings.
    """
    return f"${amount:,.2f}"
