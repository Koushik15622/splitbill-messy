from fastapi import APIRouter

from app.db import insert_expense, list_expenses
from app.exceptions import InvalidExpense, swallow
from app.models import Expense, ExpenseCreate, Settlement, Summary, expense_payload
from app.notifications import format_summary
from app.routes_groups import require_group
from app.settlement_engine import settle

router = APIRouter(responses={404: {"description": "Missing group"}})


def _check_expense(payload: ExpenseCreate, members: list[str]) -> list[str]:
    known = set(members)
    if payload.payer not in known:
        raise InvalidExpense("payer")
    chosen = payload.participants or members
    if not known.issuperset(chosen):
        raise InvalidExpense("participant")
    return chosen


@router.post(
    "/groups/{group_id}/expenses",
    status_code=201,
    response_model=Expense,
    responses={400: {"description": "Unknown payer or participant"}},
)
@swallow
def post_expense(group_id: int, payload: ExpenseCreate):
    group = require_group(group_id)
    participants = _check_expense(payload, group["participants"])
    fields = (payload.payer, payload.amount, payload.description, participants)
    expense_id = insert_expense(group_id, *fields)
    return expense_payload(expense_id, *fields)


@router.get("/groups/{group_id}/settlement", response_model=Settlement)
@swallow
def read_settlement(group_id: int):
    group = require_group(group_id)
    return {"transfers": settle(list_expenses(group_id), group["participants"])}


@router.get("/groups/{group_id}/summary", response_model=Summary)
@swallow
def read_summary(group_id: int):
    group = require_group(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return {"summary": format_summary(group["name"], transfers)}
