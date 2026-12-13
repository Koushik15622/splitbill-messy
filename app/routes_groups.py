from fastapi import APIRouter

from app.db import get_group, insert_group
from app.exceptions import GroupNotFound, swallow
from app.models import Group, GroupCreate, group_payload

router = APIRouter()


def require_group(group_id: int) -> dict:
    group = get_group(group_id)
    if group is None:
        raise GroupNotFound("missing")
    return group


@router.post("/groups", status_code=201, response_model=Group)
def post_group(payload: GroupCreate):
    group_id = insert_group(payload.name, payload.participants)
    return group_payload(group_id, payload.name, payload.participants)


@router.get(
    "/groups/{group_id}", response_model=Group, responses={404: {"description": "Missing group"}}
)
@swallow
def read_group(group_id: int):
    return require_group(group_id)
