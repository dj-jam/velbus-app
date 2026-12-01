# Velbus Manager 2.1 — Home Assistant App

Velbus Manager is middleware between a Velbus installation and Home Assistant.
This repository provides the Home Assistant App, compiled AMD64/ARM64 runtime releases and integration documentation. Manager source code remains private. The current release is [2.1.0-beta.6](https://github.com/dj-jam/velbus-app/releases/tag/v2.1.0-beta.6). Experimental: use an isolated test installation, not production.

## Install

1. Open Home Assistant Settings → Apps → Install app → Repositories.
2. Add `https://github.com/dj-jam/velbus-app`.
3. Install and start **Velbus Manager 2.1 Beta**.
4. Open the Manager using its administrator-only Ingress web interface.
5. Add a USB or TCP/IP bus, test it and scan the bus.

The App configuration options are empty. Bus setup, VLP import, clock and connection security are managed in the Manager interface. USB must be attached to the HA host or passed through to the HAOS virtual machine. If another device synchronizes the clock, leave automatic synchronization disabled.

The Home Assistant Velbus integration is a separate component and must support the Manager backend.

## Home Assistant integration documentation

- [API developer guide](docs/api/2.1.0-beta.6/README.md) — identity, inventory, commands, live updates and optional setup.
- [Home Assistant REST reference](docs/api/2.1.0-beta.6/endpoints.md) — 20 HTTP operations, grouped into core client operations, metadata and commissioning.
- [OpenAPI specification](docs/api/2.1.0-beta.6/openapi.json) — schemas for the same HA subset.
- [velbus-aio / Supervisor discovery implementation](docs/home-assistant-discovery.md) — required changes for automatic discovery, authentication, gateway selection, reconnect and safe migration away from host port 4201.

Supervisor discovery is the preferred integration path. Manager announces the app hostname, API version, port 8098, Manager ID and installation-specific token. The HA integration's automatic config flow still requires implementation. The Manager-capable test client already supports manual DSN and token authentication. The temporary host-port mapping is off by default; remove it only once the internal HA connection is verified.

## Test and update

Use [the App guide](velbus_manager_2_beta/DOCS.md) for setup, manual integration testing and known limitations. Create a Home Assistant App backup before updating or replacing the installation. Normal updates retain the app data; uninstall/reinstall can reset its identity, token and inventory.

The release workflow verifies both platform images before updating the catalog. See [the releases](https://github.com/dj-jam/velbus-app/releases) and [changelog](velbus_manager_2_beta/CHANGELOG.md). Historical versions are not instructions for the current App.
