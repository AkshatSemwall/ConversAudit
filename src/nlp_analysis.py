"""
ConversAudit - NLP Analysis Module
Entity recognition (spaCy), sentiment analysis (VADER/NLTK), keyword clustering (sklearn).
"""

import logging
import re
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazy imports to avoid hard failures if a dependency isn't installed
# ---------------------------------------------------------------------------

def _load_spacy():
    try:
        import spacy
        try:
            nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("spaCy model 'en_core_web_sm' not found. Running: python -m spacy download en_core_web_sm")
            import subprocess, sys
            subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"], check=True)
            nlp = spacy.load("en_core_web_sm")
        return nlp
    except ImportError:
        logger.warning("spaCy not installed. Entity extraction disabled.")
        return None


def _load_vader():
    try:
        from nltk.sentiment.vader import SentimentIntensityAnalyzer
        import nltk
        try:
            SentimentIntensityAnalyzer()
        except LookupError:
            nltk.download("vader_lexicon", quiet=True)
        return SentimentIntensityAnalyzer()
    except ImportError:
        logger.warning("NLTK VADER not available. Falling back to keyword sentiment.")
        return None


# ---------------------------------------------------------------------------
# Sentiment Analysis
# ---------------------------------------------------------------------------

POSITIVE_KEYWORDS = {
    "excellent", "great", "wonderful", "happy", "glad", "perfect", "amazing",
    "fantastic", "love", "pleased", "satisfied", "thank", "appreciate", "good"
}
NEGATIVE_KEYWORDS = {
    "terrible", "horrible", "bad", "awful", "angry", "frustrated", "disappointed",
    "unhappy", "upset", "problem", "complaint", "wrong", "hate", "worst", "poor"
}


def _keyword_sentiment(text: str) -> Dict[str, float]:
    """Fallback sentiment using keyword matching when VADER is unavailable."""
    tokens = set(re.findall(r'\b[a-z]+\b', text.lower()))
    pos = len(tokens & POSITIVE_KEYWORDS)
    neg = len(tokens & NEGATIVE_KEYWORDS)
    total = pos + neg
    if total == 0:
        return {"compound": 0.0, "pos": 0.0, "neg": 0.0, "neu": 1.0}
    compound = (pos - neg) / total
    return {
        "compound": round(compound, 4),
        "pos": round(pos / total, 4),
        "neg": round(neg / total, 4),
        "neu": round(1 - abs(compound), 4),
    }


def analyze_sentiment(text: str, vader=None) -> Dict[str, float]:
    """Return VADER sentiment scores (or keyword fallback).

    Returns dict with keys: compound, pos, neg, neu.
    """
    if not text:
        return {"compound": 0.0, "pos": 0.0, "neg": 0.0, "neu": 1.0}
    if vader is not None:
        scores = vader.polarity_scores(text)
        return {k: round(v, 4) for k, v in scores.items()}
    return _keyword_sentiment(text)


def sentiment_label(compound: float) -> str:
    if compound >= 0.05:
        return "positive"
    elif compound <= -0.05:
        return "negative"
    return "neutral"


# ---------------------------------------------------------------------------
# Entity Extraction (spaCy)
# ---------------------------------------------------------------------------

def extract_entities(text: str, nlp=None) -> List[Dict[str, str]]:
    """Extract named entities from text using spaCy.

    Returns list of {text, label} dicts.
    Falls back to empty list if spaCy is unavailable.
    """
    if nlp is None or not text:
        return []
    doc = nlp(text)
    return [{"text": ent.text, "label": ent.label_} for ent in doc.ents]


# ---------------------------------------------------------------------------
# Keyword Clustering
# ---------------------------------------------------------------------------

STOPWORDS = {
    "i", "me", "my", "we", "our", "you", "your", "he", "she", "it", "they",
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "to", "of", "in", "for",
    "on", "at", "by", "with", "as", "that", "this", "from", "or", "and",
    "but", "so", "if", "then", "up", "out", "not", "no", "yes", "its",
    "hi", "hello", "okay", "ok", "um", "uh", "ll", "re", "ve", "don",
    "just", "like", "also", "well", "about", "there", "here", "what",
    "how", "when", "where", "who", "which", "all", "more", "than", "some",
    "very", "much", "such", "any", "into", "over", "want", "need", "get",
    "let", "go", "know", "make", "take", "see", "think", "tell", "give"
}


def extract_keywords(
    texts: List[str],
    top_n: int = 20,
    min_freq: int = 2,
) -> List[Tuple[str, int]]:
    """Extract top-N keywords across a list of messages using frequency analysis.

    Returns list of (keyword, count) tuples sorted by frequency descending.
    """
    word_counter: Counter = Counter()
    for text in texts:
        words = re.findall(r'\b[a-z]{3,}\b', text.lower())
        word_counter.update(w for w in words if w not in STOPWORDS)

    return [(w, c) for w, c in word_counter.most_common(top_n) if c >= min_freq]


def cluster_keywords_tfidf(
    agent_texts: List[str],
    n_clusters: int = 5,
    top_terms: int = 5,
) -> Optional[Dict[int, List[str]]]:
    """Cluster agent messages using TF-IDF + KMeans to identify recurring themes.

    Returns dict mapping cluster_id → list of top terms, or None if sklearn unavailable.
    """
    if len(agent_texts) < max(n_clusters, 2):
        logger.info("Too few documents for clustering. Skipping.")
        return None

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.cluster import KMeans

        vectorizer = TfidfVectorizer(
            stop_words="english", max_features=500, ngram_range=(1, 2)
        )
        X = vectorizer.fit_transform(agent_texts)
        n_clusters = min(n_clusters, X.shape[0])
        km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        km.fit(X)

        feature_names = vectorizer.get_feature_names_out()
        cluster_terms = {}
        for cluster_id, centroid in enumerate(km.cluster_centers_):
            top_indices = centroid.argsort()[-top_terms:][::-1]
            cluster_terms[cluster_id] = [feature_names[i] for i in top_indices]

        return cluster_terms
    except ImportError:
        logger.warning("scikit-learn not available. Skipping TF-IDF clustering.")
        return None


