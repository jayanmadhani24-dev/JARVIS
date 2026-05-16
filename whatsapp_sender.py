"""WhatsApp message automation via WhatsApp Web + pyautogui."""

import logging
import re
import subprocess
import threading
import time
import webbrowser

import config

logger = logging.getLogger(__name__)


def _normalize_phone(phone: str) -> str:
    """Strip spaces/dashes, ensure + prefix."""
    phone = re.sub(r"[\s\-()]", "", phone)
    if not phone.startswith("+"):
        phone = "+" + phone
    return phone


def _fuzzy_match_contact(name: str) -> tuple[str, str] | None:
    """Find best matching contact name (case-insensitive, partial match)."""
    name_lower = name.lower()
    for contact, number in config.CONTACTS.items():
        if name_lower in contact.lower() or contact.lower() in name_lower:
            return contact, number
    return None


def send_whatsapp(contact: str, message: str) -> str:
    """Send a WhatsApp message via WhatsApp Web in a background thread for instant UI feedback."""
    match = _fuzzy_match_contact(contact)
    if not match:
        return f"No contact found matching '{contact}'. Available: {', '.join(config.CONTACTS.keys())}"
    contact_name, phone = match
    phone = _normalize_phone(phone)

    def _send():
        try:
            import pywhatkit as kit
            # pywhatkit opens WhatsApp Web and sends after a delay
            kit.sendwhatmsg_instantly(
                phone_no=phone,
                message=message,
                wait_time=10,
                tab_close=True,
            )
        except Exception as e:
            logger.error("WhatsApp send failed for %s: %s", contact_name, e)

    thread = threading.Thread(target=_send, daemon=True)
    thread.start()
    return f"Sending WhatsApp to {contact_name}: \"{message}\""


def list_contacts() -> str:
    if not config.CONTACTS:
        return "No contacts configured."
    lines = ["Saved contacts:"]
    for name, number in config.CONTACTS.items():
        lines.append(f"  • {name}: {number}")
    return "\n".join(lines)
