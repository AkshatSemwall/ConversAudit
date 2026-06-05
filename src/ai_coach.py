"""
ConversAudit - Generative AI Coaching Module
Supplements or replaces rule-based coaching with personalized generative AI notes.
Supported providers: Google Gemini (Free API).
"""

import logging
import os
from typing import Dict, List, Optional
import pandas as pd

logger = logging.getLogger(__name__)

# Try importing generative AI
try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

# ---------------------------------------------------------------------------
# AI Coaching Generator
# ---------------------------------------------------------------------------

def generate_ai_coaching_notes(
    grouped_transcripts: Dict[str, pd.DataFrame],
    scores: List[Dict],
    provider: str = "gemini",
) -> List[Dict]:
    """Generate highly personalized coaching notes using a Generative AI model."""
    
    if provider.lower() != "gemini":
        logger.warning(f"Unsupported AI provider '{provider}'. Falling back to rule-based.")
        return []

    if not HAS_GEMINI:
        logger.error("google-generativeai is not installed. Please run: pip install google-generativeai")
        return []

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY environment variable is not set. Cannot use AI coaching.")
        return []

    genai.configure(api_key=api_key)
    # Use gemini-1.5-flash as it's free and fast
    model = genai.GenerativeModel('gemini-1.5-flash')

    ai_notes_list = []
    
    # Process each conversation
    for score_result in scores:
        conv_id = score_result.get("conversation_id")
        conv_df = grouped_transcripts.get(conv_id)
        
        if conv_df is None or conv_df.empty:
            continue

        logger.info(f"Generating AI coaching notes for {conv_id}...")
        
        # Reconstruct conversation
        transcript_text = "\n".join(
            f"{row['sender']} ({row['resolved_role']}): {row['message']}" 
            for _, row in conv_df.iterrows()
        )
        
        # Build prompt
        prompt = f"""
You are an expert sales coach auditing a call transcript.
Review the following transcript and the current automated scores. 
Provide 3 highly actionable, specific, and encouraging coaching notes for the agent.
Format your response as a JSON array of strings. Do not use markdown wrapping for the JSON.

Transcript:
{transcript_text}

Automated Scores:
Overall Rating: {score_result.get('overall_rating')}
Tone Score: {score_result.get('metric_scores', {}).get('tone', 0)}
Protocol Adherence Score: {score_result.get('metric_scores', {}).get('protocol_adherence', 0)}
Closure Attempts Score: {score_result.get('metric_scores', {}).get('closure_attempts', 0)}
Follow Up Quality Score: {score_result.get('metric_scores', {}).get('follow_up_quality', 0)}

Return ONLY a valid JSON array of strings. Example:
["Note 1", "Note 2", "Note 3"]
"""
        
        try:
            response = model.generate_content(prompt)
            text = response.text.strip()
            # Clean up potential markdown formatting
            if text.startswith("```json"):
                text = text.replace("```json", "", 1)
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
            
            import json
            notes = json.loads(text)
            
            # Enrich the score result with AI notes
            ai_result = {
                "conversation_id": conv_id,
                "ai_coaching_notes": notes
            }
            ai_notes_list.append(ai_result)
        except Exception as e:
            logger.error(f"Failed to generate AI notes for {conv_id}: {e}")
            ai_notes_list.append({
                "conversation_id": conv_id,
                "ai_coaching_notes": ["Error generating AI notes."]
            })

    return ai_notes_list
