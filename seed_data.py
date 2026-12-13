"""Add a new group with two dinners that use different participant orders."""

from fastapi.testclient import TestClient

from app.main import create_app


def load(client: TestClient) -> int:
    members = ["Dev", "Rhea", "Asha"]
    created = client.post("/groups", json={"name": "Friday dinner", "participants": members})
    group_id = created.raise_for_status().json()["id"]
    for participants in (["Asha", "Dev", "Rhea"], members):
        client.post(
            f"/groups/{group_id}/expenses",
            json={
                "payer": "Asha",
                "amount": "100.00",
                "description": "dinner",
                "participants": participants,
            },
        ).raise_for_status()
    return group_id


if __name__ == "__main__":
    with TestClient(create_app()) as client:
        group_id = load(client)
        print(client.get(f"/groups/{group_id}/summary").raise_for_status().json()["summary"])
