from app.config import currency_label


def format_summary(group_name, transfers):
    if not transfers:
        return f"{group_name} is settled"
    currency = currency_label()
    lines = [group_name]
    for transfer in transfers:
        lines.append(f"{transfer['from']} pays {transfer['to']} {currency} {transfer['amount']}")
    return " | ".join(lines)
