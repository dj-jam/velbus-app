# Simplified headless Manager (2.1.0-beta.4)

Set the connection type to USB or TCP/IP in the Home Assistant app configuration. Select one serial device for USB, or enter the IP address, port, TLS option and optional authentication key for TCP/IP. A blank USB device or TCP address leaves a fresh installation unconfigured. Clock synchronization is opt-in: it sends date, local time and summer/winter time on connection, hourly, and on a UTC-offset change. It uses the container's Home Assistant time zone. Leave this off if another device is already the clock master.

Bus scanning (`Scan` / `Quickscan`), module management and VLP import remain part of the authenticated Manager REST/WebSocket API. VLP upload uses `POST /velbus/api/v2/vlp/upload?gatewayId={gatewayId}`, multipart field `file`. No raw bus server or host port is enabled. The app preserves stored gateways rather than silently deleting them or reassigning their module identities to another endpoint. If changing to a different physical bus, remove the old gateway through the Manager API first, or start with a clean app after a backup. Existing USB installations may need to select their serial device again. The earlier options below apply only to previous versions.

# Headless Manager (2.1.0-beta.3 and newer)

Configure the Manager through the Home Assistant app Configuration tab.
- `existing`: keep the saved gateway configuration and IDs; `ui` is a legacy alias.
- `usb`: select the permitted USB serial device; `tcp`: set the gateway IP, port, TLS and authentication key.
- Explicit transport replacement is required for a different endpoint and is only safe on the same physical bus.
- Single-gateway options do not replace multi-gateway installations; use existing mode for these. Scans, VLP imports and advanced configuration are API operations.
- The web interface and Ingress are not included. Supervisor discovery advertises the private bearer-authenticated API on 8098. Raw TCP on 27015 is optional, authenticated and disabled by default.

Previous experimental versions included a web interface; the earlier documentation below applies to those versions.

# Velbus Manager 2.0 Beta

## Getting started

Use **Settings → Apps → Velbus Manager 2.0 Beta → Start → Open web interface**.
Use **Busverbindingen** to configure TCP/IP, a local Signum, simulator, or USB.

## USB

In the App's **Configuration** tab, choose the required serial devices under
`serial_devices`. The Supervisor passes only those devices to the app. Restart
the app after selecting a new adapter, then choose the adapter in the Manager.
Use stable `/dev/serial/by-id/...` entries when available.

## Network and security

The container entrypoint runs a narrowly scoped root bootstrap to make the
Supervisor-owned `/data/velbus` directory writable. It then re-executes the
whole start script as the unprivileged `app` user, including its process health
checks, Manager service and nginx. Updates retain existing `/data`.

The Manager backend listens on `127.0.0.1:4201` only. An nginx proxy on port
8099 accepts Supervisor Ingress requests only and does not publish a host port.
Home Assistant handles user login; this panel is available only to HA admins.
The internal Manager authentication is disabled **only** behind this strictly
private loopback listener. Do not expose the container port or use this build
outside Home Assistant Supervisor Ingress.

The Home Assistant Velbus integration (`velbus-aio`) is a separate component.
This beta does not make `manager://` available directly to Home Assistant Core.

## Data and updates

Settings are saved under `/data`. Back up the app before updating; cold backup
and restore, Ingress/API/WebSocket access and physical serial devices require
acceptance tests on your test Home Assistant OS instance.

## Scope

Only compiled runtime files are included in the public image. The source code
for Velbus Manager remains private. This is a beta, not production software.

### Ingress routing and persisted keys

The Ingress entry is relative (`velbus-ui/index.html`), preventing duplicated
slashes in the Home Assistant proxy path. Frontend assets, API and WebSocket
requests stay inside the authenticated Ingress URL prefix. ASP.NET data
protection keys are stored under `/data/.aspnet/DataProtection-Keys`, owned by
the app user and not discarded during image updates. The files are not
encrypted separately at rest; Supervisor's app data permissions and backup
policy remain security boundaries.

### Supervisor discovery and Home Assistant Core API (beta)

The app announces `velbus` through Supervisor discovery after its separately
authenticated internal Manager REST/WebSocket proxy passes readiness tests.
This uses the container hostname on internal port **8098**, never an exposed
Home Assistant host port. The Manager itself remains on **127.0.0.1:4201**;
Ingress stays on **8099**. The proxy only allows `/velbus/api/v2/` with the
private, per-installation `Authorization: Bearer` token. The token and stable
Manager ID live under `/data`, and registration is removed on clean stop or
replaced after restart. No `hassio_api`/`homeassistant_api` permission is needed.

Discovery alone does **not** install support for `manager://` into Home
Assistant Core. The Home Assistant Velbus integration must implement
`async_step_hassio`, process the Manager bearer token and keep the Supervisor
discovery UUID separate from the Manager UUID. Home Assistant 2026.11.2 does not
include this yet. Users must confirm the discovered integration in HA; the app
does not create an integration automatically.

The internal API uses HTTP and a bearer token over the private Docker network,
not TLS. It is suitable for an isolated test Supervisor, not external access.
LAN mDNS advertising for standalone Managers is separate work in the private
Manager repository; the HA App does not advertise itself over mDNS.
