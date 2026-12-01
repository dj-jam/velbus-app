# velbus-aio + Home Assistant: automatic Manager discovery

**Target:** the Velbus Manager Home Assistant App 2.1.0-beta.6 with API v2. The integration must work with host port 4201 disabled, while preserving compatibility with the existing raw USB/TCP/TLS and standalone Manager connections. This is an implementation proposal for the library and HA integration, not a claim that the upstream integration already ships discovery support.

See [API reference](api/2.1.0-beta.6/README.md) and [OpenAPI](api/2.1.0-beta.6/openapi.json).

## 1. Use Supervisor discovery first (no mDNS required on HAOS)

The App already registers the service `velbus` after startup and successful authenticated API readiness. Its manifest contains:

```yaml
discovery:
  - velbus
ports:
  8098/tcp: null
```

The Supervisor discovery message has the following shape (fictional hostname and UUID, token placeholder):

```json
{
  "service": "velbus",
  "config": {
    "host": "example-velbus-manager",
    "port": 8098,
    "manager_id": "00000000-0000-4000-8000-000000000001",
    "api_version": "v2",
    "access_token": "<INSTALLATION_SPECIFIC_API_TOKEN>"
  }
}
```

The real host is the app container hostname, resolved through Supervisor DNS. Manager ID and API token are persisted in the app data directory and retained across ordinary restarts/upgrades; a clean uninstall/reinstall creates a new identity/token. The discovery message UUID belongs to a registration and may change; it is not the Manager ID. The app unregisters its discovery message on a normal stop and registers again on startup. It does not publish the token through mDNS, DNS records, URLs, logs or the public package.

Supervisor discovery is a trusted service notification, not multicast DNS. It delivers the config to HA Core through the domain's `hassio` config-flow step. No public host port, mDNS broadcast or extra Supervisor polling from velbus-aio is necessary.

