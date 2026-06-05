"""
ConversAudit - Data Ingestion Module
Handles loading and normalizing WhatsApp/chat transcripts from CSV or JSON.
"""

import os
import re
import json
import logging
import pandas as pd
from pathlib import Path
from typing import Union, List

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Text Normalization Utilities
# ---------------------------------------------------------------------------

URL_PATTERN = re.compile(
    r"http[s]?://(?:[a-zA-Z]|[0-9]|[$\-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
)
SPECIAL_CHAR_PATTERN = re.compile(r"[^\w\s'.,!?-]")
WHITESPACE_PATTERN = re.compile(r"\s+")
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F1E0-\U0001F1FF"
    "\U00002700-\U000027BF"
    "\U0001F900-\U0001F9FF"
    "]+",
    flags=re.UNICODE,
)


def normalize_text(text: str) -> str:
    """Clean and normalize a single message string."""
    if not isinstance(text, str):
        return ""
    text = URL_PATTERN.sub(" ", text)           # Remove URLs
    text = EMOJI_PATTERN.sub(" ", text)         # Remove emojis
    text = SPECIAL_CHAR_PATTERN.sub(" ", text)  # Remove special chars
    text = WHITESPACE_PATTERN.sub(" ", text)    # Collapse whitespace
    return text.strip().lower()


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------

REQUIRED_COLUMNS = {"conversation_id", "sender", "role", "message"}


def _validate_dataframe(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """Ensure all required columns are present; add defaults if needed."""
    missing = REQUIRED_COLUMNS - set(df.columns)
    if "conversation_id" in missing:
        raise ValueError(f"[{source}] Missing required column: 'conversation_id'")
    if "message" in missing:
        raise ValueError(f"[{source}] Missing required column: 'message'")
    if "sender" in missing:
        df["sender"] = "unknown"
    if "role" in missing:
        df["role"] = "unknown"
    if "timestamp" not in df.columns:
        df["timestamp"] = pd.NaT
    return df


def load_csv(filepath: str) -> pd.DataFrame:
    """Load a CSV transcript file and return a normalized DataFrame."""
    logger.info(f"Loading CSV: {filepath}")
    df = pd.read_csv(filepath, dtype=str)
    df = _validate_dataframe(df, filepath)
    df["message_raw"] = df["message"].copy()
    df["message"] = df["message"].apply(normalize_text)
    df["role"] = df["role"].str.strip().str.lower()
    df["sender"] = df["sender"].str.strip()
    df["source_file"] = Path(filepath).name
    logger.info(f"Loaded {len(df)} messages from {filepath}")
    return df


def load_json(filepath: str) -> pd.DataFrame:
    """Load a JSON transcript file and return a normalized DataFrame.

    Supports two formats:
      1. List of conversation objects: [{conversation_id, messages: [...]}, ...]
      2. Flat list of message objects: [{conversation_id, sender, role, message, ...}, ...]
    """
    logger.info(f"Loading JSON: {filepath}")
    with open(filepath, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    if not isinstance(data, list):
        raise ValueError(f"[{filepath}] JSON root must be a list.")

    rows = []
    for item in data:
        # Nested format: conversation with messages array
        if "messages" in item:
            conv_id = item.get("conversation_id", "UNKNOWN")
            for msg in item["messages"]:
                row = {
                    "conversation_id": conv_id,
                    "timestamp": msg.get("timestamp"),
                    "sender": msg.get("sender", "unknown"),
                    "role": msg.get("role", "unknown"),
                    "message": msg.get("message", ""),
                }
                rows.append(row)
        else:
            # Flat format
            rows.append(item)

    df = pd.DataFrame(rows)
    df = _validate_dataframe(df, filepath)
    df["message_raw"] = df["message"].copy()
    df["message"] = df["message"].apply(normalize_text)
    df["role"] = df["role"].str.strip().str.lower()
    df["sender"] = df["sender"].str.strip()
    df["source_file"] = Path(filepath).name
    logger.info(f"Loaded {len(df)} messages from {filepath}")
    return df


def load_transcript(filepath: str) -> pd.DataFrame:
    """Auto-detect format and load a single transcript file."""
    ext = Path(filepath).suffix.lower()
    if ext == ".csv":
        return load_csv(filepath)
    elif ext == ".json":
        return load_json(filepath)
    else:
        raise ValueError(f"Unsupported file format: {ext}. Use .csv or .json")


def load_directory(dirpath: str) -> pd.DataFrame:
    """Load all CSV and JSON transcript files from a directory.

    Returns a combined DataFrame of all conversations.
    """
    dirpath = Path(dirpath)
    if not dirpath.is_dir():
        raise FileNotFoundError(f"Directory not found: {dirpath}")

    files = list(dirpath.glob("*.csv")) + list(dirpath.glob("*.json"))
    if not files:
        raise FileNotFoundError(f"No CSV or JSON files found in: {dirpath}")

    frames = []
    for f in sorted(files):
        try:
            frames.append(load_transcript(str(f)))
        except Exception as exc:
            logger.warning(f"Skipping {f.name}: {exc}")

    if not frames:
        raise RuntimeError("No valid transcript files could be loaded.")

    combined = pd.concat(frames, ignore_index=True)
    logger.info(
        f"Total messages loaded: {len(combined)} across "
        f"{combined['conversation_id'].nunique()} conversations"
    )
    return combined


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def ingest(input_path: str) -> pd.DataFrame:
    """Entry point: accepts a file or directory path and returns a DataFrame."""
    p = Path(input_path)
    if p.is_dir():
        return load_directory(input_path)
    elif p.is_file():
        return load_transcript(input_path)
    else:
        raise FileNotFoundError(f"Path not found: {input_path}")


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_transcripts"
    df = ingest(path)
    print(df[["conversation_id", "sender", "role", "message"]].head(20).to_string())
