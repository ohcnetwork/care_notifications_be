from care.utils import sms


def send_sms(phone_numbers: list[str], content: str) -> None:
    """Send through CARE's SMS backend; raises on failure so the caller can retry."""
    sms.send_text_message(content=content, recipients=phone_numbers)
