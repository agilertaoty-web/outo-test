from app import ticket_store


def _device_payload(device_name: str, role: str):
    return {
        "device_name": device_name,
        "role": role,
        "config_request": {
            "scene": "route_publish",
            "basic": {
                "hostname": device_name,
                "device_model": "NE40E-X8",
                "management_ip": "127.0.0.1",
                "management_gateway": "127.0.0.1",
                "ntp_server1": "127.0.0.1",
                "local_user": "admin",
                "local_password": "x",
            },
            "loopbacks": [{"loopback_id": 0, "ip_address": "127.0.0.1", "mask": "255.255.255.255"}],
            "route_publish_scenario": {
                "device_name": device_name,
                "prefix_list_name": "HBYD-5G-V4",
                "prefix_entries": [{"index": 1100, "ip": "211.137.62.235", "mask": 32}],
            },
        },
    }


def _bundle_request():
    return {
        "bundle_name": "core-cutover-001",
        "execution_order": "secondary_first",
        "devices": [
            _device_payload("CORE-A", "primary"),
            _device_payload("CORE-B", "secondary"),
        ],
    }


def test_create_pair_bundle_ticket(client, tmp_path):
    ticket_store.DB_PATH = str(tmp_path / "change_tickets.db")
    ticket_store.init_ticket_db()

    resp = client.post("/api/pair-bundles/tickets", json={"bundle_request": _bundle_request()})
    assert resp.status_code == 200
    data = resp.json()
    assert data["scene"] == "pair_route_publish"
    assert data["state"] == "draft"
    assert data["pair_progress"]["next_step"] == 1
    assert len(data["pair_progress"]["steps"]) == 6


def test_pair_bundle_ticket_step_order_and_block(client, tmp_path):
    ticket_store.DB_PATH = str(tmp_path / "change_tickets.db")
    ticket_store.init_ticket_db()

    create_resp = client.post("/api/pair-bundles/tickets", json={"bundle_request": _bundle_request()})
    ticket_id = create_resp.json()["id"]

    bad_order_resp = client.post(
        f"/api/pair-bundles/tickets/{ticket_id}/steps/2/complete",
        json={"outcome": "PASS", "notes": "try skip"},
    )
    assert bad_order_resp.status_code == 400
    assert "当前可执行步骤是 1" in bad_order_resp.json()["detail"]

    step1_resp = client.post(
        f"/api/pair-bundles/tickets/{ticket_id}/steps/1/complete",
        json={"outcome": "PASS", "notes": "precheck ok"},
    )
    assert step1_resp.status_code == 200
    assert step1_resp.json()["state"] == "precheck_pass"

    step2_resp = client.post(
        f"/api/pair-bundles/tickets/{ticket_id}/steps/2/complete",
        json={"outcome": "PASS", "notes": "script applied"},
    )
    assert step2_resp.status_code == 200
    assert step2_resp.json()["state"] == "executed"

    step3_fail_resp = client.post(
        f"/api/pair-bundles/tickets/{ticket_id}/steps/3/complete",
        json={"outcome": "FAIL", "notes": "alarm detected"},
    )
    assert step3_fail_resp.status_code == 200
    step3_data = step3_fail_resp.json()
    assert step3_data["state"] == "rollback_required"
    assert step3_data["pair_progress"]["blocked"] is True

    blocked_resp = client.post(
        f"/api/pair-bundles/tickets/{ticket_id}/steps/4/complete",
        json={"outcome": "PASS", "notes": "should be blocked"},
    )
    assert blocked_resp.status_code == 400
    assert "当前任务包已阻塞" in blocked_resp.json()["detail"]


def test_get_pair_bundle_ticket_reject_non_pair_scene(client, tmp_path):
    ticket_store.DB_PATH = str(tmp_path / "change_tickets.db")
    ticket_store.init_ticket_db()
    normal_ticket = ticket_store.create_ticket("route_publish", {"device": "PE1"})

    resp = client.get(f"/api/pair-bundles/tickets/{normal_ticket['id']}")
    assert resp.status_code == 400
    assert "不是双机任务包工单" in resp.json()["detail"]


def test_retry_failed_pair_bundle_step_unblocks_ticket(client, tmp_path):
    ticket_store.DB_PATH = str(tmp_path / "change_tickets.db")
    ticket_store.init_ticket_db()

    create_resp = client.post("/api/pair-bundles/tickets", json={"bundle_request": _bundle_request()})
    ticket_id = create_resp.json()["id"]

    client.post(f"/api/pair-bundles/tickets/{ticket_id}/steps/1/complete", json={"outcome": "PASS", "notes": "ok"})
    client.post(f"/api/pair-bundles/tickets/{ticket_id}/steps/2/complete", json={"outcome": "PASS", "notes": "ok"})
    fail_resp = client.post(
        f"/api/pair-bundles/tickets/{ticket_id}/steps/3/complete",
        json={"outcome": "FAIL", "notes": "postcheck fail"},
    )
    assert fail_resp.status_code == 200
    assert fail_resp.json()["state"] == "rollback_required"

    retry_resp = client.post(
        f"/api/pair-bundles/tickets/{ticket_id}/steps/3/retry",
        json={"reason": "clear alarm and retry"},
    )
    assert retry_resp.status_code == 200
    data = retry_resp.json()
    assert data["state"] == "executed"
    assert data["pair_progress"]["blocked"] is False
    assert data["pair_progress"]["next_step"] == 3
    assert len(data["metadata"].get("pair_retry_audit", [])) == 1


def test_retry_non_failed_step_rejected(client, tmp_path):
    ticket_store.DB_PATH = str(tmp_path / "change_tickets.db")
    ticket_store.init_ticket_db()

    create_resp = client.post("/api/pair-bundles/tickets", json={"bundle_request": _bundle_request()})
    ticket_id = create_resp.json()["id"]

    client.post(f"/api/pair-bundles/tickets/{ticket_id}/steps/1/complete", json={"outcome": "PASS", "notes": "ok"})
    client.post(f"/api/pair-bundles/tickets/{ticket_id}/steps/2/complete", json={"outcome": "PASS", "notes": "ok"})
    client.post(
        f"/api/pair-bundles/tickets/{ticket_id}/steps/3/complete",
        json={"outcome": "FAIL", "notes": "postcheck fail"},
    )

    resp = client.post(
        f"/api/pair-bundles/tickets/{ticket_id}/steps/2/retry",
        json={"reason": "should fail"},
    )
    assert resp.status_code == 400
    assert "仅支持重试失败步骤" in resp.json()["detail"]
