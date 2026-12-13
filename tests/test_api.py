import pytest


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "  "},
        {"name": None},
        {"participants": []},
        {"participants": [" "]},
        {"participants": ["Dev", "Dev"]},
        {"participants": [1]},
    ],
)
def test_invalid_group(client, changes):
    data = {"name": "Trip", "participants": ["Dev"], **changes}
    assert client.post("/groups", json=data).status_code in (400, 422)


@pytest.mark.parametrize(
    "changes",
    [
        {"payer": "Unknown"},
        {"payer": " "},
        {"participants": ["Unknown"]},
        {"participants": ["Dev", "Dev"]},
        {"participants": []},
        {"participants": None},
        {"description": 123},
        *[
            {"amount": value}
            for value in (
                "0.00",
                "-1.00",
                "1",
                "1.0",
                "1.000",
                "NaN",
                "inf",
                "Rs1.00",
                None,
                1,
                True,
            )
        ],
    ],
)
def test_invalid_expense(client, group, bill, changes):
    response = client.post(f"{group}/expenses", json={**bill, **changes})
    assert response.status_code in (400, 422)
    assert client.get(f"{group}/settlement").json() == {"transfers": []}


@pytest.mark.parametrize("field", ["amount", "description", "payer"])
def test_missing_field(client, group, bill, field):
    del bill[field]
    assert client.post(f"{group}/expenses", json=bill).status_code in (400, 422)


def test_missing_group(client, bill):
    for suffix in ("", "/summary", "/settlement"):
        assert client.get("/groups/999" + suffix).status_code == 404
    assert client.post("/groups/999/expenses", json=bill).status_code == 404


def test_names_and_summary(client, bill, monkeypatch):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    payload = {"name": "Pat's", "participants": ["O'Brien", " Dev "]}
    result = client.post("/groups", json=payload).json()
    url = f"/groups/{result['id']}"
    assert client.get(url).json() == {"id": result["id"], **payload}
    assert client.get(url + "/summary").json() == {"summary": "Pat's is settled"}
    data = {**bill, "payer": "O'Brien", "description": "Pat's dinner"}
    assert client.post(url + "/expenses", json=data).status_code == 201
    assert client.get(url + "/summary").json() == {
        "summary": "Pat's |  Dev  pays O'Brien INR 50.00"
    }


def test_openapi(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path in ("/groups", "/groups/{group_id}/expenses"):
        post = paths[path]["post"]
        assert "201" in post["responses"]
        assert "$ref" in post["requestBody"]["content"]["application/json"]["schema"]
    assert "404" in paths["/groups/{group_id}/settlement"]["get"]["responses"]
