import re
from datetime import datetime
from typing import List, Dict, Any, Tuple

# Regex patterns for different WhatsApp export formats
# Format 1 (Android/Standard): 18/10/21, 14:32 - Sender: Message
# Format 2 (iOS/Brackets): [18/10/21, 14:32:05] Sender: Message
# Format 3 (Alternate hyphens): 18-10-2021, 14:32:05 - Sender: Message
PATTERNS = [
    re.compile(r"^\[?(?P<date>\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}),\s(?P<time>\d{1,2}:\d{2}(?::\d{2})?)\]?\s?-\s?(?P<sender>[^:]+):\s(?P<message>.*)$"),
    re.compile(r"^\[(?P<date>\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}),\s(?P<time>\d{1,2}:\d{2}(?::\d{2})?)\]\s(?P<sender>[^:]+):\s(?P<message>.*)$"),
    re.compile(r"^\[(?P<time>\d{1,2}:\d{2}\s?[APap][Mm]),\s(?P<date>\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})\]\s(?P<sender>[^:]+):\s(?P<message>.*)$")
]

# System messages pattern (e.g. "Messages and calls are end-to-end encrypted")
SYSTEM_PATTERNS = [
    re.compile(r"security code changed"),
    re.compile(r"end-to-end encrypted"),
    re.compile(r"created this group"),
    re.compile(r"joined using this group's invite link"),
    re.compile(r"messages you send to this chat")
]

