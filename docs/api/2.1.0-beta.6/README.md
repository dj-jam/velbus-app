# Velbus Manager — Home Assistant API v2

Target: [Manager App 2.1.0-beta.6](https://github.com/dj-jam/velbus-app/releases/tag/v2.1.0-beta.6).
This guide is for Home Assistant and velbus-aio, not a replacement for VelbusLink.
The HTTP API version is v2; the Manager release version is 2.1.0-beta.6.

- [REST endpoint index](endpoints.md): 5 operations used by the inspected Manager-capable velbus-aio test client, 4 optional read operations and 11 optional Manager setup operations.
- [OpenAPI 3.0 specification](openapi.json): the same 20 REST operations and their schemas.
- [Automatic discovery implementation](../../home-assistant-discovery.md): Supervisor DNS, credentials, config flow and migration away from host port 4201.

Firmware programming, low-level module configuration, raw memory access, simulator and diagnostic APIs are deliberately outside this integration contract. They have not been removed from the runtime by this documentation change.

## Connection and authentication

| Interface | Address |
|---|---|
| REST base | `http://<app-hostname>:8098/velbus/api/v2` |
| WebSocket | `ws://<app-hostname>:8098/velbus/api/v2/ws?gatewayId=<GATEWAY_ID>` |
| velbus-aio DSN | `manager://<app-hostname>:8098/<GATEWAY_ID>` |

Use the host and port received through trusted Supervisor discovery. Both REST and the WebSocket upgrade require the Manager API token as an Authorization header with the Bearer scheme. Pass the token separately from the DSN. It is not the physical Velbus gateway key or a Home Assistant access token.

The Manager's own backend listens on container loopback port 4201. The authenticated API proxy uses internal port 8098. A temporary mapping of 8098 to host port 4201 is available in Beta 6, but is off by default. Keep it closed once the integration uses Supervisor DNS. HTTP/WS is intended for controlled local testing, not untrusted networks or Internet exposure. The configuration UI remains administrator-only through Ingress.

## Identifiers and device mapping

| Identifier | Meaning |
|---|---|
| manager_id | Persistent Manager installation identity delivered through Supervisor discovery |
| gatewayId | The id of a configured physical bus, returned by GET /gateways |
| thingId | The opaque id of a gateway, module or channel on which an action or property operates |
| id / parentId | Inventory identity and parent relationship; a channel's parentId identifies its module |
| channelId | Numeric channel number within a physical module, not a thingId |
| mainAddress, moduleType, serialNumber, buildNumber | Physical module identity and capabilities; useful for mapping and migration |

No separate moduleId parameter is required for normal HA operations. A module's inventory id is still its thingId when performing module-level actions, and it associates the channels with the correct device. The channel id is the thingId for channel-level control. Do not construct thing IDs from a bus address, channel number or name. Do not change existing Home Assistant entity unique IDs to random Manager actor IDs. Preserve the existing device/entity mapping and verify physical identity if migrating an installation.

Illustrative inventory fragment (not a complete response):

```json
[
  {
    "id": "MODULE_ID",
    "type": "velbusmodule",
    "mainAddress": 4,
    "name": "Example module",
    "moduleType": "VMB4RYLD_20",
    "serialNumber": "EXAMPLE_SERIAL",
    "buildNumber": "EXAMPLE_BUILD",
    "parentId": "GATEWAY_ID",
    "addresses": [4],
    "channels": [
      {
        "id": "CHANNEL_ID",
        "channelId": 1,
        "channelType": "Relay",
        "name": "Example channel",
        "parentId": "MODULE_ID",
        "isVirtual": false,
        "isVisible": true
      }
    ]
  }
]
```

Actual enum values and data types are in [OpenAPI](openapi.json). Names can be empty, and capabilities depend on the exact module and firmware.

## Core integration

All paths below are relative to the REST base.

| Method | Path | Purpose |
|---|---|---|
| GET | /gateways | Select the correct configured bus |
| GET | /gateways/{gatewayId}/actors?includeProperties=true | Discover modules, channels, names and available property values |
| POST | /things/{thingId}/actions/{actionName} | Execute a supported action |
| PUT | /things/{thingId}/properties/{propertyName} | Set a writable property |
| GET | /things/{thingId}/actions | Read pending/running actions |

These five operations are used by the inspected Manager-capable test library. The same action endpoint is used for gateway and device operations: no separate module configuration API is needed.

1. Authenticate and list gateways. An empty list means the Manager is reachable but no bus has been configured.
2. Select and pin the gateway ID. Do not silently fall back to another bus.
3. Establish the authenticated WebSocket, retrieve the inventory snapshot and map devices/channels.
4. Use action and property metadata, or the library's verified mappings, to determine the supported commands and values.
5. Apply incoming WebSocket updates and reconcile a fresh snapshot after reconnect.

Optional metadata and status reads:

- `GET /gateways/{gatewayId}`: bus connection state.
- `GET /things/{thingId}`: supported properties, actions and events of that thing.
- `GET /things/{thingId}/properties` and `GET /things/{thingId}/properties/{propertyName}`: read current values.

The metadata endpoint may return a JSON-encoded string from the legacy serializer; decode it before using the metadata. Exact action names and inputs are determined by the actor's capabilities, not guessed from its name.

Example action request, only on a channel advertising this action:

```http
POST /things/CHANNEL_ID/actions/SwitchRelayOn
Content-Type: application/json

{"SwitchRelayOn":{"input":{}}}
```

For a writable property, PUT a dictionary containing the property name and the value accepted by its metadata. The action key must match the name in the path. Relays, dimmers, blinds, pushbutton events and thermostats use the same API model; their actual action/property names and types differ. See the relevant metadata.

## Scan and refresh

A gateway itself is a thing. Use its gatewayId as the thingId for supported gateway actions:

| Action | Use |
|---|---|
| Connect | Connect the configured bus when required |
| Scan | Full bus scan |
| Quickscan | Quick discovery |
| Quickupdate | Existing Manager refresh workflow used by velbus-aio |

Example:

```http
POST /things/GATEWAY_ID/actions/Scan
Content-Type: application/json

{"Scan":{"input":{}}}
```

These actions are asynchronous. Subscribe before issuing a command; HTTP 201 is acceptance, not completion. Track the returned href in actionStatus messages, consult the running action list and refresh the actor inventory after completion. An empty queue alone is not proof of success. Avoid overlapping scans, and do not silently repeat physical commands after a timeout.

## WebSocket

Use the same Bearer header on the WebSocket handshake. Pin the gateway using the gatewayId query parameter. Commands remain REST requests; WebSocket provides live updates.

```json
{
  "messageType": "propertyStatus",
  "thingId": "CHANNEL_ID",
  "gatewayId": "GATEWAY_ID",
  "data": {"exampleProperty": true},
  "isRemoved": false
}
```

| Message | Meaning |
|---|---|
| gatewayStatus | Gateway connection/add/remove status |
| actorStatus | Module/channel inventory, name and visibility changes |
| propertyStatus | Changed property values for a thing |
| actionStatus | Command progress and result, matched by href |
| event | Event-specific data, where supported |

Handle known event types and ignore unknown fields. The legacy heartbeat message uses topic heartbeat; it proves neither bus availability nor command success. Some messages may lack a thingId or gatewayId. Do not apply unscoped messages to another bus. Reconnect with bounded backoff, verify the pinned gateway and obtain a fresh snapshot. Handle actor removals and changed names without replacing the existing HA entity identity.

## Optional Manager setup

The Manager UI normally handles installation management. These routes are useful if HA later offers equivalent commissioning controls. They are not required for normal entity updates and control.

### USB / TCP

Use the gateway setup routes in the [endpoint index](endpoints.md).
An actual USB serial interface must be available to the HA host or passed through to its VM. GET /gateways/serial-devices lists eligible device paths.

Example requests for POST /gateways or /gateways/test:

```json
{"name":"Example USB bus","connectionType":"usb","serialDevice":"/dev/ttyACM0","hasSSL":false}
```

```json
{"name":"Example TCP bus","connectionType":"tcp","address":"192.0.2.10","port":27015,"hasSSL":true}
```

The optional authenticationKey is the physical gateway key, not the Manager API token. The app requires TLS when supplying a gateway key. Use a trusted test network: upstream TLS peer-identity verification is not yet a production-grade trust mechanism in this beta. A successful transport test alone does not establish that every physical module can be read. Use explicit confirmation for deletion, which removes the saved Manager inventory.

### VLP

POST /vlp/upload?gatewayId=<GATEWAY_ID>, with multipart field file containing the .vlp document. The Manager UI limits files to 7 MiB; the proxy limit including multipart overhead is 8 MiB. HTTP 201 means that the import has been accepted. It restores the Manager's inventory/memory-map model; it does not mean the physical installation has been programmed. Verify the matched modules and resulting inventory on an isolated test bus. The latest beta has known VLP matching limitations; do not rely on import for a customer installation before validation.

GET /vlp/download returns the last saved VLP file across the Manager, not a fresh bus read and not a per-gateway export in this release. For normal Manager-backed HA integration, read the Manager inventory instead of requiring a second VLP upload in HA.

### Clock

| Method | Path |
|---|---|
| GET | /manager/clock |
| PUT | /manager/clock/{gatewayId} |
| POST | /manager/clock/{gatewayId}/sync |

Automatic clock synchronization is a per-bus opt-in setting. PUT sends `{"enabled":true}` or false. The Manager uses its system timezone and sends date, local time and summer/winter status at connection, hourly and on UTC-offset changes. Use only one clock master per physical bus. Manual sync is an explicit operation. A sent-clock status is not proof that all physical modules applied the clock.

## Errors, validation and compatibility

Handle HTTP 401 as authentication failure and request reauthentication; handle DNS, timeout and service unavailability as transient failures. HTTP 400 indicates invalid input, 404 an unavailable identifier/route, and 409 a conflict or unavailable state. HTTP 201 means accepted. Do not treat 200/201 as proof of physical execution. Do not log secrets or include them in diagnostics.

The OpenAPI file is a versioned subset of the static API export made from the released source. The original runtime's live Swagger generator fails with HTTP 500 in this beta. The static export was generated with documentation-only corrections; no deployed binary has changed. Its request/response definitions are not an exhaustive hardware support matrix. Firmware-dependent actions must be validated against actual actor metadata and physical tests.

[Beta 6 release CI](https://github.com/dj-jam/velbus-app/actions/runs/46508601633) passed native AMD64 and ARM64 tests, including startup, authenticated REST/WebSocket, synthetic scan, VLP and clock tests. Physical USB, comprehensive hardware behavior, automatic Supervisor config flow and migration without host port 4201 still require acceptance testing.