# ---------------------------------------------------------------------------
# Failure Point Extraction
# ---------------------------------------------------------------------------

def extract_failure_points(
    scores_df: pd.DataFrame,
    rubric: Dict,
    threshold_buffer: float = 0.1,
) -> pd.DataFrame:
    """Identify recurring failure patterns across all scored conversations.

    Returns a DataFrame with metric name, failure count, and percent of conversations.
    """
    failures = defaultdict(int)
    total = len(scores_df)

    metrics = rubric.get("metrics", {})
    for metric_name, metric_cfg in metrics.items():
        threshold = metric_cfg.get("threshold", 0.6) + threshold_buffer
        col = f"score_{metric_name}"
        if col in scores_df.columns:
            fail_count = int((scores_df[col] < threshold).sum())
            failures[metric_name] = fail_count

    rows = [
        {
            "metric": k,
            "failure_count": v,
            "failure_rate_pct": round(100 * v / total, 1) if total > 0 else 0.0,
        }
        for k, v in sorted(failures.items(), key=lambda x: -x[1])
    ]
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Full NLP Pipeline for a Single Conversation
# ---------------------------------------------------------------------------

def analyze_conversation(
    conv_df: pd.DataFrame,
    rubric: Dict,
    nlp=None,
    vader=None,
) -> Dict:
    """Run NLP analysis on a single conversation.

    Returns dict with sentiment scores, entities, top keywords.
    """
    conv_id = str(conv_df["conversation_id"].iloc[0])

    agent_msgs = conv_df[conv_df["resolved_role"] == "agent"]["message"].fillna("").tolist()
    customer_msgs = conv_df[conv_df["resolved_role"] == "customer"]["message"].fillna("").tolist()

    agent_text = " ".join(agent_msgs)
    customer_text = " ".join(customer_msgs)
    full_text = " ".join(conv_df["message"].fillna("").tolist())

    agent_sentiment = analyze_sentiment(agent_text, vader)
    customer_sentiment = analyze_sentiment(customer_text, vader)

    entities = extract_entities(full_text, nlp)
    entity_types = Counter(e["label"] for e in entities)

    keywords = extract_keywords(agent_msgs, top_n=15, min_freq=1)

    return {
        "conversation_id": conv_id,
        "agent_sentiment": agent_sentiment,
        "agent_sentiment_label": sentiment_label(agent_sentiment["compound"]),
        "customer_sentiment": customer_sentiment,
        "customer_sentiment_label": sentiment_label(customer_sentiment["compound"]),
        "entities": entities,
        "entity_type_counts": dict(entity_types),
        "top_agent_keywords": keywords,
    }


def run_nlp_pipeline(
    grouped: Dict,
    rubric: Dict,
    scores_df: Optional[pd.DataFrame] = None,
) -> Tuple[List[Dict], Optional[pd.DataFrame], Optional[Dict]]:
    """Run full NLP analysis over all conversations.

    Returns:
      - per_conv_nlp: list of per-conversation NLP result dicts
      - failure_df: DataFrame of failure patterns (if scores_df provided)
      - cluster_map: keyword cluster dict (if sklearn available)
    """
    logger.info("Initializing NLP models...")
    nlp = _load_spacy()
    vader = _load_vader()

    per_conv_nlp = []
    all_agent_texts = []

    for conv_id, conv_df in grouped.items():
        result = analyze_conversation(conv_df, rubric, nlp=nlp, vader=vader)
        per_conv_nlp.append(result)
        agent_text = " ".join(
            conv_df[conv_df["resolved_role"] == "agent"]["message"].fillna("").tolist()
        )
        if agent_text.strip():
            all_agent_texts.append(agent_text)

    failure_df = None
    if scores_df is not None and not scores_df.empty:
        failure_df = extract_failure_points(scores_df, rubric)

    cluster_map = cluster_keywords_tfidf(all_agent_texts, n_clusters=4, top_terms=5)

    logger.info(f"NLP analysis complete for {len(per_conv_nlp)} conversations.")
    return per_conv_nlp, failure_df, cluster_map


if __name__ == "__main__":
    import sys
    import os
    sys.path.insert(0, os.path.dirname(__file__))
    logging.basicConfig(level=logging.INFO)

    from ingestion import ingest
    from preprocessing import preprocess_dataframe, group_by_conversation
    from scoring import load_rubric, score_all_conversations, scores_to_dataframe

    rubric_path = "rubrics/default_rubric.json"
    input_path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_transcripts"

    raw = ingest(input_path)
    processed = preprocess_dataframe(raw)
    grouped = group_by_conversation(processed)
    rubric = load_rubric(rubric_path)

    scores = score_all_conversations(grouped, rubric)
    scores_df = scores_to_dataframe(scores)

    nlp_results, failures, clusters = run_nlp_pipeline(grouped, rubric, scores_df)

    print("\n--- NLP Results (first conv) ---")
    import json
    print(json.dumps(nlp_results[0], indent=2, default=str))

    if failures is not None:
        print("\n--- Failure Points ---")
        print(failures.to_string())

    if clusters:
        print("\n--- Keyword Clusters ---")
        for cid, terms in clusters.items():
            print(f"  Cluster {cid}: {', '.join(terms)}")
