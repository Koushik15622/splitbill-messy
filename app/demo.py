import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import create_app


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="splitbill-") as folder:
        path = str(Path(folder) / "dinner.db")
        with patch.dict(os.environ, SPLITBILL_DB=path), TestClient(create_app()) as client:
            _dinner(client)


def _dinner(client: TestClient) -> None:
    created = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    ).raise_for_status()
    group_id = created.json()["id"]
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    ).raise_for_status()
    settlement = client.get(f"/groups/{group_id}/settlement").raise_for_status().json()
    print("Asha paid ₹100.00 for dinner. Dev is listed first, so Dev should owe ₹34.00.")
    for transfer in settlement["transfers"]:
        print(f"{transfer['from']} pays {transfer['to']} ₹{transfer['amount']}")


if __name__ == "__main__":
    main()
