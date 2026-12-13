import os


def database_path() -> str:
    return os.getenv("SPLITBILL_DB", os.getenv("DB_PATH", "splitbill.db"))


def currency_label() -> str:
    return os.getenv("SPLITBILL_CURRENCY", os.getenv("CURRENCY", "Rs"))
