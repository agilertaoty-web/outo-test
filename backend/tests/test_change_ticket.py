from pathlib import Path

import pytest

from app import ticket_store


@pytest.fixture
def temp_ticket_db(tmp_path):
    db_path = tmp_path / "change_tickets.db"
    ticket_store.DB_PATH = str(db_path)
    ticket_store.init_ticket_db()
    return db_path


def test_create_and_get_ticket(temp_ticket_db):
    created = ticket_store.create_ticket("route_publish", {"device": "PE1"})
    loaded = ticket_store.get_ticket(created["id"])
    assert loaded is not None
    assert loaded["scene"] == "route_publish"
    assert loaded["state"] == "draft"
    assert loaded["payload"]["device"] == "PE1"


def test_ticket_transition_happy_path(temp_ticket_db):
    ticket = ticket_store.create_ticket("route_publish", {"device": "PE1"})
    ticket = ticket_store.transition_ticket(ticket["id"], "pass_precheck", {"precheck_result": {"overall": "PASS"}})
    assert ticket["state"] == "precheck_pass"
    ticket = ticket_store.transition_ticket(ticket["id"], "generate_config")
    assert ticket["state"] == "generated"
    ticket = ticket_store.transition_ticket(ticket["id"], "mark_executed")
    assert ticket["state"] == "executed"
    ticket = ticket_store.transition_ticket(ticket["id"], "pass_postcheck", {"postcheck_result": {"overall": "PASS"}})
    assert ticket["state"] == "postcheck_pass"
    assert ticket["postcheck_result"]["overall"] == "PASS"


def test_ticket_evidence_archived(temp_ticket_db):
    ticket = ticket_store.create_ticket("route_publish", {"device": "PE1"})
    pre_ev = {
        "evidence_text": "=== CMD: display alarm active ===\nNo active alarm.\n=== END ===",
        "config_log_text": "sysname PE1",
        "collect_time": "2026-02-12 21:30:00 +08:00",
    }
    ticket = ticket_store.transition_ticket(
        ticket["id"],
        "pass_precheck",
        {"precheck_result": {"overall": "PASS"}, "precheck_evidence": pre_ev},
    )
    assert ticket["precheck_evidence"]["collect_time"] == "2026-02-12 21:30:00 +08:00"

    ticket = ticket_store.transition_ticket(ticket["id"], "generate_config")
    ticket = ticket_store.transition_ticket(ticket["id"], "mark_executed")
    post_ev = {
        "evidence_text": "=== CMD: display bgp routing-table 211.137.62.235 ===\n...\n=== END ===",
        "config_log_text": "ip ip-prefix HBYD-5G-V4 index 1100 permit 211.137.62.235 32",
        "collect_time": "2026-02-12 22:00:00 +08:00",
    }
    ticket = ticket_store.transition_ticket(
        ticket["id"],
        "pass_postcheck",
        {"postcheck_result": {"overall": "PASS"}, "postcheck_evidence": post_ev},
    )
    assert ticket["postcheck_evidence"]["collect_time"] == "2026-02-12 22:00:00 +08:00"


def test_ticket_transition_invalid_action(temp_ticket_db):
    ticket = ticket_store.create_ticket("route_publish", {})
    with pytest.raises(ValueError):
        ticket_store.transition_ticket(ticket["id"], "generate_config")


def test_list_tickets_filter_by_state(temp_ticket_db):
    t1 = ticket_store.create_ticket("route_publish", {"device": "PE1"})
    t2 = ticket_store.create_ticket("route_publish", {"device": "PE2"})
    ticket_store.transition_ticket(t2["id"], "pass_precheck", {"precheck_result": {"overall": "PASS"}})

    draft_items = ticket_store.list_tickets(scene="route_publish", state="draft", limit=20)
    assert any(item["id"] == t1["id"] for item in draft_items)
    assert all(item["state"] == "draft" for item in draft_items)
