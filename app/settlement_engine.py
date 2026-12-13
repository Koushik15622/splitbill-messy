from decimal import Decimal

from app.currency_utils import format_paise, parse_paise
from app.models import transfer_payload


def _balances_in_paise(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        # The starter rounded some sub-paise expenses down to zero in storage.
        if expense["amount"] == "0.00":
            continue
        amount = parse_paise(expense["amount"])
        participants = expense["participants"] or list(members)
        rupees, paise = divmod(amount, 100)
        share, extra = divmod(rupees, len(participants))
        balances[expense["payer"]] += amount
        for index, person in enumerate(participants):
            balances[person] -= 100 * (share + (index < extra))
        # Any fraction of a rupee goes to the next participant in order.
        balances[participants[extra]] -= paise
    return balances


def balances_for(expenses, members):
    balances = _balances_in_paise(expenses, members)
    return {name: Decimal(format_paise(value)) for name, value in balances.items()}


def settle(expenses, members):
    balances = _balances_in_paise(expenses, members)
    debtors = sorted((-amount, name) for name, amount in balances.items() if amount < 0)
    creditors = sorted((amount, name) for name, amount in balances.items() if amount > 0)
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        owed, debtor = debtors[i]
        due, creditor = creditors[j]
        paid = min(owed, due)
        transfers.append(transfer_payload(debtor, creditor, format_paise(paid)))
        owed -= paid
        due -= paid
        debtors[i] = (owed, debtor)
        creditors[j] = (due, creditor)
        if owed <= 0:
            i += 1
        if due <= 0:
            j += 1
    return transfers
