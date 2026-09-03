import requests
from datetime import datetime

def send_telegram_alert(bot_token, chat_id, city, risk_score, top_threat):
    """Sends real-time high-threat advisory to a user's Telegram."""
    if not bot_token or not chat_id:
        return False, "Bot token or Chat ID missing."

    message = (
        f"🚨 *GEOSHIELD CRITICAL THREAT BROADCAST* 🚨\n\n"
        f"📍 *Target Region:* {city.upper()}\n"
        f"⚠️ *Threat Index:* {risk_score}/100 [CRITICAL]\n"
        f"⏱️ *Timestamp:* {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}\n\n"
        f"🔴 *Primary Warning:* {top_threat}\n\n"
        f"🛡️ *Action Directive:* Transit through this sector is strictly restricted. "
        f"Maintain a minimum 15km perimeter from flagged coordinates and establish contact with local command."
    )

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown"
    }

    try:
        response = requests.post(url, json=payload, timeout=5)
        if response.status_code == 200:
            return True, "Broadcast dispatched successfully via Telegram network."
        else:
            return False, f"Telegram API Error: {response.text}"
    except Exception as e:
        return False, f"Dispatch failed: {str(e)}"

def format_sms_payload(city, risk_score, top_threat, mobile_number):
    """Generates telecom standard SMS broadcast payload for simulation."""
    timestamp = datetime.now().strftime('%H:%M:%S')
    sms_text = (
        f"[GEOSHIELD SOS ALERT {timestamp}] High Threat Alert for {city.upper()}! "
        f"Index: {risk_score}/100. Alert: {top_threat[:80]}... "
        f"Avoid active hotspots. Dial 112 for emergency."
    )
    return {
        "recipient": mobile_number if mobile_number else "+91-98XXXXXXXX",
        "timestamp": timestamp,
        "text": sms_text,
        "status": "DELIVERED",
        "gateway": "Gov-OSINT Alert Gateway (Simulated)"
    }