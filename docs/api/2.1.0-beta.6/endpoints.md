# Home Assistant REST reference — 2.1.0-beta.6

This is the Home Assistant subset of Manager API v2: 20 HTTP operations on 16 paths. The actual runtime is unchanged. For schemas see [OpenAPI](openapi.json); for connection, identity and WebSocket details see [the API guide](README.md).

Base: `/velbus/api/v2`. REST and the WebSocket upgrade require the Manager bearer token. All IDs are opaque and must come from the API.

## Core integration (used by velbus-aio) (5 operations)

| Method | Path (relative to base) | Purpose |
|---|---|---|
| GET | `/gateways` | List available buses |
| GET | `/gateways/{gatewayId}/actors` | Read modules, channels and properties of the selected bus |
| POST | `/things/{thingId}/actions/{actionName}` | Invoke a supported action, including Scan and Quickupdate |
| PUT | `/things/{thingId}/properties/{propertyName}` | Set a writable property |
| GET | `/things/{thingId}/actions` | Read pending and running actions |

## Metadata and status (optional reads) (4 operations)

| Method | Path (relative to base) | Purpose |
|---|---|---|
| GET | `/gateways/{gatewayId}` | Read bus connection status |
| GET | `/things/{thingId}` | Discover the properties, actions and events available on a thing |
| GET | `/things/{thingId}/properties` | Read property values |
| GET | `/things/{thingId}/properties/{propertyName}` | Read one property |

## Manager setup (optional commissioning) (11 operations)

| Method | Path (relative to base) | Purpose |
|---|---|---|
| GET | `/gateways/serial-devices` | List available USB serial interfaces |
| POST | `/gateways/test` | Test a proposed bus connection |
| POST | `/gateways` | Add a bus connection |
| PUT | `/gateways/{gatewayId}` | Edit an existing bus connection |
| POST | `/gateways/{gatewayId}/test` | Test an existing bus connection |
| DELETE | `/gateways/{gatewayId}` | Remove a saved bus and its Manager inventory |
| POST | `/vlp/upload` | Import a VLP into the selected Manager bus |
| GET | `/vlp/download` | Download the last saved VLP (not per bus in this beta) |
| GET | `/manager/clock` | Read clock configuration and status |
| PUT | `/manager/clock/{gatewayId}` | Enable or disable automatic synchronization |
| POST | `/manager/clock/{gatewayId}/sync` | Request one-time synchronization |

## WebSocket

`/velbus/api/v2/ws?gatewayId=<GATEWAY_ID>` — authenticated push updates. See the [WebSocket contract](README.md#websocket).

Full and quick scan, reconnect, name/configuration refresh and device commands share the same thing action endpoint. No separate moduleId firmware-programming API is required for HA. The module id and parentId fields in the inventory are still needed to map devices and channels.
