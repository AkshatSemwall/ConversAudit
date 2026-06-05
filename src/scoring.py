"""
ConversAudit - Rubric-Based Scoring Module
Applies configurable JSON rubrics to produce per-conversation scores.
"""

import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Rubric Loader
# ---------------------------------------------------------------------------

def load_rubric(rubric_path: str) -> Dict:
    """Load and return a rubric configuration from a JSON file."""
    with open(rubric_path, "r", encoding="utf-8") as fh:
        rubric = json.load(fh)
    logger.info(f"Rubric loaded: {rubric.get('rubric_name', rubric_path)}")
    return rubric


# ---------------------------------------------------------------------------
# Individual Scoring Functions
# ---------------------------------------------------------------------------

def _keyword_ratio_score(text: str, positive_kws: List[str], negative_kws: List[str]) -> float:
    """Score based on positive vs. negative keyword presence ratio.

    Returns a float in [0.0, 1.0].
    """
    if not text:
        return 0.0

    text_lower = text.lower()
    pos_hits = sum(1 for kw in positive_kws if re.search(r'\b' + re.escape(kw) + r'\b', text_lower))
    neg_hits = sum(1 for kw in negative_kws if re.search(r'\b' + re.escape(kw) + r'\b', text_lower))

    total = pos_hits + neg_hits
    if total == 0:
        # Neutral: give a base score of 0.5 when no keywords found
        return 0.5

    return round(pos_hits / total, 4)


def _phase_completion_score(text: str, phases: Dict[str, List[str]]) -> float:
    """Score protocol adherence by checking how many phases are covered.

    Each phase contributes equally. Returns float in [0.0, 1.0].
    """
    if not text or not phases:
        return 0.0

    text_lower = text.lower()
    phases_hit = 0
    for phase_name, keywords in phases.items():
        if any(re.search(r'\b' + re.escape(kw) + r'\b', text_lower) for kw in keywords):
            phases_hit += 1

    return round(phases_hit / len(phases), 4) if phases else 0.0


def _frequency_count_score(text: str, keywords: List[str], min_attempts: int = 2) -> float:
    """Score based on frequency of target keywords, normalized against min_attempts.

    Returns float in [0.0, 1.0] capped at 1.0.
    """
    if not text or not keywords:
        return 0.0

    text_lower = text.lower()
    count = sum(
        len(re.findall(r'\b' + re.escape(kw) + r'\b', text_lower))
        for kw in keywords
    )
    return round(min(count / max(min_attempts, 1), 1.0), 4)


# ---------------------------------------------------------------------------
# Per-Metric Scoring Dispatcher
# ---------------------------------------------------------------------------

def score_metric(agent_text: str, metric_cfg: Dict) -> Tuple[float, str]:
    """Apply scoring logic for a single rubric metric.

    Returns (raw_score: float, level: str) where level is 'low'|'medium'|'high'.
    """
    logic = metric_cfg.get("scoring_logic", "keyword_ratio")
    keywords = metric_cfg.get("keywords", {})

    if logic == "keyword_ratio":
        positive = keywords.get("positive", [])
        negative = keywords.get("negative", [])
        raw = _keyword_ratio_score(agent_text, positive, negative)

    elif logic == "phase_completion":
        # keywords is a dict of phases
        phases = {k: v for k, v in keywords.items()}
        raw = _phase_completion_score(agent_text, phases)

    elif logic == "frequency_count":
        positive = keywords.get("positive", [])
        min_att = metric_cfg.get("min_attempts", 2)
        raw = _frequency_count_score(agent_text, positive, min_att)

    else:
        logger.warning(f"Unknown scoring logic: {logic}. Defaulting to 0.5.")
        raw = 0.5

    threshold = metric_cfg.get("threshold", 0.6)
    if raw >= 0.75:
        level = "high"
    elif raw >= threshold:
        level = "medium"
    else:
        level = "low"

    return raw, level


# ---------------------------------------------------------------------------
# Conversation Scorer
# ---------------------------------------------------------------------------

