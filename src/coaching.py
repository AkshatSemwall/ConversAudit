"""
ConversAudit - Coaching Notes Module
Generates rule-based coaching feedback for agents based on rubric scores.
"""

import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Coaching Feedback Generator
# ---------------------------------------------------------------------------

def generate_coaching_notes(
    score_result: Dict,
    rubric: Dict,
    nlp_result: Optional[Dict] = None,
) -> Dict:
    """Generate structured coaching notes for a single scored conversation.

    Args:
        score_result: Output dict from scoring.score_conversation().
        rubric: Parsed rubric configuration.
        nlp_result: Optional NLP analysis result for sentiment-based notes.

    Returns:
        Dict with:
          - conversation_id
          - overall_score / overall_rating
          - coaching_notes: list of coaching note strings
          - priority_issues: list of the most critical metric names (score < threshold)
          - strengths: list of metrics with 'high' performance
          - summary_feedback: one-line overall summary
    """
    conv_id = score_result.get("conversation_id", "UNKNOWN")
    overall = score_result.get("overall_score", 0.0)
    rating = score_result.get("overall_rating", "Poor")

    metric_scores = score_result.get("metric_scores", {})
    metric_levels = score_result.get("metric_levels", {})
    metrics_cfg = rubric.get("metrics", {})

    coaching_notes = []
    priority_issues = []
    strengths = []

    for metric_name, level in metric_levels.items():
        metric_cfg = metrics_cfg.get(metric_name, {})
        feedback_map = metric_cfg.get("coaching_feedback", {})

        feedback_msg = feedback_map.get(level, "")
        score_val = metric_scores.get(metric_name, 0.0)
        threshold = metric_cfg.get("threshold", 0.6)

        if feedback_msg:
            coaching_notes.append(
                f"[{metric_name.upper()} | {level.upper()} | score={score_val:.2f}] {feedback_msg}"
            )

        if level == "low":
            priority_issues.append(metric_name)
        elif level == "high":
            strengths.append(metric_name)

    # Sentiment-based coaching note
    if nlp_result:
        agent_sentiment = nlp_result.get("agent_sentiment", {})
        compound = agent_sentiment.get("compound", 0.0)
        agent_label = nlp_result.get("agent_sentiment_label", "neutral")

        if agent_label == "negative":
            coaching_notes.append(
                f"[SENTIMENT | LOW | score={compound:.2f}] Agent communication shows negative sentiment. "
                "Focus on using positive and reassuring language throughout the conversation."
            )
        elif agent_label == "positive":
            coaching_notes.append(
                f"[SENTIMENT | HIGH | score={compound:.2f}] Agent maintains a positive conversational tone. Keep it up!"
            )

        customer_label = nlp_result.get("customer_sentiment_label", "neutral")
        if customer_label == "negative":
            coaching_notes.append(
                "[CUSTOMER SENTIMENT | ALERT] Customer expressed negative sentiment. "
                "Review conversation for unresolved objections or dissatisfaction."
            )

    # Summary feedback
    if rating in ("Excellent",):
        summary = "Outstanding performance! Agent demonstrates mastery across all sales dimensions."
    elif rating == "Good":
        summary = "Good overall performance with minor areas for improvement."
    elif rating == "Needs Improvement":
        issue_str = ", ".join(priority_issues) if priority_issues else "multiple areas"
        summary = f"Performance needs improvement. Key issues: {issue_str}."
    else:
        issue_str = ", ".join(priority_issues) if priority_issues else "all areas"
        summary = f"Poor performance. Critical improvements required in: {issue_str}."

    return {
        "conversation_id": conv_id,
        "overall_score": overall,
        "overall_rating": rating,
        "coaching_notes": coaching_notes,
        "priority_issues": priority_issues,
        "strengths": strengths,
        "summary_feedback": summary,
    }


