import random

import pytest

from app.settlement_engine import balances_for, settle


def test_transfers_clear_balances_across_multiple_expenses():
    # Independently allocate one rupee at a time, cycling through each expense's order.
    rng = random.Random(42)
    for _ in range(1000):
        members = list("ABCDEFGH")[: rng.randint(1, 8)]
        balances = dict.fromkeys(members, 0)
        expenses = []
        for _ in range(rng.randint(0, 12)):
            payer = rng.choice(members)
            people = rng.sample(members, rng.randint(1, len(members)))
            amount = rng.randint(1, 250)
            expenses.append(dict(payer=payer, amount=f"{amount}.00", participants=people))
            balances[payer] += amount
            for index in range(amount):
                balances[people[index % len(people)]] -= 1
        for transfer in settle(expenses, members):
            assert transfer["amount"].endswith(".00")
            paid = int(transfer["amount"][:-3])
            assert 0 < paid <= min(-balances[transfer["from"]], balances[transfer["to"]])
            balances[transfer["from"]] += paid
            balances[transfer["to"]] -= paid
        assert not any(balances.values())


def transfers(client, group):
    response = client.get(f"{group}/settlement")
    assert response.status_code == 200
    return sorted((t["from"], t["to"], t["amount"]) for t in response.json()["transfers"])


@pytest.mark.parametrize(
    "amount, participants, expected",
    [
        ("100.00", {}, [("Dev", "Asha", "34.00"), ("Rhea", "Asha", "33.00")]),
        ("101.00", {}, [("Dev", "Asha", "34.00"), ("Rhea", "Asha", "34.00")]),
        ("1.00", {"participants": ["Rhea", "Dev", "Asha"]}, [("Rhea", "Asha", "1.00")]),
        (
            "20.00",
            {"participants": ["Dev", "Rhea"]},
            [("Dev", "Asha", "10.00"), ("Rhea", "Asha", "10.00")],
        ),
        ("99.00", {"participants": ["Asha"]}, []),
    ],
)
def test_split(client, group, bill, amount, participants, expected):
    payload = {**bill, "amount": amount, **participants}
    result = client.post(f"{group}/expenses", json=payload)
    assert result.status_code == 201
    assert result.json()["participants"] == participants.get(
        "participants", ["Dev", "Rhea", "Asha"]
    )
    assert transfers(client, group) == expected


def test_multiple_payers(client, group, bill):
    assert transfers(client, group) == []
    for payer in ["Asha", "Dev", "Rhea"]:
        result = client.post(f"{group}/expenses", json={**bill, "payer": payer, "amount": "90.00"})
        assert result.status_code == 201
    assert transfers(client, group) == []


def test_large_exact_balance():
    members = ["A", "B"]
    expenses = [dict(payer="A", amount="9007199254740993.00", participants=["B"])]
    assert balances_for(expenses, members)["A"] == 9007199254740993
    assert settle(expenses, members) == [{"from": "B", "to": "A", "amount": "9007199254740993.00"}]