def score_conversation(
    conv_df: pd.DataFrame,
    rubric: Dict,
    conversation_id: Optional[str] = None,
) -> Dict:
    """Score a single conversation DataFrame using the given rubric.

    Args:
        conv_df: DataFrame for one conversation with 'resolved_role' and 'message'.
        rubric: Parsed rubric configuration dict.
        conversation_id: Optional explicit conversation ID.

    Returns:
        Dict with per-metric scores, weighted total, level, and metadata.
    """
    conv_id = conversation_id or str(conv_df["conversation_id"].iloc[0])

    # Concatenate all agent messages into one block for scoring
    agent_msgs = conv_df[conv_df["resolved_role"] == "agent"]["message"]
    agent_text = " ".join(agent_msgs.fillna("").tolist())

    metrics = rubric.get("metrics", {})
    results = {
        "conversation_id": conv_id,
        "agent_message_count": len(agent_msgs),
        "metric_scores": {},
        "metric_levels": {},
    }

    weighted_sum = 0.0
    total_weight = 0.0

    for metric_name, metric_cfg in metrics.items():
        weight = float(metric_cfg.get("weight", 1.0))
        raw_score, level = score_metric(agent_text, metric_cfg)

        results["metric_scores"][metric_name] = raw_score
        results["metric_levels"][metric_name] = level

        weighted_sum += raw_score * weight
        total_weight += weight

    overall = round(weighted_sum / total_weight, 4) if total_weight > 0 else 0.0
    results["overall_score"] = overall

    # Determine overall rating label
    rating_tiers = rubric.get("overall_scoring", {})
    label = "Poor"
    for tier_name, tier_cfg in sorted(
        rating_tiers.items(), key=lambda x: x[1].get("min", 0), reverse=True
    ):
        if overall >= tier_cfg.get("min", 0):
            label = tier_cfg.get("label", tier_name)
            break
    results["overall_rating"] = label

    return results


# ---------------------------------------------------------------------------
# Batch Scorer
# ---------------------------------------------------------------------------

def score_all_conversations(
    grouped: Dict[str, pd.DataFrame],
    rubric: Dict,
) -> List[Dict]:
    """Score all conversations in the grouped dict.

    Args:
        grouped: dict from preprocessing.group_by_conversation()
        rubric: parsed rubric config

    Returns:
        List of score result dicts, one per conversation.
    """
    all_results = []
    for conv_id, conv_df in grouped.items():
        try:
            result = score_conversation(conv_df, rubric, conversation_id=conv_id)
            all_results.append(result)
            logger.debug(
                f"{conv_id}: overall={result['overall_score']:.2f} ({result['overall_rating']})"
            )
        except Exception as exc:
            logger.error(f"Error scoring {conv_id}: {exc}")

    logger.info(f"Scored {len(all_results)} conversations.")
    return all_results


def scores_to_dataframe(scores: List[Dict]) -> pd.DataFrame:
    """Flatten the list of score dicts into a wide-format DataFrame."""
    rows = []
    for s in scores:
        row = {
            "conversation_id": s["conversation_id"],
            "overall_score": s["overall_score"],
            "overall_rating": s["overall_rating"],
            "agent_message_count": s.get("agent_message_count", 0),
        }
        for metric_name, score_val in s.get("metric_scores", {}).items():
            row[f"score_{metric_name}"] = score_val
        for metric_name, level_val in s.get("metric_levels", {}).items():
            row[f"level_{metric_name}"] = level_val
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)

    from ingestion import ingest
    from preprocessing import preprocess_dataframe, group_by_conversation

    rubric_path = "rubrics/default_rubric.json"
    input_path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_transcripts"

    raw = ingest(input_path)
    processed = preprocess_dataframe(raw)
    grouped = group_by_conversation(processed)
    rubric = load_rubric(rubric_path)

    scores = score_all_conversations(grouped, rubric)
    df = scores_to_dataframe(scores)
    print(df.to_string())
