from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.currency_utils import AMOUNT_PATTERN, parse_paise


def _name(value: str) -> str:
    if not value.strip():
        raise ValueError("blank name")
    return value


def _unique(names: list[str]) -> list[str]:
    if len(set(names)) != len(names):
        raise ValueError("duplicate participant")
    return names


def _amount(value: str) -> str:
    parse_paise(value)
    return value


Name = Annotated[str, AfterValidator(_name)]
Amount = Annotated[str, Field(pattern=AMOUNT_PATTERN), AfterValidator(_amount)]
Participants = Annotated[list[Name], Field(min_length=1), AfterValidator(_unique)]


class GroupCreate(BaseModel):
    name: Name
    participants: Participants


class Group(GroupCreate):
    id: int


class ExpenseCreate(BaseModel):
    payer: Name
    amount: Amount
    description: str
    participants: Participants = Field(default_factory=list, description="Omit for the full group")


class Expense(ExpenseCreate):
    id: int
    participants: Participants


class Transfer(BaseModel):
    sender: str = Field(alias="from")
    to: str
    amount: Amount


class Settlement(BaseModel):
    transfers: list[Transfer]


class Summary(BaseModel):
    summary: str


def group_payload(group_id, name, participants):
    return {"id": group_id, "name": name, "participants": list(participants)}


def expense_payload(expense_id, payer, amount, description, participants):
    return {
        "id": expense_id,
        "payer": payer,
        "amount": amount,
        "description": description,
        "participants": list(participants),
    }


def transfer_payload(frm, to, amount):
    return {"from": frm, "to": to, "amount": amount}
