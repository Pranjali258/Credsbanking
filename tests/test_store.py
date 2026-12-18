import pytest

from credsbanking import store


def _file(path):
    return store.submit(
        business_name="Sunita Tailors",
        owner_name="Sunita",
        trade="tailor",
        district="Bhilwara",
        state="Rajasthan",
        amount=300000,
        score=72,
        band="good",
        plan=[],
        file_json="{}",
        draft_md="",
        documents=[],
        path=path,
    )


def _event_count(path):
    with store.connect(path) as con:
        return con.execute("SELECT COUNT(*) FROM events").fetchone()[0]


@pytest.mark.parametrize("reference_format", [
    lambda ref: ref.lower(),
    lambda ref: f"  {ref.lower()}  ",
])
def test_update_status_normalizes_reference(tmp_path, reference_format):
    path = tmp_path / "store.db"
    ref = _file(path)

    store.update_status(
        reference_format(ref),
        "under_review",
        "Application reviewed.",
        path=path,
    )

    app = store.get(ref, path)
    assert app["status"] == "under_review"

    with store.connect(path) as con:
        event = con.execute(
            "SELECT ref FROM events ORDER BY id DESC LIMIT 1"
        ).fetchone()

    assert event["ref"] == ref


def test_update_status_unknown_reference_writes_nothing(tmp_path):
    path = tmp_path / "store.db"
    ref = _file(path)
    events_before = _event_count(path)

    with pytest.raises(KeyError):
        store.update_status(
            "CB-UNKNOWN-12345",
            "under_review",
            "Should not be recorded.",
            path=path,
        )

    assert _event_count(path) == events_before
    assert store.get(ref, path)["status"] == "received"

def test_update_status_backdates_normalized_reference(tmp_path):
    path = tmp_path / "store.db"
    ref = _file(path)
    backdated_at = "2026-11-15T10:30:00"

    store.update_status(
        f"  {ref.lower()}  ",
        "under_review",
        "Backdated review.",
        path=path,
        at=backdated_at,
    )

    app = store.get(ref, path)
    assert app["status"] == "under_review"
    assert app["updated_at"] == backdated_at

    event = next(
    event for event in app["events"]
    if event["status"] == "under_review"
)
    assert event["ref"] == ref
    assert event["at"] == backdated_at
