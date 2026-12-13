import json

import pytest

from scripts.parse_issue import main
from seed_data import load


def test_seed_two_dinners(client):
    group_id = load(client)
    transfers = client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    assert sorted((t["from"], t["to"], t["amount"]) for t in transfers) == [
        ("Dev", "Asha", "67.00"),
        ("Rhea", "Asha", "66.00"),
    ]


@pytest.mark.parametrize(
    "path,city,valid",
    [
        ("owner/repo", "blr", True),
        ("owner/repo/", "other", True),
        ("owner", "blr", False),
        ("owner/repo/issues", "blr", False),
        ("owner/repo", "", False),
        ("owner/repo", "unknown", False),
    ],
)
def test_issue(tmp_path, monkeypatch, capsys, path, city, valid):
    url = "https://github.com/" + path
    body = f"### Fork URL\n\n{url}\n\n### City\n\n{city}"
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"issue": {"number": 1, "body": body}}))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    if valid:
        main()
        assert json.loads(capsys.readouterr().out) == {"fork_url": url, "city": city, "number": 1}
    else:
        with pytest.raises(SystemExit):
            main()
