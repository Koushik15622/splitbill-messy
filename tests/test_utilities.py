import os
import runpy

import pytest

from app.config import currency_label, database_path
from app.currency_utils import as_money, format_paise, parse_paise
from app.exceptions import swallow


def test_demo_restores_configuration(client, capsys):
    previous = database_path()
    runpy.run_module("app.demo", run_name="__main__")
    output = capsys.readouterr().out
    assert "Dev pays Asha ₹34.00" in output
    assert "Rhea pays Asha ₹33.00" in output
    assert os.environ["SPLITBILL_DB"] == previous


def test_legacy_configuration(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    monkeypatch.setenv("DB_PATH", "old.db")
    monkeypatch.setenv("CURRENCY", "INR")
    assert database_path() == "old.db"
    assert currency_label() == "INR"


def test_currency_compatibility():
    assert as_money("Rs 1.5") == "1.50"
    assert as_money(1.5) == 1.5
    assert parse_paise("1.01") == 101
    assert format_paise(-101) == "-1.01"


@pytest.mark.parametrize("amount", ["1.001", "Rs 1.00", "1.00\n", 1.0])
def test_parser_rejects_malformed_values_outside_http(amount):
    with pytest.raises(ValueError, match="amount"):
        parse_paise(amount)


@pytest.mark.parametrize("error", [KeyError, ValueError])
def test_unexpected_errors_propagate(error):
    @swallow
    def broken():
        raise error("internal")

    with pytest.raises(error):
        broken()
