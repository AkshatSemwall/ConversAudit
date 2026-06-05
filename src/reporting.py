"""
ConversAudit - Reporting Module
Exports CSV reports, pushes results to Google Sheets via gspread.
"""

import logging
import os
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# CSV Report Generation
# ---------------------------------------------------------------------------

def build_report_dataframe(
    scores: List[Dict],
    coaching_notes_list: List[Dict],
    nlp_results: Optional[List[Dict]] = None,
) -> pd.DataFrame:
    """Merge scores, coaching notes, and NLP results into a single report DataFrame."""

    # Index coaching notes by conversation_id
    notes_by_id: Dict[str, Dict] = {
        cn["conversation_id"]: cn for cn in coaching_notes_list
    }
    nlp_by_id: Dict[str, Dict] = {}
    if nlp_results:
        for nr in nlp_results:
            nlp_by_id[str(nr.get("conversation_id", ""))] = nr

    rows = []
    for s in scores:
        conv_id = s["conversation_id"]
        cn = notes_by_id.get(conv_id, {})
        nr = nlp_by_id.get(conv_id, {})

        row = {
            "conversation_id": conv_id,
            "audit_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "overall_score": s.get("overall_score", 0.0),
            "overall_rating": s.get("overall_rating", ""),
            "agent_message_count": s.get("agent_message_count", 0),
        }

        # Metric scores and levels
        for metric_name, score_val in s.get("metric_scores", {}).items():
            row[f"score_{metric_name}"] = score_val
        for metric_name, level_val in s.get("metric_levels", {}).items():
            row[f"level_{metric_name}"] = level_val

        # NLP sentiment
        if nr:
            agent_sent = nr.get("agent_sentiment", {})
            row["agent_sentiment_compound"] = agent_sent.get("compound", "")
            row["agent_sentiment_label"] = nr.get("agent_sentiment_label", "")
            customer_sent = nr.get("customer_sentiment", {})
            row["customer_sentiment_compound"] = customer_sent.get("compound", "")
            row["customer_sentiment_label"] = nr.get("customer_sentiment_label", "")

            top_keywords = nr.get("top_agent_keywords", [])
            row["top_agent_keywords"] = ", ".join(kw for kw, _ in top_keywords[:10])

        # Coaching notes
        row["priority_issues"] = "; ".join(cn.get("priority_issues", []))
        row["strengths"] = "; ".join(cn.get("strengths", []))
        row["summary_feedback"] = cn.get("summary_feedback", "")
        # Concatenate all coaching note strings
        notes_text = " | ".join(cn.get("coaching_notes", []))
        row["coaching_notes"] = notes_text

        rows.append(row)

    return pd.DataFrame(rows)


def export_csv(report_df: pd.DataFrame, output_dir: str, filename: Optional[str] = None) -> str:
    """Export the report DataFrame to a CSV file.

    Returns the full path of the written file.
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"conversaudit_report_{timestamp}.csv"

    filepath = output_path / filename
    report_df.to_csv(filepath, index=False)
    logger.info(f"CSV report exported: {filepath}")
    return str(filepath)


def export_failure_report(failure_df: pd.DataFrame, output_dir: str) -> str:
    """Export the failure points analysis to CSV."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = output_path / f"failure_points_{timestamp}.csv"
    failure_df.to_csv(filepath, index=False)
    logger.info(f"Failure report exported: {filepath}")
    return str(filepath)


# ---------------------------------------------------------------------------
# Google Sheets Integration
# ---------------------------------------------------------------------------

def _get_gspread_client(credentials_path: str):
    """Initialize and return a gspread client using a service account JSON file."""
    try:
        import gspread
        from google.oauth2.service_account import Credentials

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_file(credentials_path, scopes=scopes)
        client = gspread.authorize(creds)
        return client
    except ImportError:
        logger.error("gspread or google-auth not installed. Run: pip install gspread google-auth")
        raise
    except Exception as exc:
        logger.error(f"Failed to initialize gspread client: {exc}")
        raise