Official HA references:
- [App service discovery](https://contributors.home-assistant.io/apps/guides/services-discovery/)
- [Integration discovery and config flow](https://contributors.home-assistant.io/core/integrations/discovery/)
- [Config-flow API](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/)

## 2. velbus-aio responsibilities

The current Manager-capable test library uses five REST operations: list gateways, retrieve gateway actors (including properties), invoke a thing action, set a thing property and read running actions. It uses the authenticated WebSocket for state updates. See the [Home Assistant endpoint index](api/2.1.0-beta.6/endpoints.md). No separate moduleId firmware API is required. Keep module inventory ids and parentId relationships for device grouping; use the actor id as thingId for actions and properties. The optional setup routes are for commissioning, not required for runtime entity control.


The Manager-capable test library inspected for this release already has a Manager DSN, gateway selection and an `access_token` argument. Retain these features in the upstream version. If the branch being integrated does not contain them yet, port them before enabling HA discovery.

The following is the library interface to support:

```python
from velbusaio.controller import Velbus

# host, port, gateway_id and access_token come from trusted validated data.
controller = Velbus(
    dsn=f"manager://{host}:{port}/{gateway_id}",
    access_token=access_token,
)
```

The existing DSN parser supports a single optional gateway ID path segment. In the automatic flow, always specify it; an unscoped legacy DSN may select a local/first gateway. Do not let a connection silently move to another bus after a change. Do not include tokens in the DSN, username/password URL syntax or query string.

Required changes/checks in library:

| File / area | Contract |
|---|---|
| controller.py | Preserve `manager://host:port[/gatewayId]`, DNS hostnames and IPv6 bracket handling. Pass the separate optional access_token to ManagerBackend. Keep existing raw transports unchanged. |
| bus/manager/backend.py | Pin the selected gateway. Verify its ID on initial connect and reconnect; do not fall back to another gateway. Obtain modules/channels and live properties from Manager API. Distinguish reachable Manager from connected physical bus. |
| bus/manager/client.py | Add Bearer header to every REST request and every WebSocket upgrade/reconnect; this is already implemented in the inspected Manager-capable library. Never disable verification for a future TLS transport. |
| Error handling | Treat HTTP 401 on REST and WebSocket as authentication failure and notify the integration/reauth flow. Do not loop indefinitely on a permanently rejected token. Treat DNS/timeout/service failures as transient. |
| Lifecycle | Refresh actor/property snapshot on reconnect; filter gatewayId/thingId; handle removal and name updates; close client sessions on stop/unload. |
| Identity | Keep the established device/channel/entity identity rules. New Manager-backed entries can use stable Manager ID + gateway ID for integration connection identity. Do not replace existing entity unique IDs with random Manager thing IDs. |

REST uses `http://host:8098/velbus/api/v2` and WebSocket uses `ws://host:8098/velbus/api/v2/ws?gatewayId=...`. For both use `Authorization: Bearer <access_token>`. The token is not the Velbus TCP authentication key. Do not send it to the upstream physical gateway.

Use the existing Manager actions and property metadata. Manager-backed bus refresh should use the existing Quickupdate/scan workflow as appropriate, track asynchronous completion, and then refresh the gateway's actors. A discovery probe should not start a scan or invoke Connect/actuator commands; validate with GET /gateways first. Manager availability can be checked even when the bus list is empty.

## 3. Home Assistant integration changes

The HA integration must implement the config flow. Discovery routing belongs to Home Assistant, not to the underlying Python library. The Manager-capable test integration already has manual Manager connection and a separate manager_token config-entry field; the missing handler is `async_step_hassio`.

Update the HA integration's requirement to a released velbus-aio version containing the Manager backend. Do not publish a local wheel path or a private development checkout in manifest.json. The app's `discovery: [velbus]` targets the integration domain `velbus`. Supervisor discovery does not require adding a fictional mDNS service or a `hassio` matcher in the integration manifest; the config flow must support the hassio source. For a future mDNS implementation use the real zeroconf manifest matcher, as described below.

### config_flow.py

Import `HassioServiceInfo` from `homeassistant.helpers.service_info.hassio`. Add `async_step_hassio(self, discovery_info: HassioServiceInfo)` and a confirmation/gateway-selection step, with translations in strings.json and translations. The following illustrates the control flow; helper functions and UI schemas must be implemented and unit-tested in the target HA branch.

```python
from homeassistant.helpers.service_info.hassio import HassioServiceInfo
from homeassistant.helpers.aiohttp_client import async_get_clientsession

async def async_step_hassio(self, discovery_info: HassioServiceInfo):
    """Receive trusted Velbus Manager app discovery."""
    # Validate that this is a trusted installed Velbus Manager app.
    # Validate the config fields, expected app hostname/slug, port,
    # api_version, manager UUID and token format. Do not log the config.
    manager = validate_manager_discovery(discovery_info)
    self._manager_discovery = manager

    # Authenticated, bounded, read-only probe; do not send bus actions.
    # GET /velbus/api/v2/gateways using the token on the request only.
    gateways = await async_probe_manager(
        async_get_clientsession(self.hass), manager
    )
    self._manager_gateways = gateways

    # Empty list: prompt the user to configure a bus in the Manager;
    # allow retry. Multiple buses: require explicit gateway selection.
    # One bus: show confirmation using the same stable gateway ID.
    return await self.async_step_manager_discovery_confirm()
```

Important implementation details:

- Treat this as a trusted Supervisor-delivered config, not an arbitrary untrusted URL. Validate the installed app identity/slug, expected container hostname, integer port 8098 for this app, api_version v2, UUID manager_id and nonempty 64-hex token. Reject userinfo, path, control characters, unexpected redirects or unrelated hostnames. Scope the API secret to this Manager.
- Use HA's shared aiohttp session without closing it; set a bounded timeout for the discovery GET. Send the Bearer header only to the validated Manager. Disable redirects for authentication probes. Treat HTTP 401 as invalid authentication, not an unconfigured bus.
- Do not display or interpolate the token in forms, translations, logs, description_placeholders or diagnostic exports. Redact manager_token and any access_token fields in diagnostics.
- Empty gateway list is a valid response; defer creating a bus entry until a gateway exists. Implement a retry after the app has been configured. Do not create an entry that will silently select whichever gateway is later added.
- For multiple gateways show a picker with names/connection status and store their exact IDs; permit one integration entry per bus. In a single-gateway case still pin the ID in the DSN.
- For newly discovered Manager-backed entries, use `await self.async_set_unique_id(...)` with a stable Manager+gateway identifier (e.g. `manager:<manager_id>:<gateway_id>`), and abort duplicate discovery flows. Do not use the changing discovery message UUID or container IP as unique_id. The config entry ID is distinct from entity/device unique IDs.
- Compare existing entries before creating a new one. On rediscovery of the same identity, update only changed host/port/token using HA's config-entry update/reload mechanism, not edits to .storage. Preserve the existing config entry ID, user settings, existing entity identities, and unrelated raw/Signum entries.
- Do not automatically merge an old manually configured entry or newly reinstalled Manager based only on its name or IP. Offer explicit reconfigure/migration and validate the same physical bus using verified gateway/module identities. If a Manager was reinstalled, treat the changed manager_id/token/gateway IDs as requiring verification; never silently repoint automations.

Suggested new entry data (adapt to the integration's current constants):

```python
{
    CONF_PORT: f"manager://{host}:{port}/{gateway_id}",
    "manager_token": access_token,
    "manager_id": manager_id,
    "manager_gateway_id": gateway_id,
    "manager_addon_slug": discovery_info.slug,
}
```

Preserve an existing VLP/cache field during a reconfigure. The optional HA-local VLP upload is not required for Manager discovery: the Manager's scanned/imported inventory is the source of truth.

### __init__.py, setup/reload/reauth

When creating the controller during `async_setup_entry` pass the stored DSN and `access_token=entry.data.get("manager_token")`. This is already supported by the inspected test integration. Retain the raw transport behavior for entries with no Manager token.

Map persistent authentication failures to HA's appropriate ConfigEntryAuthFailed / reauth flow and transient unavailability to ConfigEntryNotReady. On token or endpoint change, reload the existing integration entry and close the previous client and WebSocket. Use HA's supported APIs, not direct storage-file edits. Never persist a secret in the display title, entity ID or repair message.

### tests / acceptance

The following tests belong in the HA integration and velbus-aio test suites; they are proposed, not already executed against upstream:

1. Supervisor discovery arrives with host, port 8098, manager_id, api_version and access_token. Confirm a single gateway; create one entry with a pinned DSN.
2. Manager has zero gateways: show configure/retry, no silent default entry. Multiple gateways: picker and separate entries, no cross-bus events.
3. Mock authenticated GET /gateways and /actors with token; verify WebSocket upgrade header and gatewayId. Invalid token and 401 -> reauth, no secret logs; DNS failure -> retry.
4. Rediscovery with new registration UUID but same Manager/gateway identity: no duplicate entry. Changed hostname or valid rotated token: update/reload without replacing entity IDs.
5. Clean Manager reinstall, missing gateway or changed physical bus: require explicit confirmation/reconfigure, no fallback to another bus.
6. Existing raw USB/TCP/TLS and manually configured Signum connections continue working. Migration preserves existing integration entries and entity registry IDs.
7. HA setup with host port 4201 disabled: REST 200, WebSocket 101, correct inventory/names, state updates and one authorized test action. Restart both services and verify reconnect.

## 4. Optional external Manager discovery via mDNS

For a standalone Manager outside HAOS, mDNS/Zeroconf is an alternative way to find the service. It is not the Supervisor-discovery mechanism above and it does not deliver credentials securely. This is a future, proposed contract: Beta 6 does not advertise an mDNS Manager service.

Proposed service type `_velbus-manager._tcp.local.`, after agreeing the service type and TXT schema with the maintainers. Advertise only non-secret identity/version information (manager_id, api_version), a hostname and the actual reachable API port. The service must not advertise access_token, raw gateway keys, a Supervisor token or secrets in any TXT record.

The HA integration could add a matching `zeroconf` entry in manifest.json and an `async_step_zeroconf` handler using ZeroconfServiceInfo. Validate service identity and use a manual confirmation/pairing step to obtain the API token out of band from an authenticated administrator, or design a separately authenticated pairing protocol. Do not send an existing token to an unverified advertised endpoint, and do not assume mDNS is authenticated. For external networks implement an appropriately secured HTTPS/WSS transport and certificate validation before carrying credentials. The current Manager client uses HTTP/WS; adding secure external transport is a separate implementation task.

See [HA manifest Zeroconf documentation](https://developers.home-assistant.io/docs/creating_integration_manifest/#zeroconf).

## 5. Migration away from temporary 4201

1. Install a Velbus integration/velbus-aio version implementing the above flow on the test HA system.
2. Restart Manager and verify Supervisor discovery is received. Configure the correct bus; confirm the discovered integration, or reconfigure the existing entry in place.
3. Verify the entry uses the discovered app hostname with port 8098, a pinned gateway ID and the correct token. Check both the REST and WebSocket paths.
4. Remove the optional host port mapping from the Manager App Network configuration (`8098/tcp: null`), save and restart. Keep the Ingress configuration UI enabled and leave the internal API listener running.
5. Verify the host's 4201 no longer accepts API connections while HA still sees the same modules, channels, IDs and live states. Test recovery after both restarts.

Do not remove the 4201 mapping before the new internal connection is verified. For Beta 6 the mapping is disabled by default; existing manually mapped test installations require the explicit change. The App already implements discovery registration and Bearer validation; the work described here is an integration/library handoff. No change to a user's live system is part of publishing these docs.
