# Velbus Manager 2.1 Beta — Home Assistant

Current release: 2.1.0-beta.6. Use this App on a test Home Assistant installation, not a production bus.

## First setup

Start the App and choose **Open web interface** or the Manager sidebar item.
The App configuration options are empty; configuration happens in the Manager.

- **Bus connections and modules:** add USB or TCP/IP, test the connection, scan and inspect the modules and channels. Select the intended physical bus explicitly.
- **VLP project:** optionally import a project for that bus. This loads Manager inventory data; it is not a physical programming operation. Review the matching of modules. VLP import/export has beta limitations.
- **Clock and synchronization:** enable automatic sync per bus or explicitly request a one-time sync. Leave automatic synchronization off if another device is already the clock master.
- **Connection security:** set TLS and the gateway key for TCP/IP. Use a trusted test network; this beta is not hardened for untrusted network use.

The USB picker lists serial USB interfaces visible to the App. If it is empty, check that the adapter is attached or passed through to the HAOS VM. Prefer stable device aliases when available. Do not select an unrelated serial device.

## Connect Home Assistant

The Velbus integration must use a Manager-capable velbus-aio version. The Manager registers an internal endpoint through Supervisor discovery, but automatic HA setup requires a matching integration config flow.

For temporary manual testing on Beta 6, the Network configuration can map container port 8098/tcp to host port 4201. Save and restart the App if you explicitly need this test path. The default mapping is disabled. Use a Manager DSN with the correct gateway ID and enter the Manager API token separately (available through the administrator-only Manager security page). Do not use the bus key as the API token.

REST and WebSocket use the same Bearer token. Prefer the internal app hostname and port 8098 once automatic discovery is implemented. Do not expose the HTTP/WS test port on the Internet. Remove the mapping only after confirming the internal integration works.

## Developer documentation

- [Home Assistant API guide](../docs/api/2.1.0-beta.6/README.md)
- [REST endpoint index](../docs/api/2.1.0-beta.6/endpoints.md)
- [OpenAPI](../docs/api/2.1.0-beta.6/openapi.json)
- [Automatic discovery implementation guide](../docs/home-assistant-discovery.md)

Only HA-relevant operations are included. Normal control uses gatewayId and thingId; firmware programming is outside the integration contract.

## Persistence and testing

App data is persisted under /data. Back up the App before an update or reinstall. Preserve the existing bus and entity identities; do not delete the integration to switch its API connection. A clean reinstall can generate a different Manager ID and token.

AMD64/ARM64 release smoke tests passed with synthetic buses. Physical USB, full hardware compatibility, automatic config flow and migration with port 4201 closed are not fully validated. The embedded live Swagger generator has a known error; use the validated static API specification above. Report reproducible problems with release version, relevant module type/build and redacted logs.
