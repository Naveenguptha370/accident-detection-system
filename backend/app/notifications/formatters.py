"""Channel-specific alert formatting helpers."""


def format_telegram_alert(code: str, location: str, severity: str, confidence: float) -> str:
    return (
        f"*{severity.upper()} Suspected Accident*\n"
        f"ID: `{code}`\nLocation: {location}\n"
        f"Event Confidence: {confidence * 100:.1f}%\n"
        f"_Human verification required before dispatch._"
    )