def push_to_google_sheets(
    report_df: pd.DataFrame,
    spreadsheet_name: str,
    worksheet_name: str = "Audit Report",
    credentials_path: str = "credentials.json",
    create_if_missing: bool = True,
) -> str:
    """Push the report DataFrame to a Google Sheet.

    Args:
        report_df: DataFrame to push.
        spreadsheet_name: Name of the Google Sheet to open or create.
        worksheet_name: Name of the worksheet tab.
        credentials_path: Path to the Google service account JSON credentials.
        create_if_missing: If True, create the spreadsheet if it doesn't exist.

    Returns:
        URL of the updated spreadsheet.
    """
    if not os.path.exists(credentials_path):
        raise FileNotFoundError(
            f"Google credentials not found at: {credentials_path}\n"
            "Please follow the setup guide in README.md to configure Google Sheets access."
        )

    import gspread
    client = _get_gspread_client(credentials_path)

    try:
        spreadsheet = client.open(spreadsheet_name)
    except gspread.SpreadsheetNotFound:
        if create_if_missing:
            spreadsheet = client.create(spreadsheet_name)
            logger.info(f"Created new spreadsheet: {spreadsheet_name}")
        else:
            raise

    # Get or create the worksheet
    try:
        worksheet = spreadsheet.worksheet(worksheet_name)
        worksheet.clear()
    except gspread.WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(
            title=worksheet_name,
            rows=max(len(report_df) + 10, 100),
            cols=max(len(report_df.columns) + 5, 30),
        )

    # Write headers + data
    headers = report_df.columns.tolist()
    rows = report_df.fillna("").astype(str).values.tolist()
    worksheet.update([headers] + rows)

    url = f"https://docs.google.com/spreadsheets/d/{spreadsheet.id}"
    logger.info(f"Data pushed to Google Sheets: {url}")
    return url


def push_failure_points_to_sheets(
    failure_df: pd.DataFrame,
    spreadsheet_name: str,
    credentials_path: str = "credentials.json",
) -> str:
    """Push failure points analysis to a separate tab in the Google Sheet."""
    return push_to_google_sheets(
        failure_df,
        spreadsheet_name=spreadsheet_name,
        worksheet_name="Failure Points",
        credentials_path=credentials_path,
    )


# ---------------------------------------------------------------------------
# JSON Summary Export
# ---------------------------------------------------------------------------

def export_json_summary(
    scores: List[Dict],
    coaching_notes_list: List[Dict],
    nlp_results: List[Dict],
    output_dir: str,
    cluster_map: Optional[Dict] = None,
    failure_data: Optional[List[Dict]] = None,
) -> str:
    """Export a full JSON summary of all results for downstream consumption."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = output_path / f"audit_summary_{timestamp}.json"

    summary = {
        "generated_at": datetime.now().isoformat(),
        "total_conversations": len(scores),
        "scores": scores,
        "coaching_notes": coaching_notes_list,
        "nlp_analysis": nlp_results,
        "keyword_clusters": cluster_map or {},
        "failure_points": failure_data or [],
    }

    with open(filepath, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)

    logger.info(f"JSON summary exported: {filepath}")
    return str(filepath)


if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(__file__))
    logging.basicConfig(level=logging.INFO)

    from ingestion import ingest
    from preprocessing import preprocess_dataframe, group_by_conversation
    from scoring import load_rubric, score_all_conversations, scores_to_dataframe
    from nlp_analysis import run_nlp_pipeline
    from coaching import generate_all_coaching_notes

    rubric_path = "rubrics/default_rubric.json"
    input_path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_transcripts"
    output_path = sys.argv[2] if len(sys.argv) > 2 else "reports"

    raw = ingest(input_path)
    processed = preprocess_dataframe(raw)
    grouped = group_by_conversation(processed)
    rubric = load_rubric(rubric_path)

    scores = score_all_conversations(grouped, rubric)
    scores_df = scores_to_dataframe(scores)
    nlp_results, failures, clusters = run_nlp_pipeline(grouped, rubric, scores_df)
    coaching_notes = generate_all_coaching_notes(scores, rubric, nlp_results)

    report_df = build_report_dataframe(scores, coaching_notes, nlp_results)
    csv_path = export_csv(report_df, output_path)
    print(f"\nReport saved: {csv_path}")
    print(report_df[["conversation_id", "overall_score", "overall_rating", "summary_feedback"]].to_string())
