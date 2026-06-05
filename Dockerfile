# Use official Python slim image for smaller footprint
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Metadata labels
LABEL maintainer="ConversAudit Team"
LABEL description="Sales Conversation Audit System"
LABEL version="1.0.0"

# Install system dependencies for spaCy
RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Download spaCy English model
RUN python -m spacy download en_core_web_sm

# Download NLTK VADER lexicon
RUN python -c "import nltk; nltk.download('vader_lexicon', quiet=True); nltk.download('punkt', quiet=True)"

# Copy project files
COPY . .

# Create output directories
RUN mkdir -p reports data/sample_transcripts logs

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src

# Default command: show help
CMD ["python", "conversaudit.py", "--help"]
