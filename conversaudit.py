"""
ConversAudit - Main CLI Entry Point
Usage: python conversaudit.py --input transcripts/ --output reports/
"""

import argparse
import logging
import os
import sys
import time
from pathlib import Path

# Ensure src/ is on path when running from project root
SRC_DIR = Path(__file__).parent / "src"
sys.path.insert(0, str(SRC_DIR))

from ingestion import ingest
from preprocessing import preprocess_dataframe, group_by_conversation, compute_conversation_stats
from scoring import load_rubric, score_all_conversations, scores_to_dataframe
from nlp_analysis import run_nlp_pipeline
from coaching import generate_all_coaching_notes, generate_team_summary
try:
    from ai_coach import generate_ai_coaching_notes
except ImportError:
    generate_ai_coaching_notes = None
from reporting import (
    build_report_dataframe,
    export_csv,
    export_failure_report,
    export_json_summary,
    push_to_google_sheets,
)


# ---------------------------------------------------------------------------
# Logging Setup
# ---------------------------------------------------------------------------

def setup_logging(verbose: bool = False, log_file: str = None):
    level = logging.DEBUG if verbose else logging.INFO
    handlers = [logging.StreamHandler(sys.stdout)]
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_file))
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
    )


# ---------------------------------------------------------------------------
# CLI Argument Parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="conversaudit",
        description="ConversAudit — Sales Conversation Audit System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python conversaudit.py --input transcripts/ --output reports/
  python conversaudit.py --input data/sample_transcripts/ --rubric rubrics/default_rubric.json
  python conversaudit.py --input transcripts/ --sheets "Sales Dashboard" --credentials credentials.json
        """,
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to transcript file (.csv or .json) or directory of transcript files.",
    )
    parser.add_argument(
        "--output", "-o",
        default="reports",
        help="Directory where reports will be saved. Default: reports/",
    )
    parser.add_argument(
        "--rubric", "-r",
        default="rubrics/default_rubric.json",
        help="Path to rubric JSON configuration. Default: rubrics/default_rubric.json",
    )
    parser.add_argument(
        "--sheets",
        default=None,
        help="Google Sheets spreadsheet name to push results to. Requires --credentials.",
    )
    parser.add_argument(
        "--credentials",
        default="credentials.json",
        help="Path to Google service account credentials JSON. Default: credentials.json",
    )
    parser.add_argument(
        "--ai-provider",
        default=None,
        choices=["gemini"],
        help="Optional: Use Generative AI (e.g. 'gemini') for highly personalized coaching notes. Requires GEMINI_API_KEY.",
    )
    parser.add_argument(
        "--no-nlp",
        action="store_true",
        help="Skip NLP analysis (faster runs without spaCy/NLTK).",
    )
    parser.add_argument(
        "--no-json",
        action="store_true",
        help="Skip JSON summary export.",
    )
    parser.add_argument(
        "--log-file",
        default=None,
        help="Optional path to write log output to a file.",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose/debug logging.",
    )
    return parser


# ---------------------------------------------------------------------------
# Pipeline Runner
# ---------------------------------------------------------------------------

def run_pipeline(args) -> dict:
    """Execute the full ConversAudit pipeline and return a summary dict."""
    start_time = time.time()
    logger = logging.getLogger("conversaudit")

    logger.info("=" * 60)
    logger.info("  ConversAudit — Sales Conversation Audit System")
    logger.info("=" * 60)
    logger.info(f"Input:  {args.input}")
    logger.info(f"Output: {args.output}")
    logger.info(f"Rubric: {args.rubric}")

    # ----- Step 1: Ingest -----
    logger.info("\n[1/6] Ingesting transcripts...")
    raw_df = ingest(args.input)
    logger.info(f"      {len(raw_df)} messages loaded, "
                f"{raw_df['conversation_id'].nunique()} conversations found.")

    # ----- Step 2: Preprocess -----
    logger.info("\n[2/6] Preprocessing messages...")
    processed_df = preprocess_dataframe(raw_df)
    grouped = group_by_conversation(processed_df)
    logger.info(f"      {len(grouped)} conversation groups formed.")

    # ----- Step 3: Load Rubric -----
    if not Path(args.rubric).is_file():
        logger.error(f"Rubric file not found: {args.rubric}")
        sys.exit(1)
    rubric = load_rubric(args.rubric)

    # ----- Step 4: Score Conversations -----
    logger.info("\n[3/6] Scoring conversations...")
    scores = score_all_conversations(grouped, rubric)
    scores_df = scores_to_dataframe(scores)

    avg_score = scores_df["overall_score"].mean() if not scores_df.empty else 0.0
    logger.info(f"      Average overall score: {avg_score:.3f}")

    # ----- Step 5: NLP Analysis -----
    nlp_results = []
    failure_df = None
    cluster_map = None

    if not args.no_nlp:
        logger.info("\n[4/6] Running NLP analysis...")
        nlp_results, failure_df, cluster_map = run_nlp_pipeline(grouped, rubric, scores_df)
    else:
        logger.info("\n[4/6] NLP analysis skipped (--no-nlp flag set).")

    # ----- Step 6: Generate Coaching Notes -----
    logger.info("\n[5/6] Generating coaching notes...")
    coaching_notes = generate_all_coaching_notes(scores, rubric, nlp_results or None)
    
    if args.ai_provider and generate_ai_coaching_notes:
        logger.info(f"      Enriching notes using Generative AI ({args.ai_provider})...")
        ai_notes_list = generate_ai_coaching_notes(grouped, scores, provider=args.ai_provider)
        
        # Merge AI notes into standard coaching notes so dashboards pick it up automatically
        ai_notes_by_id = {an["conversation_id"]: an["ai_coaching_notes"] for an in ai_notes_list}
        for note_group in coaching_notes:
            cid = note_group["conversation_id"]
            if cid in ai_notes_by_id and ai_notes_by_id[cid]:
                # Prepend AI notes, marked clearly
                ai_formatted = [f"[AI COACH] {n}" for n in ai_notes_by_id[cid]]
                note_group["coaching_notes"] = ai_formatted + note_group["coaching_notes"]

    team_summary = generate_team_summary(coaching_notes, rubric)
    logger.info(f"\n{team_summary}")

    # ----- Step 7: Export Reports -----
    logger.info("\n[6/6] Exporting reports...")
    output_dir = args.output
    report_df = build_report_dataframe(scores, coaching_notes, nlp_results or None)

    csv_path = export_csv(report_df, output_dir)
    logger.info(f"      Main report:    {csv_path}")

    if failure_df is not None and not failure_df.empty:
        fail_path = export_failure_report(failure_df, output_dir)
        logger.info(f"      Failure report: {fail_path}")
    else:
        fail_path = None

    json_path = None
    if not args.no_json:
        failure_data = failure_df.to_dict("records") if failure_df is not None else []
        json_path = export_json_summary(
            scores, coaching_notes, nlp_results, output_dir,
            cluster_map=cluster_map, failure_data=failure_data,
        )
        logger.info(f"      JSON summary:   {json_path}")

    # ----- Optional: Google Sheets Push -----
    sheets_url = None
    if args.sheets:
        logger.info(f"\nPushing to Google Sheets: '{args.sheets}'...")
        try:
            sheets_url = push_to_google_sheets(
                report_df,
                spreadsheet_name=args.sheets,
                credentials_path=args.credentials,
            )
            logger.info(f"Sheets URL: {sheets_url}")
        except Exception as exc:
            logger.error(f"Google Sheets push failed: {exc}")

    elapsed = round(time.time() - start_time, 2)
    logger.info(f"\n[DONE] Audit complete in {elapsed}s. {len(scores)} conversations processed.")

    return {
        "conversations_processed": len(scores),
        "avg_score": round(avg_score, 4),
        "csv_path": csv_path,
        "failure_path": fail_path,
        "json_path": json_path,
        "sheets_url": sheets_url,
        "elapsed_seconds": elapsed,
    }


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

def main():
    parser = build_parser()
    args = parser.parse_args()
    setup_logging(verbose=args.verbose, log_file=args.log_file)
    result = run_pipeline(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
