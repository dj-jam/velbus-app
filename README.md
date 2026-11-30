# Developer API documentation

- [Manager 2.1 Beta 6 — API guide](docs/api/2.1.0-beta.6/README.md)
- [Complete REST endpoint index](docs/api/2.1.0-beta.6/endpoints.md)
- [OpenAPI 3.0 specification](docs/api/2.1.0-beta.6/openapi.json)
- [velbus-aio / Home Assistant Supervisor discovery integration guide](docs/home-assistant-discovery.md)

For Home Assistant Apps, Supervisor discovery is the preferred integration path: the internal API on port 8098 uses the installation-specific Bearer token and does not need a published host port. See the integration guide for the work required before disabling a temporary port 4201 mapping.

# Universal Manager configuration (2.1.0-beta.5 and newer)

The app configuration tab is empty. Open the Manager web interface through Home Assistant Ingress. The portable configuration frontend uses the Manager REST and WebSocket API, not Signum-specific Home Assistant WebSocket commands.

- **Bus connections and modules:** add, test, edit, remove USB/TCP connections, start a scan and inspect the module/channel inventory.
- **VLP import:** choose the correct physical bus and upload a VLP file (up to 7 MiB).
- **Clock:** opt in separately for each bus, or explicitly send a one-time synchronization. The system timezone is read only. Automatic synchronization is disabled by default; use only one clock master per bus.
- **Connection security:** configure TCP TLS and the gateway key. No raw gateway port is published.

The Supervisor maps serial devices using `uart: true`, with read-only udev metadata. The Manager only lists USB serial device paths (ttyUSB, ttyACM, or stable serial aliases). A USB interface must actually be attached to the HA host or passed through to its VM. Other device categories and full hardware access remain disabled.

Ingress is restricted to the Supervisor address and mutating UI requests require a dedicated header. The private internal REST/WebSocket API retains bearer authentication. Existing stored connections and IDs are retained when updating; previous app options are no longer used. Review clock synchronization in the new UI after an upgrade.

The earlier app profiles below are historical.

# Simplified headless Manager (2.1.0-beta.4)

Set the connection type to USB or TCP/IP in the Home Assistant app configuration. Select one serial device for USB, or enter the IP address, port, TLS option and optional authentication key for TCP/IP. A blank USB device or TCP address leaves a fresh installation unconfigured. Clock synchronization is opt-in: it sends date, local time and summer/winter time on connection, hourly, and on a UTC-offset change. It uses the container's Home Assistant time zone. Leave this off if another device is already the clock master.

Bus scanning (`Scan` / `Quickscan`), module management and VLP import remain part of the authenticated Manager REST/WebSocket API. VLP upload uses `POST /velbus/api/v2/vlp/upload?gatewayId={gatewayId}`, multipart field `file`. No raw bus server or host port is enabled. The app preserves stored gateways rather than silently deleting them or reassigning their module identities to another endpoint. If changing to a different physical bus, remove the old gateway through the Manager API first, or start with a clean app after a backup. Existing USB installations may need to select their serial device again. The earlier options below apply only to previous versions.

# Velbus APP

**From 2.1.0-beta.3:** this is a headless Manager API service. Configure it under Home Assistant Settings → Apps → Velbus Manager → Configuration; no web UI or sidebar panel is installed. Existing connections are preserved using `existing` (legacy `ui` is also accepted). Choose USB or TCP for a single physical bus. Existing multi-gateway installations must use `existing`; advanced gateway/module management requires the authenticated API. Raw TCP remains disabled by default.

Official-format Home Assistant App repository for **Velbus Manager 2.0 Beta**.

This repository contains the Home Assistant installation manifest, the
runtime packaging recipe and release automation. **The Manager source code is
kept in a separate private repository.** Releases contain only compiled runtime
artifacts. This is experimental software, not suitable for production systems.

## Add to Home Assistant

When a tested beta image has been published publicly, open **Settings → Apps →
Install app → ⋮ → Repositories**, add:

`https://github.com/dj-jam/velbus-app`

Then install **Velbus Manager 2.1 Beta**. For 2.1.0-beta.3 and newer, use the app Configuration tab; older builds have a web UI through Ingress.
The app does not open a host port or provide Home Assistant Core's Velbus
integration automatically. Physical bus access is optional and must be assigned
in the app's Configuration tab.

## Controlled releases

1. Build and validate the Manager runtime in the **private** development tree.
2. Publish the compiled runtime archives as assets of a `vX.Y.Z-beta.N`
   release in this repository (no source files).
3. The `Publish beta image` workflow publishes tagged AMD64 and ARM64 images
   to `ghcr.io/dj-jam/velbus-manager2-ha`, then assembles a multiarch image.
4. After the image is *public* and anonymously pullable, run the
   `Promote tested image to App Store` workflow with the approved version.
   This updates only the app's `config.yaml` and changelog, causing Home
   Assistant to offer an update when its app repository refreshes.

**Never expose a new app version before its image exists and can be pulled
without credentials.** A release does not deploy to any user or change any
running Manager. The current app is headless and saves its configuration under `/data`. Older versions offered an admin-only Ingress UI.

## Testing and limitations

Initial HA OS ingress, persistent storage, serial hardware passthrough, backup,
upgrade and rollback must be verified on an isolated Home Assistant test system.
The Manager API intentionally remains inaccessible to Home Assistant Core from
outside the app container until separate authentication is developed.

## Supervisor discovery (experimental)

App builds with `discovery: [velbus]` register the Manager address and a
persistent, per-installation API token through the Supervisor discovery API.
The network API is **only** available on Docker-internal port 8098 and is
protected with a bearer token, including the WebSocket handshake. Ingress
remains admin-only; port 4201 is never published. Official Home Assistant Core
support for the discovery message must be implemented upstream separately.

## Manager 2.1 candidate

The next experimental update is **2.1.0-beta.1**. The app keeps the existing
slug, discovery identity, API token, admin-only Ingress and data volume.
The candidate uses self-contained Linux AMD64/ARM64 executables and a
compiled Angular UI. The configuration adds UI/USB/TCP selection and
optional TLS-authenticated raw TCP on 27015 (disabled by default).
The separate 2.1 release recipe does not contain any Manager source.
The current catalog version remains unchanged until both platform images
have passed acceptance and the existing promotion gate succeeds.
Physical USB, real Supervisor and full raw-client compatibility remain
experimental; do not use on production systems.
