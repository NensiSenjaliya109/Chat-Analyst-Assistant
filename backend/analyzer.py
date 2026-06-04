import os
import json
import re
from groq import Groq
from typing import Dict, Any, List

# PII regex — still used locally for fast, reliable detection before Groq analysis
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
PHONE_REGEX = re.compile(r"\b(?:\+?\d{1,3}[- ]?)?\(?\d{3}\)?[- ]?\d{3}[- ]?\d{4}\b")
CREDIT_CARD_REGEX = re.compile(r"\b(?:\d[ -]*?){13,16}\b")
PASSWORD_REGEX = re.compile(r"\b(?:password|passwd|passcode|secret|api[-_]?key)\s*[:=]\s*(?P<pwd>[^\s]+)\b", re.IGNORECASE)


def scan_pii(text: str) -> List[str]:
    """Fast local PII scan for emails, phones, credit cards, passwords."""
    matches = []
    matches.extend(EMAIL_REGEX.findall(text))
    matches.extend(PHONE_REGEX.findall(text))
    for m in CREDIT_CARD_REGEX.findall(text):
        digits = re.sub(r"\D", "", m)
        if 13 <= len(digits) <= 16:
            matches.append(m)
    for m in PASSWORD_REGEX.finditer(text):
        pwd = m.group("pwd")
        if len(pwd) > 2 and pwd.lower() not in ["null", "none", "true", "false"]:
            matches.append(pwd)
    return list(set(matches))


def analyze_session_with_groq(session_text: str, client_name: str, api_key: str) -> Dict[str, Any]:
    """
    Sends the full session chat text to Groq (openai/gpt-oss-120b) and asks it
    to analyze: sentiment, intent, urgency, topic, issue summary, bot answer,
    and compliance issues. Returns a structured JSON result.
    """
    client = Groq(api_key=api_key)

    prompt = f"""You are an expert customer support quality analyst. Analyze the following customer support chat session and return a JSON object with EXACTLY these fields:

{{
  "client_issue": "<One sentence describing the customer's main problem>",
  "bot_answer": "<One sentence describing the final response/resolution given by the bot or agent>",
  "sentiment": {{
    "positive": <integer count of positive customer messages>,
    "neutral": <integer count of neutral customer messages>,
    "negative": <integer count of negative customer messages>
  }},
  "urgency": "<High | Medium | Low>",
  "intent": "<Buying Signal | Support Inquiry | Complaint | Billing Query | Technical Issue>",
  "topics": ["<primary topic>", "<optional secondary topic>"],
  "compliance_issues": ["<any problematic phrases, rude language, wrong info, or policy violations found. Empty list if none.>"],
  "overall_resolved": "<Yes | No | Partial>"
}}

Rules:
- Return ONLY valid JSON. No markdown, no explanation, no extra text.
- sentiment counts are for CUSTOMER messages only (not bot).
- topics should be from: Billing Issues, Technical Bugs, Login & Access, Sales Queries, Refund Request, General Support
- compliance_issues should flag: rude language, wrong information, policy violations, promises not in guidelines

Customer name in this chat: {client_name}

Chat Session:
{session_text}"""

    response = client.chat.completions.create(
        messages=[
            {"role": "system", "content": "You are a customer support analyst. Always respond with valid JSON only."},
            {"role": "user", "content": prompt}
        ],
        model="openai/gpt-oss-120b",
        temperature=0.1,
        max_tokens=600,
    )

    raw = response.choices[0].message.content.strip()

    # Strip markdown code blocks if present
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

    return json.loads(raw)


def analyze_session_intelligence(session: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main analysis function. Replaces the old local regex analyzer.
    - Runs fast local PII scan on each message
    - Sends full session to Groq for deep AI analysis
    - Falls back to basic defaults if Groq fails
    """
    messages = session.get("messages", [])
    client_name = session.get("client_name", "User")
    api_key = os.getenv("GROQ_API_KEY", "")

    # --- 1. Fast local PII scan per message ---
    compliance_alerts = []
    for msg in messages:
        msg_text = msg.get("message", "")
        pii_found = scan_pii(msg_text)
        if pii_found:
            msg["pii_matches"] = pii_found
            for match in pii_found:
                compliance_alerts.append({"type": "PII Leakage", "match": match})

    # --- 2. Build session text for Groq ---
    session_lines = []
    for msg in messages:
        sender = msg.get("sender", "Unknown")
        text = msg.get("message", "")
        timestamp = msg.get("timestamp", "")
        session_lines.append(f"[{timestamp}] {sender}: {text}")
    session_text = "\n".join(session_lines)

    # --- 3. Groq AI Analysis ---
    if api_key and session_text.strip():
        try:
            ai_result = analyze_session_with_groq(session_text, client_name, api_key)

            # Merge AI results into session
            session["client_issue"] = ai_result.get("client_issue", "General Inquiry")
            session["bot_answer"] = ai_result.get("bot_answer", "N/A")
            session["sentiment"] = ai_result.get("sentiment", {"positive": 0, "neutral": 1, "negative": 0})
            session["urgency"] = ai_result.get("urgency", "Low")
            session["intent"] = ai_result.get("intent", "Support Inquiry")
            session["topics"] = ai_result.get("topics", ["General Support"])
            session["overall_resolved"] = ai_result.get("overall_resolved", "Unknown")

            # Add AI-detected compliance issues on top of PII alerts
            ai_compliance = ai_result.get("compliance_issues", [])
            for issue in ai_compliance:
                if issue:
                    compliance_alerts.append({"type": "AI Compliance Flag", "match": issue})

            # Per-message sentiment via simple heuristic (Groq gives session-level)
            for msg in messages:
                msg.setdefault("sentiment", "neutral")

        except Exception as e:
            print(f"[Groq Analyzer] AI analysis failed: {str(e)} — using defaults.")
            session = _apply_defaults(session, messages, client_name)
    else:
        session = _apply_defaults(session, messages, client_name)

    # Deduplicate compliance alerts
    seen = set()
    unique_alerts = []
    for a in compliance_alerts:
        key = (a["type"], a["match"])
        if key not in seen:
            seen.add(key)
            unique_alerts.append(a)

    session["compliance_alerts"] = unique_alerts
    return session


def _apply_defaults(session: Dict[str, Any], messages: list, client_name: str) -> Dict[str, Any]:
    """Fallback defaults if Groq API is unavailable."""
    session["client_issue"] = "General Inquiry"
    session["bot_answer"] = "N/A"
    session["sentiment"] = {"positive": 0, "neutral": 1, "negative": 0}
    session["urgency"] = "Low"
    session["intent"] = "Support Inquiry"
    session["topics"] = ["General Support"]
    session["overall_resolved"] = "Unknown"
    for msg in messages:
        msg.setdefault("sentiment", "neutral")
    return session
