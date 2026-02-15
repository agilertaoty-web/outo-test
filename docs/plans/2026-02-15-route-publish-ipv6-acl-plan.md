# Route Publish IPv6 + ACL Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add IPv6 prefix list + ACL + IPv6 precheck/rollback support to the existing route publish scenario (frontend + backend + tests).

**Architecture:** Extend schema wiring and frontend form for IPv6 prefix list name, update validation/command generation/templating to be IPv6-aware, and add targeted tests for mixed IPv4/IPv6 entries and ACL rollback behavior.

**Tech Stack:** FastAPI, Pydantic, Jinja2, Vue 3, Element Plus.

---

### Task 1: Add backend tests for IPv6 prefix list generation and commands

**Files:**
- Create: `/Users/taoyuan/backend/backend/tests/test_route_publish_ipv6_acl.py`

**Step 1: Write the failing test**

```python
from app.generator import generate_config
from app.schemas import ConfigRequest, BasicParams, RoutePublishScenario, RoutePublishPrefixEntry


def _base_req():
    return ConfigRequest(
        scene="route_publish",
        basic=BasicParams(
            hostname="R1",
            management_ip="127.0.0.1",
            management_gateway="127.0.0.1",
            ntp_server1="127.0.0.1",
            local_user="admin",
            local_password="",
        ),
        loopbacks=[{"loopback_id": 0, "ip_address": "127.0.0.1", "mask": "255.255.255.255", "isis_enable": False}],
    )


def test_route_publish_ipv6_prefix_and_precheck_commands():
    req = _base_req()
    req.route_publish_scenario = RoutePublishScenario(
        device_name="R1",
        prefix_list_name="HBYD-5G-V4",
        prefix_list_name_v6="HBYD-5G-V6",
        prefix_entries=[
            RoutePublishPrefixEntry(index=1100, ip="10.0.0.0", mask=24),
            RoutePublishPrefixEntry(index=1110, ip="2409:8080::", mask=48),
        ],
    )
    result = generate_config(req)
    text = result["full_config"]
    assert "ip ip-prefix HBYD-5G-V4 index 1100 permit 10.0.0.0 24" in text
    assert "ip ipv6-prefix HBYD-5G-V6 index 1110 permit 2409:8080:: 48" in text
    assert "display ip routing-table 10.0.0.0" in text
    assert "display ipv6 routing-table 2409:8080:: 48 lon" in text
```

**Step 2: Run test to verify it fails**

Run: `pytest /Users/taoyuan/backend/backend/tests/test_route_publish_ipv6_acl.py -v`
Expected: FAIL with missing IPv6 handling / command output

**Step 3: Write minimal implementation**

- Update `build_required_commands` to emit IPv6 routing-table commands for IPv6 entries.
- Ensure template emits `ip ipv6-prefix` with `prefix_list_name_v6` fallback.

**Step 4: Run test to verify it passes**

Run: `pytest /Users/taoyuan/backend/backend/tests/test_route_publish_ipv6_acl.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add /Users/taoyuan/backend/backend/tests/test_route_publish_ipv6_acl.py /Users/taoyuan/backend/backend/app/validation_engine.py /Users/taoyuan/backend/backend/app/templates/ne40e/route_publish_scenario.j2
git commit -m "test: add ipv6 prefix list and precheck coverage"
```

---

### Task 2: Add backend tests for ACL generation and rollback

**Files:**
- Create: `/Users/taoyuan/backend/backend/tests/test_route_publish_acl.py`

**Step 1: Write the failing test**

```python
from app.generator import generate_config
from app.schemas import ConfigRequest, BasicParams, RoutePublishScenario, RoutePublishPrefixEntry, AclRule


def _base_req():
    return ConfigRequest(
        scene="route_publish",
        basic=BasicParams(
            hostname="R1",
            management_ip="127.0.0.1",
            management_gateway="127.0.0.1",
            ntp_server1="127.0.0.1",
            local_user="admin",
            local_password="",
        ),
        loopbacks=[{"loopback_id": 0, "ip_address": "127.0.0.1", "mask": "255.255.255.255", "isis_enable": False}],
    )


def test_route_publish_acl_and_rollback():
    req = _base_req()
    req.route_publish_scenario = RoutePublishScenario(
        device_name="R1",
        prefix_list_name="HBYD-5G-V4",
        prefix_entries=[RoutePublishPrefixEntry(index=1100, ip="10.0.0.0", mask=24)],
        enable_acl=True,
        acl_rules=[AclRule(acl_number=2404, rule_id=10, source_ip="10.1.1.1", source_wildcard="0.0.0.0")],
    )
    text = generate_config(req)["full_config"]
    assert "acl 2404" in text
    assert "rule 10 permit source 10.1.1.1 0.0.0.0" in text
    assert "undo rule 10" in text
```

