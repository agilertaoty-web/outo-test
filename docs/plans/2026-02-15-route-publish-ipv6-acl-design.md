# Route Publish IPv6 + ACL Design

**Goal:** Extend the existing route publish scenario to fully support IPv6 prefix lists, ACL generation, IPv6-aware precheck commands, and rollback scripts while keeping the current precheck → generate → postcheck workflow intact.

**Architecture:** Reuse the existing `RoutePublishScenario` model and `route_publish_scenario.j2` template, extend command generation and validation to be IPv6-aware, and expose `prefix_list_name_v6` in the frontend. IPv4 remains unchanged; IPv6 entries are generated as `ip ipv6-prefix` with optional `greater-equal/less-equal` bounds. ACLs are generated and rolled back in the same scenario.

**Tech Stack:** FastAPI, Pydantic, Jinja2, Vue 3, Element Plus.

---

## Scope

- Add `prefix_list_name_v6` input in the route publish form. If empty, fallback to v4 name for IPv6 entries.
- Generate IPv6 prefix list entries (`ip ipv6-prefix`) for IPv6 entries and IPv4 prefix list entries (`ip ip-prefix`) for IPv4 entries.
- Extend precheck command list:
  - IPv4 entries use `display ip routing-table <ip>`
  - IPv6 entries use `display ipv6 routing-table <ip> <mask> lon`
  - Display both `display ip ip-prefix <v4>` and `display ip ipv6-prefix <v6>` as available
- Extend postcheck evaluation to validate IPv6 prefix list application and conflict checks.
- Generate ACL entries and rollback consistently; if rule id missing in rollback, instruct operator to query `display acl <id>`.
- Keep index allocation rule: step size 10.

## Data Flow

1. User inputs basic info, IPv4 prefix list name, IPv6 prefix list name (optional), prefix entries (IPv4/IPv6).
2. Precheck commands are generated with IPv6-aware routing table checks.
3. User provides evidence text and/or config log; engine infers prefix list states and checks conflicts.
4. Generate config and rollback scripts from template based on module toggles and entries.
5. Postcheck validates BGP visibility and prefix list presence (IPv4/IPv6).

## Validation & Error Handling

- If neither evidence text nor config log is provided, precheck/postcheck are blocked.
- If IPv6 entries exist and both `prefix_list_name_v6` and `prefix_list_name` are empty, precheck and generation fail with a clear message.
- Missing ACL `rule_id` in rollback yields a guidance comment instead of an invalid command.

## Tests

- Unit tests in backend for:
  - IPv6 prefix list generation in template output
  - IPv6 precheck commands
  - IPv6 prefix conflict and applied checks
  - Mixed IPv4/IPv6 entries
  - ACL generation and rollback behavior

