"""
ConversAudit - Test Suite
Tests for all major pipeline components.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

# Add src/ to path
SRC_DIR = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))


# ---------------------------------------------------------------------------
# Test: Ingestion
# ---------------------------------------------------------------------------

class TestIngestion(unittest.TestCase):

    def setUp(self):
        """Create temporary transcript files for testing."""
        self.tmpdir = tempfile.mkdtemp()

        # Sample CSV
        self.csv_content = (
            "conversation_id,timestamp,sender,role,message\n"
            "T001,2024-01-01 09:00,Agent1,agent,Hello! Good morning!\n"
            "T001,2024-01-01 09:01,Cust1,customer,Hi there how are you?\n"
            "T001,2024-01-01 09:02,Agent1,agent,I am great! Thank you. Would you like to enroll?\n"
        )
        self.csv_path = os.path.join(self.tmpdir, "test.csv")
        with open(self.csv_path, "w") as f:
            f.write(self.csv_content)

        # Sample JSON
        self.json_content = [
            {
                "conversation_id": "T002",
                "messages": [
                    {"timestamp": "2024-01-01 10:00", "sender": "Agent2", "role": "agent",
                     "message": "Hello! I am calling from EduFirst Solutions."},
                    {"timestamp": "2024-01-01 10:01", "sender": "Cust2", "role": "customer",
                     "message": "Yes, I was interested in the course."},
                ]
            }
        ]
        self.json_path = os.path.join(self.tmpdir, "test.json")
        with open(self.json_path, "w") as f:
            json.dump(self.json_content, f)

    def test_load_csv(self):
        from ingestion import load_csv
        df = load_csv(self.csv_path)
        self.assertEqual(len(df), 3)
        self.assertIn("conversation_id", df.columns)
        self.assertIn("message", df.columns)
        self.assertIn("resolved_role" if False else "role", df.columns)

    def test_load_json(self):
        from ingestion import load_json
        df = load_json(self.json_path)
        self.assertEqual(len(df), 2)
        self.assertEqual(df["conversation_id"].iloc[0], "T002")

    def test_normalize_text(self):
        from ingestion import normalize_text
        raw = "Visit https://example.com for MORE info!!! 😊"
        result = normalize_text(raw)
        self.assertNotIn("https://", result)
        self.assertNotIn("😊", result)
        self.assertEqual(result, result.lower())

    def test_load_directory(self):
        from ingestion import load_directory
        df = load_directory(self.tmpdir)
        self.assertGreater(len(df), 0)
        # Both T001 and T002 should be present
        conv_ids = df["conversation_id"].unique().tolist()
        self.assertIn("T001", conv_ids)
        self.assertIn("T002", conv_ids)

    def test_ingest_file(self):
        from ingestion import ingest
        df = ingest(self.csv_path)
        self.assertEqual(len(df), 3)

    def test_ingest_directory(self):
        from ingestion import ingest
        df = ingest(self.tmpdir)
        self.assertGreater(len(df), 3)


# ---------------------------------------------------------------------------
# Test: Preprocessing
# ---------------------------------------------------------------------------

class TestPreprocessing(unittest.TestCase):

    def setUp(self):
        import pandas as pd
        self.df = pd.DataFrame([
            {"conversation_id": "T001", "sender": "Agent1", "role": "agent",
             "message": "hello please thank you would you like to enroll"},
            {"conversation_id": "T001", "sender": "Cust1", "role": "customer",
             "message": "yes i am interested"},
        ])

    def test_preprocess_dataframe(self):
        from preprocessing import preprocess_dataframe
        result = preprocess_dataframe(self.df)
        self.assertIn("resolved_role", result.columns)
        self.assertIn("tokens", result.columns)
        self.assertIn("word_count", result.columns)

    def test_role_resolution(self):
        from preprocessing import resolve_role
        self.assertEqual(resolve_role("agent", "Agent1"), "agent")
        self.assertEqual(resolve_role("customer", "Cust1"), "customer")
        self.assertEqual(resolve_role("AGENT", "rep_john"), "agent")

    def test_tokenize_words(self):
        from preprocessing import tokenize_words
        tokens = tokenize_words("Hello World! How are you?")
        self.assertIsInstance(tokens, list)
        self.assertIn("hello", tokens)

    def test_group_by_conversation(self):
        from preprocessing import preprocess_dataframe, group_by_conversation
        processed = preprocess_dataframe(self.df)
        groups = group_by_conversation(processed)
        self.assertIn("T001", groups)
        self.assertEqual(len(groups["T001"]), 2)

    def test_conversation_stats(self):
        from preprocessing import preprocess_dataframe, compute_conversation_stats
        processed = preprocess_dataframe(self.df)
        stats = compute_conversation_stats(processed[processed["conversation_id"] == "T001"])
        self.assertEqual(stats["total_messages"], 2)
        self.assertEqual(stats["agent_message_count"], 1)


# ---------------------------------------------------------------------------
# Test: Scoring
# ---------------------------------------------------------------------------

class TestScoring(unittest.TestCase):

    def setUp(self):
        import pandas as pd
        from preprocessing import preprocess_dataframe

        self.rubric = {
            "metrics": {
                "tone": {
                    "weight": 0.5,
                    "threshold": 0.5,
                    "scoring_logic": "keyword_ratio",
                    "keywords": {
                        "positive": ["please", "thank you", "happy", "wonderful"],
                        "negative": ["bad", "awful", "terrible"]
                    },
                    "coaching_feedback": {
                        "low": "Improve tone.",
                        "medium": "Tone is acceptable.",
                        "high": "Excellent tone."
                    }
                },
                "closure_attempts": {
                    "weight": 0.5,
                    "threshold": 0.5,
                    "scoring_logic": "frequency_count",
                    "min_attempts": 2,
                    "keywords": {
                        "positive": ["shall we proceed", "enroll", "get started"]
                    },
                    "coaching_feedback": {
                        "low": "Make more closure attempts.",
                        "medium": "Closure is adequate.",
                        "high": "Strong closing."
                    }
                }
            },
            "overall_scoring": {
                "excellent": {"min": 0.8, "label": "Excellent"},
                "good": {"min": 0.65, "label": "Good"},
                "needs_improvement": {"min": 0.5, "label": "Needs Improvement"},
                "poor": {"min": 0.0, "label": "Poor"}
            }
        }

        self.df = pd.DataFrame([
            {"conversation_id": "T001", "sender": "Agent1", "role": "agent",
             "message": "please thank you wonderful shall we proceed to enroll and get started"},
            {"conversation_id": "T001", "sender": "Cust1", "role": "customer",
             "message": "yes sounds good"},
        ])
        self.processed_df = preprocess_dataframe(self.df)

    def test_score_conversation(self):
        from scoring import score_conversation
        from preprocessing import preprocess_dataframe
        result = score_conversation(self.processed_df, self.rubric, "T001")
        self.assertIn("overall_score", result)
        self.assertIn("metric_scores", result)
        self.assertIn("tone", result["metric_scores"])
        self.assertGreaterEqual(result["overall_score"], 0.0)
        self.assertLessEqual(result["overall_score"], 1.0)

    def test_keyword_ratio_score(self):
        from scoring import _keyword_ratio_score
        score = _keyword_ratio_score(
            "please thank you wonderful",
            ["please", "thank you", "wonderful"],
            ["bad", "terrible"]
        )
        self.assertAlmostEqual(score, 1.0)

    def test_phase_completion_score(self):
        from scoring import _phase_completion_score
        phases = {
            "greeting": ["hello", "hi"],
            "pitch": ["offer", "product"],
            "close": ["enroll", "proceed"]
        }
        score = _phase_completion_score("hello this is a product enroll now", phases)
        self.assertGreater(score, 0.5)

    def test_scores_to_dataframe(self):
        from scoring import score_conversation, scores_to_dataframe
        from preprocessing import group_by_conversation
        groups = group_by_conversation(self.processed_df)
        scores = [score_conversation(g, self.rubric, cid) for cid, g in groups.items()]
        df = scores_to_dataframe(scores)
        self.assertIn("overall_score", df.columns)
        self.assertIn("score_tone", df.columns)


# ---------------------------------------------------------------------------
# Test: Coaching
# ---------------------------------------------------------------------------

class TestCoaching(unittest.TestCase):

    def test_generate_coaching_notes_low_score(self):
        from coaching import generate_coaching_notes
        rubric = {
            "metrics": {
                "tone": {
                    "threshold": 0.6,
                    "coaching_feedback": {
                        "low": "Improve your tone.",
                        "medium": "Tone OK.",
                        "high": "Great tone."
                    }
                }
            }
        }
        score_result = {
            "conversation_id": "T001",
            "overall_score": 0.3,
            "overall_rating": "Poor",
            "metric_scores": {"tone": 0.3},
            "metric_levels": {"tone": "low"},
        }
        notes = generate_coaching_notes(score_result, rubric)
        self.assertIn("T001", notes["conversation_id"])
        self.assertEqual(notes["overall_rating"], "Poor")
        self.assertIn("tone", notes["priority_issues"])
        self.assertTrue(any("Improve your tone" in n for n in notes["coaching_notes"]))

    def test_generate_coaching_notes_high_score(self):
        from coaching import generate_coaching_notes
        rubric = {
            "metrics": {
                "tone": {
                    "threshold": 0.6,
                    "coaching_feedback": {
                        "low": "Improve your tone.",
                        "medium": "Tone OK.",
                        "high": "Great tone."
                    }
                }
            }
        }
        score_result = {
            "conversation_id": "T002",
            "overall_score": 0.9,
            "overall_rating": "Excellent",
            "metric_scores": {"tone": 0.9},
            "metric_levels": {"tone": "high"},
        }
        notes = generate_coaching_notes(score_result, rubric)
        self.assertIn("tone", notes["strengths"])
        self.assertEqual(notes["priority_issues"], [])


# ---------------------------------------------------------------------------
# Test: Reporting
# ---------------------------------------------------------------------------

class TestReporting(unittest.TestCase):

    def setUp(self):
        import pandas as pd
        self.report_df = pd.DataFrame([
            {
                "conversation_id": "T001",
                "overall_score": 0.78,
                "overall_rating": "Good",
                "summary_feedback": "Good performance.",
            }
        ])
        self.tmpdir = tempfile.mkdtemp()

    def test_export_csv(self):
        from reporting import export_csv
        path = export_csv(self.report_df, self.tmpdir, filename="test_report.csv")
        self.assertTrue(os.path.exists(path))
        import pandas as pd
        loaded = pd.read_csv(path)
        self.assertEqual(loaded.iloc[0]["conversation_id"], "T001")

    def test_build_report_dataframe(self):
        from reporting import build_report_dataframe
        scores = [
            {
                "conversation_id": "T001",
                "overall_score": 0.78,
                "overall_rating": "Good",
                "agent_message_count": 3,
                "metric_scores": {"tone": 0.8},
                "metric_levels": {"tone": "high"},
            }
        ]
        coaching = [
            {
                "conversation_id": "T001",
                "priority_issues": [],
                "strengths": ["tone"],
                "summary_feedback": "Good.",
                "coaching_notes": ["[TONE | HIGH] Great tone."],
            }
        ]
        df = build_report_dataframe(scores, coaching)
        self.assertIn("overall_score", df.columns)
        self.assertIn("score_tone", df.columns)
        self.assertIn("summary_feedback", df.columns)


# ---------------------------------------------------------------------------
# Run tests
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main(verbosity=2)
