# Velbus Manager App — API v2 (2.1.0-beta.6)

This is the developer contract for the compiled Home Assistant App release
[2.1.0-beta.6](https://github.com/dj-jam/velbus-app/releases/tag/v2.1.0-beta.6).
The runtime is Manager 2.1; the HTTP API version is v2. These are separate version numbers.

## Reference files

- [OpenAPI 3.0 JSON](openapi.json): 177 REST paths, 193 operations, request/response schemas and Bearer authentication. Import locally into an OpenAPI-compatible viewer or client generator.
- [Complete REST endpoint index](endpoints.md): all routes classified by their intended use.
- [Home Assistant / velbus-aio discovery and migration](../../home-assistant-discovery.md): how to connect to the app without a host port.
- The WebSocket feed and typical integration flows are documented below.

**Beta scope:** this is a route and schema inventory, not a hardware support matrix. Firmware-specific operations must be checked against the exact module type and firmware build. Preview endpoints do not imply physical writes. Diagnostic, simulator and hardware-test routes remain development surfaces, even when present in the compiled binary. Do not enable test flags or call development-only routes from a production integration. The app does not ship a simulator UI, a raw Velbus TCP server or a direct public backend.

## Transport and authentication

| Interface | Address | Access |
|---|---|---|
| REST | `http://<app-hostname>:8098/velbus/api/v2` | `Authorization: Bearer <manager-api-token>` |
| WebSocket | `ws://<app-hostname>:8098/velbus/api/v2/ws` | Same Authorization header on the HTTP upgrade |
| Configuration UI | Home Assistant administrator-only Ingress | Home Assistant session; not the public API |
| Temporary host port | Optional mapping of container 8098 to host 4201 | Same Bearer token; disabled by default |

Use the host and port received through trusted Supervisor discovery. Do not hardcode a container IP. The API token is an opaque installation-specific secret, not a Velbus gateway authentication key or a Home Assistant access token. The app currently uses HTTP/WS on its private network. Do not publish this port on the Internet or send its token over an untrusted network. External deployments require their own authenticated, appropriately encrypted transport.

The backend's loopback listener on 4201 is not an integration endpoint. The app proxy accepts only the `/velbus/api/v2/` API prefix. Legacy `/api/v2/` aliases, Signum OS endpoints and live Swagger UI are not exposed through port 8098. Missing or invalid tokens return HTTP 401; authenticated WebSocket upgrades return 101 on success.

## REST integration workflow

All paths below are relative to the versioned API base. Identifiers are opaque strings returned by the API, not hexadecimal bus addresses. URL-encode each path segment. Read first; never guess IDs or action names. The examples use fictional names.

1. `GET /gateways` — list configured buses, including id, name, connectionType, address/port or serialDevice, hasSSL, hasAuthenticationKey and state. An empty array means the app is reachable but no bus is configured.
2. Select the intended gateway explicitly. `GET /gateways/{gatewayId}` reads its status.
3. `GET /gateways/{gatewayId}/actors?includeProperties=true` — retrieve the gateway's modules, channel inventory and available live property values. Use `GET /actors` or `GET /actors/{actorId}` when an installation-wide or specific actor view is required. Keep every actor scoped to its gateway. Names and values may be absent until configuration has been read.
4. `GET /things/{thingId}` — discover property, action and event metadata for that thing. Action availability depends on the actual module/channel and firmware. A legacy response can contain JSON encoded as a string; normalize it before consuming metadata.
5. Connect the authenticated WebSocket and reconcile a fresh snapshot after connecting or reconnecting.

An illustrative module and its child channel:

```json
{
  "id": "MODULE_ID",
  "type": "velbusmodule",
  "mainAddress": 4,
  "name": "Example module",
  "moduleType": "VMB4RYLD_20",
  "serialNumber": "EXAMPLE_SERIAL",
  "buildNumber": "EXAMPLE_BUILD",
  "parentId": "GATEWAY_ID",
  "channels": [
    {
      "id": "CHANNEL_ID",
      "channelId": 1,
      "name": "Example channel",
      "parentId": "MODULE_ID",
      "isVirtual": false,
      "isVisible": true
    }
  ]
}
```

This is a deliberately partial example, not a complete response or an assertion about an installed model. The actual field types and enum values are in OpenAPI. Preserve entity registry identities across endpoint changes and names; do not use names as keys. Do not assume a Manager-generated actor ID survives removing and recreating an installation. For migration from existing raw-bus integrations, maintain their established device/channel/entity identities and explicitly reconcile the physical bus and module identities.

### Bus connections, scan, and configuration refresh

| Method | Path | Purpose |
|---|---|---|
| GET | /gateways/serial-devices | USB serial paths visible and allowed in the app |
| POST | /gateways/test | Test a candidate connection |
| POST | /gateways | Add a bus |
| PUT | /gateways/{gatewayId} | Update existing bus |
| POST | /gateways/{gatewayId}/test | Test settings for an existing bus |
| DELETE | /gateways/{gatewayId} | Remove the saved bus/inventory; destructive |
| POST | /things/{gatewayId}/actions/Scan | Full bus scan |
| POST | /things/{gatewayId}/actions/Quickscan | Quick discovery |
| POST | /things/{gatewayId}/actions/Quickupdate | Refresh using Manager's combined update workflow |
| POST | /things/{moduleId}/actions/ReadMemoryMap | Read module configuration when advertised |
| GET | /things/{thingId}/actions | Current pending/running actions |

USB example request to POST /gateways:

```json
{"name":"Example USB bus","connectionType":"usb","serialDevice":"/dev/ttyACM0"}
```

Select the serial path returned by the API. A USB interface must be attached to or passed through to the HA host. TCP example:

```json
{"name":"Example TCP bus","connectionType":"tcp","address":"192.0.2.10","port":27015,"hasSSL":true,"authenticationKey":"<GATEWAY_KEY_IF_REQUIRED>"}
```

An actual gateway key requires TLS in the app. Do not confuse that upstream key with API Bearer authentication. Omit an unchanged key where supported, rather than overwriting it with a masked value. The Manager prevents duplicate connections and protects existing inventories from being silently reassigned to a different physical bus.

To scan, POST /things/{gatewayId}/actions/Scan with:

```json
{"Scan":{"input":{}}}
```

Use the action advertised on the particular actor. A scan, memory read or VLP import is asynchronous. HTTP 201 is **acceptance**, not proof of completion. Subscribe before issuing commands. Track the returned action href and WebSocket actionStatus; poll the in-flight queue and refresh inventory after completion. An empty queue alone is not a success indication (there can be a scheduling gap or a failed operation). Keep timeouts and show failures. Do not automatically retry potentially non-idempotent physical commands.

### VLP project

- `POST /vlp/upload?gatewayId=<GATEWAY_ID>`: multipart/form-data with the field `file` containing a .vlp document. Use a project for that physical bus. The app UI limits uploads to 7 MiB; the proxy request-body limit is 8 MiB including multipart overhead.
- HTTP 201 means accepted. The Manager parses the project and schedules RestoreInstallation to restore inventory and memory-map data into its own model. It does **not** mean all hardware has been programmed. Track completion and re-read the actors.
- `GET /vlp/download` returns the latest saved VLP as XML/file content; do not assume that export is a fresh physical bus read or is scoped to a requested gateway in this beta. An optional filename is supported.
- For Manager-backed HA, prefer Manager's inventory as the source of truth. The existing optional HA-side VLP reader for raw-bus use is a separate workflow.

Illustrative upload (the caller supplies its token locally; never commit it):

```sh
curl -X POST "$MANAGER_API/vlp/upload?gatewayId=$GATEWAY_ID" \
  -H "Authorization: Bearer $MANAGER_TOKEN" \
  -F "file=@installation.vlp"
```

### Properties and actions

- GET /things/{thingId}/properties: current values.
- GET /things/{thingId}/properties/{propertyName}: one property.
- PUT /things/{thingId}/properties or /properties/{propertyName}: use only writable properties from the thing metadata; send a dictionary of names to values.
- POST /things/{thingId}/actions/{actionName}: send exactly one named action with its input object. The path action name must match the request key.
- POST /things/{thingId}/actions: action dictionary; the Manager validates all entries before scheduling.
- GET /things/{thingId}/events: event history/metadata exposed by the controller; not a replay guarantee for WebSocket.

Illustrative action, only if advertised on the target channel:

```json
{"SwitchRelayOn":{"input":{}}}
```

Read metadata for the exact permitted action names and inputs; this example is not a universal lighting, dimming, blind or thermostat command. HTTP success does not replace checking the actual resulting state.

### Clock and advanced configuration

| Method | Path | Purpose |
|---|---|---|
| GET | /manager/clock | System timezone, local time, per-bus sync status |
| PUT | /manager/clock/{gatewayId} | Set automatic sync with `{"enabled":true}` or false |
| POST | /manager/clock/{gatewayId}/sync | Explicit one-time synchronization |
| GET | /module-profiles | Firmware profile inventory |
| GET | /module-profiles/{model}/{firmwareBuild}/manager21 | Firmware-specific operation catalogue |
| GET | /modules/{moduleId}/manager21/profile | Profile for detected module |
| GET | /modules/{moduleId}/manager21/operations/{operationId} | Operation metadata/read as implemented |
| POST | /modules/{moduleId}/manager21/operations/{operationId}/preview | Firmware-specific preview; not a write guarantee |

Per-bus automatic clock synchronization is opt-in. The Manager uses its local system timezone and sends date, local time and summer/winter status on connection and hourly, and on UTC-offset changes. Use only one clock master. The clock service reports the last sent frames; it is not proof every module applied them. The generic bus actions, basic/alarms/calendar/program/sensor configuration and exact-firmware endpoints are described in [the complete route index](endpoints.md). Do not use raw-memory, simulator, test-session or hardware-test endpoints to circumvent unsupported operations.

## WebSocket contract

Connect to `/velbus/api/v2/ws?gatewayId=<GATEWAY_ID>` with the same Bearer header. Omitting gatewayId subscribes to all gateway events; a pinned gateway filter avoids cross-bus events. This is a push feed, not Home Assistant's WebSocket API. Use REST for commands.

The v2 message envelope is:

```json
{
  "messageType": "propertyStatus",
  "thingId": "CHANNEL_ID",
  "gatewayId": "GATEWAY_ID",
  "data": {"exampleProperty": true},
  "isRemoved": false
}
```

| messageType | data | Client handling |
|---|---|---|
| gatewayStatus | Gateway object | Connection status/add/remove |
| actorStatus | Module or channel object | Reconcile inventory, names and visibility |
| propertyStatus | Dictionary of changed property values | Update only the affected thing |
| actionStatus | Action update with href, status, input when available | Match the command, track completion/failure |
| event | Event-specific data | Handle known event types; ignore unknown fields |

The legacy heartbeat envelope has `topic: "heartbeat"`; it is not a physical-bus availability guarantee. Some legacy messages may lack thingId or gatewayId. Do not apply a message to another bus merely because its address matches. Ignore unknown message types, reconnect with bounded exponential backoff and retrieve a fresh REST snapshot on reconnect. Keep WebSocket connection state separate from actual gateway/bus availability.

## Errors and compatibility

| HTTP status | Meaning / handling |
|---|---|
| 200 | Read/update accepted; consult body |
| 201 | Created/queued; await actual operation completion |
| 204 | No response body |
| 400 | Invalid input, endpoint or unsupported request shape |
| 401 | Missing/incorrect API token; reauthenticate |
| 403 | Access denied, including gated routes/Ingress restrictions |
| 404 | Unknown route or identifier |
| 409 | Conflict, locked/unsupported operation or unavailable state; inspect error |
| 422 | Validation/firmware-specific rejection where applicable |
| 502 / 503 | Gateway or service unavailable; distinguish from authentication |
| 500 | Server or generator error; report redacted diagnostic details |

Response formats vary across legacy and newer controllers; handle empty bodies, JSON objects, lists, and legacy JSON-encoded strings appropriately. Error bodies may contain code/message or ProblemDetails; do not expose secrets in exceptions. Exact property/action schemas are dynamic and must be obtained from the relevant thing/profile.

## Provenance and known limits

The release archives and compiled backend checksums were verified. The published v2 API specification is a static export from the release's source in a separate documentation-only build, not a dump of a live customer's bus. The original beta.6 binary's embedded Swagger v1/v2 generator returned HTTP 500 in an empty installation. The export fixed only documentation generation (unique schema names; redundant IFormFile annotation in the legacy upload controller). No deployed binary or endpoint implementation was changed. The export excludes legacy unproxied routes and corrects the app proxy's authentication scheme and the VLP upload status. Some original controllers omit detailed response annotations, so those schemas are not fabricated; this guide explains the observed contract and dynamic metadata.

[Beta 6 release CI](https://github.com/dj-jam/velbus-app/actions/runs/46508601633) passed native AMD64 and ARM64 tests for startup, authenticated REST/WebSocket, synthetic TCP connection and scanning, VLP upload/download, clock broadcasts and persistence. Those tests are not exhaustive validation of every listed endpoint or physical hardware function.