def parse_whatsapp_date(date_str: str) -> datetime:
    """
    Parses a date string from WhatsApp export into a datetime object.
    Supports yy and yyyy formats.
    """
    date_str = date_str.replace("-", "/")
    parts = date_str.split("/")
    if len(parts) == 3:
        # Normalize year to 4 digits
        if len(parts[2]) == 2:
            parts[2] = "20" + parts[2]
        date_str = "/".join(parts)
        
    for fmt in ("%d/%m/%Y", "%m/%d/%Y", "%d/%m/%y", "%m/%d/%y"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    # Fallback to current datetime if it fails
    return datetime.now()

def parse_whatsapp_datetime(date_str: str, time_str: str) -> datetime:
    """
    Combines date and time strings and parses into a datetime object.
    Supports 24h formats and 12h AM/PM formats.
    """
    parsed_date = parse_whatsapp_date(date_str)
    
    # Handle AM/PM format
    time_upper = time_str.upper()
    is_pm = "PM" in time_upper
    is_am = "AM" in time_upper
    
    # Strip AM/PM letters and trim spaces
    clean_time_str = time_upper.replace("AM", "").replace("PM", "").strip()
    
    # Parse time: HH:MM or HH:MM:SS
    time_parts = clean_time_str.split(":")
    hour = int(time_parts[0])
    minute = int(time_parts[1])
    second = int(time_parts[2]) if len(time_parts) > 2 else 0
    
    # Convert 12h to 24h if AM/PM was present
    if is_pm and hour < 12:
        hour += 12
    if is_am and hour == 12:
        hour = 0
        
    return parsed_date.replace(hour=hour, minute=minute, second=second)

def is_system_message(text: str) -> bool:
    """
    Checks if a parsed line is a WhatsApp system event rather than a real chat message.
    """
    for p in SYSTEM_PATTERNS:
        if p.search(text.lower()):
            return True
    return False

def parse_chat_log(raw_text: str) -> List[Dict[str, Any]]:
    """
    Parses raw WhatsApp log text into a structured list of message dictionaries.
    Assembles multi-line messages.
    """
    lines = raw_text.splitlines()
    parsed_messages = []
    current_message = None

    for line in lines:
        line = line.strip()
        if not line:
            continue

        matched = False
        # Try to match the line against our WhatsApp formats
        for pattern in PATTERNS:
            match = pattern.match(line)
            if match:
                data = match.groupdict()
                sender = data["sender"].strip()
                message_body = data["message"].strip()

                if is_system_message(sender) or is_system_message(message_body):
                    continue

                # Parse timestamp
                try:
                    dt = parse_whatsapp_datetime(data["date"], data["time"])
                except Exception:
                    dt = datetime.now()

                # If we have a pending message, save it
                if current_message:
                    parsed_messages.append(current_message)

                # Initialize new message
                current_message = {
                    "datetime": dt,
                    "date": dt.strftime("%Y-%m-%d"),
                    "time": dt.strftime("%H:%M:%S"),
                    "hour": dt.hour,
                    "sender": sender,
                    "message": message_body,
                    "pii_matches": [],
                    "restricted_matches": [],
                    "sentiment": "neutral"  # Will be populated by analyzer
                }
                matched = True
                break

        # If it doesn't match a new message timestamp, append it to the current message (multi-line)
        if not matched:
            if current_message:
                current_message["message"] += "\n" + line

    # Append the last message
    if current_message:
        parsed_messages.append(current_message)

    return parsed_messages

def split_into_sessions(messages: List[Dict[str, Any]], session_gap_seconds: int = 3600) -> List[Dict[str, Any]]:
    """
    Groups sorted messages into separate session threads.
    A new session is started if the gap between consecutive messages is > session_gap_seconds (default 1 hour).
    """
    if not messages:
        return []

    # Sort messages chronologically by datetime
    sorted_msgs = sorted(messages, key=lambda x: x["datetime"])
    
    sessions = []
    current_session_msgs = [sorted_msgs[0]]
    
    for msg in sorted_msgs[1:]:
        prev_msg = current_session_msgs[-1]
        time_diff = (msg["datetime"] - prev_msg["datetime"]).total_seconds()
        
        if time_diff > session_gap_seconds:
            # Save completed session and start a new one
            sessions.append(current_session_msgs)
            current_session_msgs = [msg]
        else:
            current_session_msgs.append(msg)
            
    if current_session_msgs:
        sessions.append(current_session_msgs)

    # Convert session message lists into structured session dictionaries
    structured_sessions = []
    for idx, sess_msgs in enumerate(sessions):
        # Identify bot vs client senders
        unique_senders = list(set(m["sender"] for m in sess_msgs))
        bot_sender = None
        client_sender = None
        
        # Simple heuristic: sender containing bot/support/assistant/ai is the chatbot
        for sender in unique_senders:
            s_lower = sender.lower()
            if any(kw in s_lower for kw in ["bot", "support", "assistant", "ai", "system"]):
                bot_sender = sender
                break
                
        # The other sender is the client
        clients = [s for s in unique_senders if s != bot_sender]
        client_sender = clients[0] if clients else (unique_senders[0] if unique_senders else "Client")

        # Strip datetime object before JSON serialization
        serializable_msgs = []
        inbound_count = 0
        outbound_count = 0
        
        # Trend data aggregation: group message volume by hour
        hourly_distribution = [0] * 24
        
        for m in sess_msgs:
            # Count inbound vs outbound volumes
            if m["sender"] == bot_sender:
                outbound_count += 1
            else:
                inbound_count += 1
                
            hourly_distribution[m["datetime"].hour] += 1
            
            msg_copy = m.copy()
            # Remove datetime object as it cannot serialize to JSON directly
            if "datetime" in msg_copy:
                del msg_copy["datetime"]
            serializable_msgs.append(msg_copy)

        first_msg = sess_msgs[0]
        structured_sessions.append({
            "session_id": f"session_{idx + 1}",
            "client_name": client_sender,
            "date": first_msg["date"],
            "client_issue": "General Inquiry",  # To be overridden by analyzer
            "urgency": "None",                  # To be overridden by analyzer
            "sentiment": {"positive": 0, "neutral": len(serializable_msgs), "negative": 0},
            "messages": serializable_msgs,
            "message_count": len(serializable_msgs),
            "trends": {
                "labels": ["Inbound (Client)", "Outbound (Bot)"],
                "inbound": [inbound_count],
                "outbound": [outbound_count]
            },
            "peak_hours": {
                "labels": [f"{h}:00" for h in range(24)],
                "counts": hourly_distribution
            },
            "topics": [],
            "compliance_alerts": []
        })

    return structured_sessions
