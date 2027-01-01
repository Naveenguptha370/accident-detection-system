"""Validate password complexity requirements."""


def validate_password_strength(password: str) -> list[str]:
    errors: list[str] = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long")
    if not any(ch.isupper() for ch in password):
        errors.append("Include at least one uppercase letter")
    if not any(ch.isdigit() for ch in password):
        errors.append("Include at least one digit")
    return errors