**Step 2: Run test to verify it fails**

Run: `pytest /Users/taoyuan/backend/backend/tests/test_route_publish_acl.py -v`
Expected: FAIL if ACL or rollback missing

**Step 3: Write minimal implementation**

- Ensure ACL blocks and rollback are present and correct in the template.
- Adjust validation if needed.

**Step 4: Run test to verify it passes**

Run: `pytest /Users/taoyuan/backend/backend/tests/test_route_publish_acl.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add /Users/taoyuan/backend/backend/tests/test_route_publish_acl.py /Users/taoyuan/backend/backend/app/templates/ne40e/route_publish_scenario.j2
git commit -m "test: cover acl generation and rollback"
```

---

### Task 3: Update backend validation logic for IPv6 prefix checks

**Files:**
- Modify: `/Users/taoyuan/backend/backend/app/validation_engine.py`

**Step 1: Write the failing test**

```python
import re
from app.validation_engine import evaluate_route_publish
from app.schemas import RoutePublishScenario, RoutePublishPrefixEntry


def test_ipv6_prefix_conflict_detects_existing():
    scenario = RoutePublishScenario(
        device_name="R1",
        prefix_list_name="HBYD-5G-V4",
        prefix_list_name_v6="HBYD-5G-V6",
        prefix_entries=[RoutePublishPrefixEntry(index=1100, ip="2409:8080::", mask=48)],
    )
    evidence = """
=== CMD: display ip ipv6-prefix HBYD-5G-V6 ===
ip ipv6-prefix HBYD-5G-V6 index 1100 permit 2409:8080:: 48
=== END ===
""".strip()
    res = evaluate_route_publish("precheck", scenario, evidence_raw=evidence, config_log="")
    ids = {item["check_id"]: item["status"] for item in res["items"]}
    assert ids["prefix_list_conflict"] == "PASS"
```

**Step 2: Run test to verify it fails**

Run: `pytest /Users/taoyuan/backend/backend/tests/test_validation_engine.py -k ipv6 -v`
Expected: FAIL until IPv6 prefix detection is added

**Step 3: Write minimal implementation**

- Extend `_evaluate_prefix_conflict` and `_evaluate_prefix_applied` to check IPv6 prefix list output if entry.ip_version == "ipv6".
- Use `display ip ipv6-prefix <name>` outputs and IPv6 regex.
- Update `build_required_commands` to include `display ip ipv6-prefix <name>` when IPv6 entries exist and prefix list name is available (v6 name or fallback).

**Step 4: Run test to verify it passes**

Run: `pytest /Users/taoyuan/backend/backend/tests/test_validation_engine.py -k ipv6 -v`
Expected: PASS

**Step 5: Commit**

```bash
git add /Users/taoyuan/backend/backend/app/validation_engine.py /Users/taoyuan/backend/backend/tests/test_validation_engine.py
git commit -m "feat: add ipv6 prefix checks for route publish"
```

---

### Task 4: Update frontend form to accept IPv6 prefix list name

**Files:**
- Modify: `/Users/taoyuan/backend/frontend/src/components/RoutePublishForm.vue`

**Step 1: Write the failing test**

N/A (frontend currently without automated tests)

**Step 2: Update form fields**

- Add input for `prefix_list_name_v6` next to IPv4 name.
- Wire the value into `formData` and payload builders.
- Update prefix-list name query tips to show v6 name if present.

**Step 3: Manual verification**

Run: `cd /Users/taoyuan/backend/frontend && npm run dev`
Expected: Form shows IPv6 prefix list name; submit uses it in payload.

**Step 4: Commit**

```bash
git add /Users/taoyuan/backend/frontend/src/components/RoutePublishForm.vue
git commit -m "feat: add ipv6 prefix list name to route publish form"
```

---

### Task 5: Final verification

**Step 1: Run backend tests**

Run: `cd /Users/taoyuan/backend && pytest backend/tests -v`
Expected: PASS

**Step 2: Run frontend build (optional)**

Run: `cd /Users/taoyuan/backend/frontend && npm run build`
Expected: PASS

**Step 3: Commit any remaining changes**

```bash
git add -A
git commit -m "feat: extend route publish with ipv6/acl support"
```

