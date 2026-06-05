"""
ConversAudit - Preprocessing Module
Tokenizes messages, segments conversations, and identifies sender roles.
"""

import re
import logging
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Role Detection
# ---------------------------------------------------------------------------

AGENT_ROLE_KEYWORDS = {"agent", "sales", "rep", "executive", "advisor", "consultant"}
CUSTOMER_ROLE_KEYWORDS = {"customer", "client", "user", "buyer", "lead"}


def resolve_role(role: str, sender: str) -> str:
    """Determine canonical role: 'agent' or 'customer'.

    First checks the role column, falls back to parsing the sender name.
    """
    role_lower = str(role).strip().lower()
    if role_lower in {"agent", "sales_agent", "agent_rep"}:
        return "agent"
    if role_lower in {"customer", "client", "user"}:
        return "customer"

    # Heuristic fallback: look for agent/customer keywords in role or sender name
    combined = (role_lower + " " + str(sender).lower()).split()
    if any(kw in combined for kw in AGENT_ROLE_KEYWORDS):
        return "agent"
    if any(kw in combined for kw in CUSTOMER_ROLE_KEYWORDS):
        return "customer"

    return "unknown"


# ---------------------------------------------------------------------------
# Simple Tokenizer (no heavy NLP dependency here; spaCy used in nlp module)
# ---------------------------------------------------------------------------

SENT_SPLIT_PATTERN = re.compile(r"(?<=[.!?])\s+")
WORD_PATTERN = re.compile(r"\b[a-z']+\b")


def tokenize_words(text: str) -> List[str]:
    """Return list of word tokens (lowercase, alpha only)."""
    return WORD_PATTERN.findall(text.lower())


def segment_sentences(text: str) -> List[str]:
    """Split message text into sentences."""
    if not text:
        return []
    sentences = SENT_SPLIT_PATTERN.split(text.strip())
    return [s.strip() for s in sentences if s.strip()]


# ---------------------------------------------------------------------------
# Conversation Segmentation
# ---------------------------------------------------------------------------

def preprocess_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Add preprocessing columns to the raw ingested DataFrame.

    Adds:
      - `resolved_role`  : 'agent' | 'customer' | 'unknown'
      - `tokens`         : list of word tokens for the message
      - `sentences`      : list of sentence segments
      - `msg_length`     : character count of the normalized message
      - `word_count`     : number of word tokens
    """
    df = df.copy()
    df["resolved_role"] = df.apply(
        lambda row: resolve_role(row.get("role", ""), row.get("sender", "")), axis=1
    )
    df["tokens"] = df["message"].apply(tokenize_words)
    df["sentences"] = df["message"].apply(segment_sentences)
    df["msg_length"] = df["message"].apply(len)
    df["word_count"] = df["tokens"].apply(len)
    logger.info(f"Preprocessed {len(df)} messages.")
    return df


def group_by_conversation(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Return a dict mapping conversation_id → its DataFrame (sorted by timestamp)."""
    if "timestamp" in df.columns:
        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        df = df.sort_values(["conversation_id", "timestamp"])

    groups = {}
    for conv_id, group in df.groupby("conversation_id"):
        groups[str(conv_id)] = group.reset_index(drop=True)
    return groups


def compute_conversation_stats(conv_df: pd.DataFrame) -> Dict:
    """Compute basic statistics for a single conversation DataFrame."""
    agent_msgs = conv_df[conv_df["resolved_role"] == "agent"]
    customer_msgs = conv_df[conv_df["resolved_role"] == "customer"]

    total_messages = len(conv_df)
    agent_message_count = len(agent_msgs)
    customer_message_count = len(customer_msgs)

    agent_words = agent_msgs["word_count"].sum() if len(agent_msgs) else 0
    customer_words = customer_msgs["word_count"].sum() if len(customer_msgs) else 0
    avg_agent_msg_length = agent_msgs["msg_length"].mean() if len(agent_msgs) else 0

    # Conversation turns: count back-and-forth exchanges
    roles_seq = conv_df["resolved_role"].tolist()
    turns = sum(
        1 for i in range(1, len(roles_seq)) if roles_seq[i] != roles_seq[i - 1]
    )

    return {
        "total_messages": int(total_messages),
        "agent_message_count": int(agent_message_count),
        "customer_message_count": int(customer_message_count),
        "agent_word_count": int(agent_words),
        "customer_word_count": int(customer_words),
        "avg_agent_msg_length": round(float(avg_agent_msg_length), 2),
        "conversation_turns": int(turns),
    }


if __name__ == "__main__":
    import sys
    import json as json_lib
    from ingestion import ingest

    logging.basicConfig(level=logging.INFO)
    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_transcripts"
    raw = ingest(path)
    processed = preprocess_dataframe(raw)
    groups = group_by_conversation(processed)

    for conv_id, conv_df in list(groups.items())[:2]:
        print(f"\n=== {conv_id} ===")
        print(conv_df[["sender", "resolved_role", "word_count", "message"]].to_string())
        stats = compute_conversation_stats(conv_df)
        print("Stats:", json_lib.dumps(stats, indent=2))