def generate_all_coaching_notes(
    scores: List[Dict],
    rubric: Dict,
    nlp_results: Optional[List[Dict]] = None,
) -> List[Dict]:
    """Generate coaching notes for all conversations.

    Args:
        scores: List of score result dicts from scoring module.
        rubric: Parsed rubric configuration.
        nlp_results: Optional list of NLP result dicts (aligned with scores by conv_id).

    Returns:
        List of coaching note dicts.
    """
    # Build a fast lookup for NLP results by conv_id
    nlp_by_id: Dict[str, Dict] = {}
    if nlp_results:
        for nr in nlp_results:
            nlp_by_id[str(nr.get("conversation_id", ""))] = nr

    all_notes = []
    for score_result in scores:
        conv_id = str(score_result.get("conversation_id", ""))
        nlp_result = nlp_by_id.get(conv_id)
        notes = generate_coaching_notes(score_result, rubric, nlp_result=nlp_result)
        all_notes.append(notes)
        logger.debug(
            f"{conv_id}: {notes['overall_rating']} | Issues: {notes['priority_issues']}"
        )

    logger.info(f"Generated coaching notes for {len(all_notes)} conversations.")
    return all_notes


# ---------------------------------------------------------------------------
# Team-Level Failure Summary
# ---------------------------------------------------------------------------

def generate_team_summary(coaching_notes_list: List[Dict], rubric: Dict) -> str:
    """Generate a plain-text team-level coaching summary report.

    Highlights the most common failure areas across all agents.
    """
    from collections import Counter
    issue_counter: Counter = Counter()
    strength_counter: Counter = Counter()
    rating_counter: Counter = Counter()

    for cn in coaching_notes_list:
        issue_counter.update(cn.get("priority_issues", []))
        strength_counter.update(cn.get("strengths", []))
        rating_counter.update([cn.get("overall_rating", "Unknown")])

    total = len(coaching_notes_list)
    lines = [
        "=" * 60,
        "          CONVERSAUDIT TEAM COACHING SUMMARY",
        "=" * 60,
        f"Total Conversations Audited: {total}",
        "",
        "--- Rating Distribution ---",
    ]
    for rating, count in sorted(rating_counter.items(), key=lambda x: -x[1]):
        pct = round(100 * count / total, 1) if total > 0 else 0
        lines.append(f"  {rating}: {count} ({pct}%)")

    lines += ["", "--- Top Failure Areas (Coaching Priority) ---"]
    if issue_counter:
        for metric, count in issue_counter.most_common():
            pct = round(100 * count / total, 1) if total > 0 else 0
            lines.append(f"  {metric}: {count} conversations failed ({pct}%)")
    else:
        lines.append("  No critical failure areas identified.")

    lines += ["", "--- Top Strengths ---"]
    if strength_counter:
        for metric, count in strength_counter.most_common(3):
            pct = round(100 * count / total, 1) if total > 0 else 0
            lines.append(f"  {metric}: {count} conversations excelled ({pct}%)")
    else:
        lines.append("  No standout strengths across the team.")

    lines += ["", "=" * 60]
    return "\n".join(lines)


if __name__ == "__main__":
    import sys, os, json
    sys.path.insert(0, os.path.dirname(__file__))
    logging.basicConfig(level=logging.INFO)

    from ingestion import ingest
    from preprocessing import preprocess_dataframe, group_by_conversation
    from scoring import load_rubric, score_all_conversations
    from nlp_analysis import run_nlp_pipeline
    from scoring import scores_to_dataframe

    rubric_path = "rubrics/default_rubric.json"
    input_path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_transcripts"

    raw = ingest(input_path)
    processed = preprocess_dataframe(raw)
    grouped = group_by_conversation(processed)
    rubric = load_rubric(rubric_path)

    scores = score_all_conversations(grouped, rubric)
    scores_df = scores_to_dataframe(scores)
    nlp_results, _, _ = run_nlp_pipeline(grouped, rubric, scores_df)

    notes = generate_all_coaching_notes(scores, rubric, nlp_results)
    for n in notes:
        print(f"\n=== {n['conversation_id']} ({n['overall_rating']}) ===")
        for note in n["coaching_notes"]:
            print(f"  • {note}")
        print(f"  Summary: {n['summary_feedback']}")

    print("\n" + generate_team_summary(notes, rubric))
