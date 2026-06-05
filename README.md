# ConversAudit 🎯

> **Sales Conversation Audit System** — Automated rubric-based scoring, NLP analysis, and coaching for sales chat transcripts.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://python.org)
[![spaCy](https://img.shields.io/badge/spaCy-3.7-09a3d5?logo=spaCy)](https://spacy.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker)](Dockerfile)

---

## Overview

ConversAudit ingests WhatsApp / sales-chat transcripts (CSV or JSON), scores every conversation against a configurable rubric, runs NLP sentiment & entity analysis, and auto-generates coaching feedback — all in a single CLI command.  
Everything runs **100% free and offline** using open-source libraries.

```
python conversaudit.py --input transcripts/ --output reports/
```

---

## Architecture

```
conversaudit.py          ← CLI entry point
│
├── src/
│   ├── ingestion.py     ← Load & normalize CSV / JSON transcripts
│   ├── preprocessing.py ← Tokenize, role detection, conversation stats
│   ├── scoring.py       ← Rubric-based scoring engine
│   ├── nlp_analysis.py  ← spaCy entities · VADER sentiment · TF-IDF clusters
│   ├── coaching.py      ← Rule-based coaching note generation
│   └── reporting.py     ← CSV export · Google Sheets push · JSON summary
│
├── rubrics/
│   └── default_rubric.json   ← Configurable scoring rubric
│
├── data/
│   └── sample_transcripts/   ← Example CSV & JSON transcripts
│
├── automation/
│   ├── run_daily.ps1          ← Windows Task Scheduler script
│   ├── setup_scheduler.py     ← Register scheduled task programmatically
│   └── crontab                ← Linux/Docker cron schedule
│
├── tests/
│   └── test_pipeline.py       ← Unit tests for all modules
│
├── reports/                   ← Auto-created output directory
├── logs/                      ← Auto-created log directory
├── Dockerfile
└── docker-compose.yml
```

---

## Quick Start

### 1. Clone & Set Up Environment

```bash
git clone https://github.com/AkshatSemwall/ConversAudit.git
cd ConversAudit

# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (Linux / macOS)
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt

# Download spaCy English model
python -m spacy download en_core_web_sm

# Download NLTK VADER lexicon
python -c "import nltk; nltk.download('vader_lexicon'); nltk.download('punkt')"
```

### 3. Run on Sample Data

```bash
python conversaudit.py --input data/sample_transcripts/ --output reports/
```

### 4. View Output

```
reports/
  conversaudit_report_20240115_090000.csv   ← Main audit report
  failure_points_20240115_090000.csv        ← Recurring failure analysis
  audit_summary_20240115_090000.json        ← Full JSON summary
```

---

## Input Formats

### CSV Format

```csv
conversation_id,timestamp,sender,role,message
CONV001,2024-01-15 09:00,Rahul_Agent,agent,"Hello! Good morning!"
CONV001,2024-01-15 09:01,Priya_Customer,customer,"Hi, what's this about?"
```

| Column            | Required | Description                              |
|-------------------|----------|------------------------------------------|
| `conversation_id` | ✅        | Unique conversation identifier           |
| `message`         | ✅        | Message text                             |
| `sender`          | ✅        | Sender name/ID                           |
| `role`            | ✅        | `agent` or `customer`                    |
| `timestamp`       | ❌        | Datetime string (for ordering messages)  |

### JSON Format

```json
[
  {
    "conversation_id": "CONV001",
    "messages": [
      { "timestamp": "...", "sender": "Agent1", "role": "agent", "message": "Hello!" },
      { "timestamp": "...", "sender": "Cust1",  "role": "customer", "message": "Hi!" }
    ]
  }
]
```

---

## Rubric Configuration

Edit `rubrics/default_rubric.json` to customize scoring behaviour:

```json
{
  "metrics": {
    "tone": {
      "weight": 0.25,
      "threshold": 0.6,
      "scoring_logic": "keyword_ratio",
      "keywords": {
        "positive": ["please", "thank you", "understand"],
        "negative": ["whatever", "impossible", "never"]
      },
      "coaching_feedback": {
        "low": "Improve politeness and empathy.",
        "medium": "Tone is adequate but can be improved.",
        "high": "Excellent tone maintained throughout."
      }
    }
  }
}
```

### Scoring Logic Options

| `scoring_logic`    | Description                                              |
|--------------------|----------------------------------------------------------|
| `keyword_ratio`    | Positive keyword hits ÷ total keyword hits               |
| `phase_completion` | Fraction of protocol phases covered (greeting, pitch…)   |
| `frequency_count`  | Normalized count of closing-attempt keywords             |

### Built-in Metrics

| Metric               | Weight | Measures                                        |
|----------------------|--------|-------------------------------------------------|
| `tone`               | 0.25   | Politeness, empathy, professionalism            |
| `protocol_adherence` | 0.25   | Greeting → pitch → objection → close flow       |
| `closure_attempts`   | 0.25   | Number of explicit closing attempts             |
| `follow_up_quality`  | 0.25   | Commitment to follow-up timelines               |

---

## CLI Reference

```
python conversaudit.py [OPTIONS]

Required:
  --input  PATH    Transcript file (.csv/.json) or directory of files

Options:
  --output  DIR    Output directory for reports    (default: reports/)
  --rubric  FILE   Rubric JSON config path         (default: rubrics/default_rubric.json)
  --sheets  NAME   Google Sheets spreadsheet name  (requires --credentials)
  --credentials    Path to Google service account JSON (default: credentials.json)
  --no-nlp         Skip NLP analysis (faster)
  --no-json        Skip JSON summary export
  --log-file FILE  Write logs to file in addition to stdout
  --verbose        Enable debug-level logging
```

### Examples

```bash
# Basic run
python conversaudit.py --input transcripts/ --output reports/

# Custom rubric, push to Google Sheets
python conversaudit.py \
  --input transcripts/ \
  --rubric rubrics/custom_rubric.json \
  --sheets "Sales Audit Dashboard" \
  --credentials credentials.json

# Fast run without NLP
python conversaudit.py --input transcripts/ --no-nlp

# Verbose with log file
python conversaudit.py --input transcripts/ --verbose --log-file logs/audit.log
```

---

## Output Reports

### Main CSV Report (`conversaudit_report_*.csv`)

| Column                      | Description                                      |
|-----------------------------|--------------------------------------------------|
| `conversation_id`           | Conversation identifier                          |
| `audit_timestamp`           | When the audit was run                           |
| `overall_score`             | Weighted composite score (0.0–1.0)               |
| `overall_rating`            | Excellent / Good / Needs Improvement / Poor      |
| `score_tone`                | Tone metric score                                |
| `score_protocol_adherence`  | Protocol adherence score                         |
| `score_closure_attempts`    | Closure attempts score                           |
| `score_follow_up_quality`   | Follow-up quality score                          |
| `agent_sentiment_compound`  | VADER compound sentiment (−1 to +1)              |
| `customer_sentiment_label`  | Customer sentiment: positive / neutral / negative|
| `top_agent_keywords`        | Most frequent agent keywords                     |
| `priority_issues`           | Metrics below threshold                          |
| `strengths`                 | Metrics performing well                          |
| `summary_feedback`          | One-line agent feedback summary                  |
| `coaching_notes`            | Detailed coaching notes (pipe-separated)         |

### Failure Points CSV (`failure_points_*.csv`)

Aggregates which metrics fail most frequently across all conversations — useful for team-level coaching priorities.

---

## Google Sheets Integration

### Step 1 — Create a Service Account

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable **Google Sheets API** and **Google Drive API**
4. Go to **IAM & Admin → Service Accounts** → Create Service Account
5. Download the JSON key → save as `credentials.json` in project root

### Step 2 — Share the Spreadsheet

Share your target Google Sheet with the service account email (e.g. `conversaudit@project-id.iam.gserviceaccount.com`) with **Editor** access.

### Step 3 — Push Results

```bash
python conversaudit.py \
  --input transcripts/ \
  --sheets "ConversAudit Dashboard" \
  --credentials credentials.json
```

> Results are written to two tabs: **"Audit Report"** and **"Failure Points"**

---

## Automation

### Windows Task Scheduler

Register a daily automated run:

```bash
# Run once as Administrator
python automation/setup_scheduler.py --time 06:00 --input data/transcripts

# To run immediately
schtasks /Run /TN "ConversAuditDailyRun"

# To view logs
ls logs/
```

Or call the PowerShell script directly:

```powershell
.\automation\run_daily.ps1 -InputDir "data\transcripts" -SheetsName "Sales Dashboard"
```

### Linux Cron (without Docker)

```bash
# Add to crontab
crontab -e

# Run daily at 6 AM
0 6 * * * cd /path/to/ConversAudit && .venv/bin/python conversaudit.py \
  --input data/transcripts --output reports >> logs/cron.log 2>&1
```

---

## Docker Deployment

### Build & Run

```bash
# Build image
docker build -t conversaudit:latest .

# Run a one-off audit
docker run --rm \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/reports:/app/reports \
  -v $(pwd)/rubrics:/app/rubrics \
  conversaudit:latest \
  python conversaudit.py --input data/sample_transcripts --output reports
```

### Docker Compose

```bash
# One-off run
docker-compose up conversaudit

# Daily scheduled run (starts cron daemon)
docker-compose --profile scheduler up -d conversaudit_scheduler
```

---

## Running Tests

```bash
# From project root
python -m pytest tests/ -v

# Or with unittest directly
python -m unittest tests/test_pipeline.py -v
```

---

## Scaling to 500+ Conversations/Day

ConversAudit is designed for high-throughput batch processing:

- **Input**: Place all daily transcript files in `data/transcripts/` — the ingestion module automatically discovers and combines all CSV/JSON files.
- **Parallelism**: The scoring and NLP modules are stateless per conversation — trivially parallelizable with Python's `multiprocessing.Pool`.
- **Memory**: Uses streaming `pd.concat` rather than loading all data at once.
- **Docker**: Run multiple containers with different input shards if needed.

Typical benchmark on a modern laptop:

| Conversations | Avg Time |
|---------------|----------|
| 50            | ~3s      |
| 250           | ~12s     |
| 500           | ~22s     |

---

## Project Structure

```
ConversAudit/
├── conversaudit.py           Main CLI
├── requirements.txt          Dependencies
├── Dockerfile                Container build
├── docker-compose.yml        Compose services
├── .gitignore
├── README.md
│
├── src/                      Modular pipeline
│   ├── __init__.py
│   ├── ingestion.py
│   ├── preprocessing.py
│   ├── scoring.py
│   ├── nlp_analysis.py
│   ├── coaching.py
│   └── reporting.py
│
├── rubrics/
│   └── default_rubric.json   Configurable rubric
│
├── data/
│   └── sample_transcripts/   Example transcripts
│       ├── sample_transcript_1.csv
│       └── sample_transcript_2.json
│
├── automation/
│   ├── run_daily.ps1          Windows scheduler script
│   ├── setup_scheduler.py     Task registration helper
│   └── crontab                Linux/Docker cron config
│
├── tests/
│   └── test_pipeline.py       Unit tests
│
├── reports/                   Generated reports (gitignored)
└── logs/                      Run logs (gitignored)
```

---

## Dependencies

| Library        | Purpose                            | License  |
|----------------|------------------------------------|----------|
| pandas         | Data manipulation                  | BSD      |
| numpy          | Numerical operations               | BSD      |
| spaCy          | NER and entity extraction          | MIT      |
| NLTK (VADER)   | Sentiment analysis                 | Apache 2 |
| scikit-learn   | TF-IDF keyword clustering (KMeans) | BSD      |
| gspread        | Google Sheets API client           | MIT      |
| google-auth    | Google OAuth credentials           | Apache 2 |

> **Zero paid APIs.** All processing is local and free.

---

## License

MIT © ConversAudit Contributors
# #   I n t e r a c t i v e   R e a c t   D a s h b o a r d  
 W e   h a v e   i n c l u d e d   a   p r e m i u m   i n t e r a c t i v e   R e a c t   d a s h b o a r d .   S i m p l y   r u n   t h e   f o l l o w i n g   c o m m a n d s :  
 ` ` ` b a s h  
 c d   d a s h b o a r d  
 n p m   i n s t a l l  
 n p m   r u n   d e v  
 ` ` `  
 T h e n   d r a g   a n d   d r o p   t h e   g e n e r a t e d   \  u d i t _ s u m m a r y . j s o n \   i n t o   t h e   w e b   a p p l i c a t i o n   t o   v i e w   i n t e r a c t i v e   a n a l y t i c s !  
 