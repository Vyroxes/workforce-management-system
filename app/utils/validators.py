import re


def required_text(value, label, maximum=100):
    value = str(value).strip()
    if not value or len(value) > maximum:
        raise ValueError(f"{label}: wpisz od 1 do {maximum} znaków.")
    return value


def validate_login(value):
    value = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,80}", value):
        raise ValueError("Login: 3–80 znaków (litery bez polskich znaków, cyfry, _, ., -).")
    return value


def validate_password(value):
    if not 12 <= len(value) <= 128 or not value.strip():
        raise ValueError("Hasło musi mieć od 12 do 128 znaków. Możesz użyć długiej frazy.")
    return value


def validate_email(value):
    value = value.strip()
    if len(value) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        raise ValueError("Podaj poprawny adres e-mail.")
    return value
