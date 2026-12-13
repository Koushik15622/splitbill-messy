import re


def parse_paise(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+\.[0-9]{2}", value):
        raise ValueError("amount")
    paise = int(value.replace(".", ""))
    if paise <= 0:
        raise ValueError("amount")
    return paise


def to_float(value):
    if isinstance(value, str):
        value = value.strip().replace("Rs", "").replace("₹", "")
    return float(value)


def round_rupees(value):
    return round(to_float(value), 2)


def as_money(value):
    # Sometimes a string, sometimes a float. Callers guess.
    if isinstance(value, str):
        return f"{round_rupees(value):.2f}"
    return round(value, 2)
