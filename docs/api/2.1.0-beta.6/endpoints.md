# Complete REST route index — 2.1.0-beta.6

Base path: `/velbus/api/v2`. Every operation requires the Manager bearer token on port 8098 (or the explicitly enabled temporary host-port mapping). See [OpenAPI](openapi.json) for parameter and body schemas. WebSocket is documented separately in [the API guide](README.md).

This is an inventory of released routes, not a declaration that all hardware or test operations are supported. HTTP methods with firmware-dependent or diagnostic functions must be checked against the exact model and build; previews are not physical writes. No hidden test modes should be enabled in a normal installation.

## Integration API (beta) (29 operations)

| Method | Path (relative to base) | Summary |
|---|---|---|
| GET | `/actors` | Returns all modules |
| GET | `/actors/functionality` | Returns most useful actors |
| GET | `/actors/{actorId}` | Returns module with provided id |
| GET | `/extensions/sunriseandsunset` |  |
| GET | `/gateways` | Returns all gateways |
| POST | `/gateways` | Posts a new gateway (from body) |
| GET | `/gateways/serial-devices` |  |
| POST | `/gateways/test` |  |
| DELETE | `/gateways/{gatewayId}` | Deletes an existing gateway |
| GET | `/gateways/{gatewayId}` | Returns the gateway with provided id |
| PUT | `/gateways/{gatewayId}` | Updates an existing gateway (from body) |
| GET | `/gateways/{gatewayId}/actors` | Returns all modules associated to the gateway with provided id |
| POST | `/gateways/{gatewayId}/test` |  |
| GET | `/manager/clock` |  |
| PUT | `/manager/clock/{gatewayId}` |  |
| POST | `/manager/clock/{gatewayId}/sync` |  |
| GET | `/things/{thingId}` | Returns the thing with provided id with properties, actions and events metadata. |
| GET | `/things/{thingId}/actions` | List currently running/queued actions (not the supported action catalogue) |
| POST | `/things/{thingId}/actions` | Requests (an) action(s) to be performed. |
| GET | `/things/{thingId}/actions/{actionName}` | List currently running/queued actions (not the supported action catalogue) |
| POST | `/things/{thingId}/actions/{actionName}` | Requests an action to be performed. |
| GET | `/things/{thingId}/events` | Returns the events of a given thing |
| GET | `/things/{thingId}/properties` | Returns all the properties of the thing with provided id. |
| PUT | `/things/{thingId}/properties` | Set all the properties of the thing with provided id. Properties will be ignored if they are readonly properties or whenever there's no conversion defined. |
| GET | `/things/{thingId}/properties/{propertyName}` | Returns the property of the actor with provided id. |
| PUT | `/things/{thingId}/properties/{propertyName}` | Set all the properties of the thing with provided id. Properties will be ignored if they are readonly properties or whenever there's no conversion defined. |
| GET | `/velbus/moduleinfo` |  |
| GET | `/vlp/download` |  |
| POST | `/vlp/upload` | Upload a VLP project to the selected Manager gateway |

## Firmware-dependent / preview (beta) (117 operations)

| Method | Path (relative to base) | Summary |
|---|---|---|
| GET | `/glass-panels/{model}/{firmwareBuild}/buttons` |  |
| GET | `/module-profiles` | List pinned source module types and firmware builds; not callable capabilities. |
| GET | `/module-profiles/{model}` | Read the source metadata for a module type, not a physical actor. |
| GET | `/module-profiles/{model}/{firmwareBuild}` | Read one exact source firmware build; no compatibility fallback. |
| GET | `/module-profiles/{model}/{firmwareBuild}/action-identity/{rawActionId}` | Non-executable source action identity, requiring exact type and rule. |
| GET | `/module-profiles/{model}/{firmwareBuild}/action-rule-reuse/{rawActionId}` | Compare two pinned source action signatures, not firmware behavior. This authorized GET cannot issue module, simulator or bus commands. |
| GET | `/module-profiles/{model}/{firmwareBuild}/actions` | Read pinned Delphi action candidates, not callable operating commands. |
| GET | `/module-profiles/{model}/{firmwareBuild}/capabilities` | Shared virtual-operation metadata. NOT a callable Manager/hardware capability. No physical actor, bus read or write is performed by this GET. |
| GET | `/module-profiles/{model}/{firmwareBuild}/delphi-action-mappings` | Read Delphi action-map names, parameter symbols and source lines for exactly one supported -20 build. Source evidence only; no bus I/O. |
| GET | `/module-profiles/{model}/{firmwareBuild}/factory-registration` | Compare exact source firmware with independently registered actor builds. Metadata only; this route never grants configuration or hardware access. |
| GET | `/module-profiles/{model}/{firmwareBuild}/manager21` | Manager 2.1 exact-build read-only capability contract for future Home Assistant, MCP and web-based VelbusLink clients. It does not bypass existing authorization or enable simulator/hardware actions. |
| GET | `/module-profiles/{model}/{firmwareBuild}/manager21/source` | All Manager 2.0 module/build identity metadata, available in Manager 2.1 without duplicating the source catalog or granting runtime capabilities. This route never contacts a bus, module, simulator or gateway. |
| GET | `/module-profiles/{model}/{firmwareBuild}/record-layout` | Exact source record offsets and widths, without exposing any mutable bus/simulator memory or accepting synthetic input as a real device. |
| GET | `/modules/{moduleId}/configuration/actions` |  |
| POST | `/modules/{moduleId}/configuration/actions/preview` |  |
| GET | `/modules/{moduleId}/configuration/actions/source` |  |
| POST | `/modules/{moduleId}/configuration/actions/source/append/preview` | Append one exact Delphi action to a copied full-image preview; no commit. |
| POST | `/modules/{moduleId}/configuration/actions/source/memory-write-plan/preview` | Compile a real Delphi byte-write/readback packet plan from a validated full-image action proposal. The bus is never touched by this endpoint. |
| POST | `/modules/{moduleId}/configuration/actions/source/preview` |  |
| POST | `/modules/{moduleId}/configuration/actions/source/remove/{table}/{slot}/preview` | Remove one existing action slot in a detached preview; no commit. |
| POST | `/modules/{moduleId}/configuration/actions/source/update/{table}/{slot}/preview` | Replace one source action using existing Delphi-derived memory codec; preview only. |
| GET | `/modules/{moduleId}/configuration/alarms` |  |
| POST | `/modules/{moduleId}/configuration/alarms/preview` |  |
| GET | `/modules/{moduleId}/configuration/basic` |  |
| POST | `/modules/{moduleId}/configuration/basic/preview` |  |
| GET | `/modules/{moduleId}/configuration/bundle` |  |
| POST | `/modules/{moduleId}/configuration/bundle/preview/{kind}` | Dispatch source-backed configuration previews through existing validated services. This never commits or writes module memory. Categories are deliberately explicit: unknown kinds fail closed. |
| GET | `/modules/{moduleId}/configuration/calendar` |  |
| POST | `/modules/{moduleId}/configuration/calendar/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-actions` |  |
| GET | `/modules/{moduleId}/configuration/elo-actions/catalog` |  |
| GET | `/modules/{moduleId}/configuration/elo-actions/{slot}` |  |
| POST | `/modules/{moduleId}/configuration/elo-actions/{slot}/preview-raw` |  |
| GET | `/modules/{moduleId}/configuration/elo-bitmaps` |  |
| GET | `/modules/{moduleId}/configuration/elo-bitmaps/{page}` |  |
| POST | `/modules/{moduleId}/configuration/elo-bitmaps/{page}/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-clock` |  |
| POST | `/modules/{moduleId}/configuration/elo-clock/alarms/{index}/preview` |  |
| POST | `/modules/{moduleId}/configuration/elo-clock/options/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-colors` |  |
| GET | `/modules/{moduleId}/configuration/elo-colors/edges/{kind}/{page}` |  |
| POST | `/modules/{moduleId}/configuration/elo-colors/edges/{kind}/{page}/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-colors/palettes/{slot}` |  |
| POST | `/modules/{moduleId}/configuration/elo-colors/palettes/{slot}/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-external` |  |
| GET | `/modules/{moduleId}/configuration/elo-external/{kind}/{index}` |  |
| POST | `/modules/{moduleId}/configuration/elo-external/{kind}/{index}/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-oled` |  |
| POST | `/modules/{moduleId}/configuration/elo-oled/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-programs` |  |
| GET | `/modules/{moduleId}/configuration/elo-programs/action-catalog` |  |
| GET | `/modules/{moduleId}/configuration/elo-programs/{slot}` |  |
| POST | `/modules/{moduleId}/configuration/elo-programs/{slot}/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-pushbuttons` |  |
| GET | `/modules/{moduleId}/configuration/elo-pushbuttons/{index}` |  |
| POST | `/modules/{moduleId}/configuration/elo-pushbuttons/{index}/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-sensor` |  |
| GET | `/modules/{moduleId}/configuration/elo-sensor/scalars` |  |
| GET | `/modules/{moduleId}/configuration/elo-sensor/scalars/{field}` |  |
| POST | `/modules/{moduleId}/configuration/elo-sensor/scalars/{field}/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-touch` |  |
| GET | `/modules/{moduleId}/configuration/elo-touch/fields/{field}` |  |
| POST | `/modules/{moduleId}/configuration/elo-touch/fields/{field}/preview` |  |
| GET | `/modules/{moduleId}/configuration/elo-touch/long-press` |  |
| POST | `/modules/{moduleId}/configuration/elo-touch/long-press/preview` |  |
| GET | `/modules/{moduleId}/configuration/overview` |  |
| GET | `/modules/{moduleId}/configuration/overview/action-table/count/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/action-table/slots/{ordinal}/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/clock-storage/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/counter-alarms/{ordinal}/caption/live` |  |
| PUT | `/modules/{moduleId}/configuration/overview/counter-alarms/{ordinal}/caption/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/counter-alarms/{ordinal}/live` |  |
| PUT | `/modules/{moduleId}/configuration/overview/counter-alarms/{ordinal}/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/counters/{channel}/calibration/live` |  |
| PUT | `/modules/{moduleId}/configuration/overview/counters/{channel}/calibration/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/counters/{ordinal}/caption/live` |  |
| PUT | `/modules/{moduleId}/configuration/overview/counters/{ordinal}/caption/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/dimmers/{channel}/settings/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/inputs/longpress/live` |  |
| PUT | `/modules/{moduleId}/configuration/overview/inputs/longpress/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/inputs/{channel}/settings/live` |  |
| PUT | `/modules/{moduleId}/configuration/overview/inputs/{channel}/settings/live` |  |
| PUT | `/modules/{moduleId}/configuration/overview/module-caption/live` |  |
| PUT | `/modules/{moduleId}/configuration/overview/module-layer/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/module-metadata/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/program-table/count/live` |  |
| GET | `/modules/{moduleId}/configuration/overview/program-table/slots/{ordinal}/live` |  |
| POST | `/modules/{moduleId}/configuration/overview/scenes/preview` |  |
| GET | `/modules/{moduleId}/configuration/overview/solar-calendar/{bank}/live` |  |
| PUT | `/modules/{moduleId}/configuration/overview/solar-calendar/{bank}/live` |  |
| GET | `/modules/{moduleId}/configuration/programs` |  |
| POST | `/modules/{moduleId}/configuration/programs/preview` |  |
| POST | `/modules/{moduleId}/configuration/programs/steps/append/preview` |  |
| POST | `/modules/{moduleId}/configuration/programs/steps/{slot}/remove/preview` |  |
| POST | `/modules/{moduleId}/configuration/programs/steps/{slot}/replace/preview` |  |
| GET | `/modules/{moduleId}/configuration/sensors` |  |
| POST | `/modules/{moduleId}/configuration/sensors/preview` |  |
| PUT | `/modules/{moduleId}/configuration/{kind}` |  |
| GET | `/modules/{moduleId}/manager21/operations/{operationId}` |  |
| POST | `/modules/{moduleId}/manager21/operations/{operationId}/preview` |  |
| GET | `/modules/{moduleId}/manager21/profile` |  |
| GET | `/source-coverage` |  |
| GET | `/source-coverage/modules/{model}/{build}` |  |
| POST | `/source20-commands/modules/{moduleId}/{operation}/execute` | Physical test only: disabled by default, requires configured opt-in, an authorized test role, a specific confirmation header, and exact source, model, firmware and address. Never used by preview endpoints. A successful SendPacket is NOT a firmware acknowledgement. |
| GET | `/source20-commands/{model}/{firmwareBuild}` |  |
| POST | `/source20-commands/{model}/{firmwareBuild}/{operation}/preview` |  |
| POST | `/source20-schedules/modules/{moduleId}/clock/read` | Bounded, exact-module live clock readback. Sends the original D7 request, waits for D8/B7/AF replies from the same gateway and module address, then independently decodes them with source rules. Default disabled. No clock modification or time-zone inference. |
| POST | `/source20-schedules/modules/{moduleId}/{operation}/execute` | Opt-in test only. Never infers local time. Broadcasts require an additional explicit opt-in because the packet affects the full bus. Dispatching does NOT imply an acknowledged action by the firmware. |
| POST | `/source20-schedules/{model}/{firmwareBuild}/{operation}/preview` |  |
| GET | `/workspace/connections` |  |
| POST | `/workspace/connections/managers` |  |
| DELETE | `/workspace/connections/managers/{id}` |  |
| GET | `/workspace/connections/managers/{id}/actors` |  |
| GET | `/workspace/connections/managers/{id}/gateways` |  |
| GET | `/workspace/connections/managers/{id}/things/{actorId}/events` |  |
| POST | `/workspace/connections/signum` |  |
| DELETE | `/workspace/connections/signum/{id}` |  |

## Development/diagnostic — not a supported integration operation (47 operations)

| Method | Path (relative to base) | Summary |
|---|---|---|
| GET | `/glass-panels/{model}/{firmwareBuild}/buttons/simulator/brightness` |  |
| POST | `/glass-panels/{model}/{firmwareBuild}/buttons/simulator/brightness` |  |
| GET | `/glass-panels/{model}/{firmwareBuild}/buttons/simulator/color-time` |  |
| POST | `/glass-panels/{model}/{firmwareBuild}/buttons/simulator/color-time` |  |
| POST | `/glass-panels/{model}/{firmwareBuild}/buttons/simulator/event` |  |
| POST | `/glass-panels/{model}/{firmwareBuild}/buttons/simulator/lock-action` |  |
| POST | `/glass-panels/{model}/{firmwareBuild}/buttons/simulator/status` |  |
| POST | `/modules/{moduleId}/configuration/actions/simulation/commit` |  |
| POST | `/modules/{moduleId}/configuration/actions/source/hardware-test-commit` | Strictly opt-in, physical test EEPROM writer. Never enabled by default. Rebuilds the approved full-list preview; preflights ALL old bytes, writes one byte, reads it back, and rolls back all attempted bytes on failure. No claim of atomicity or accepted module behavior. |
| POST | `/modules/{moduleId}/configuration/bundle/hardware-test-commit/{kind}` | Hardware test only: validate a real source preview for the selected configuration family, preflight live EEPROM, write and independently read each byte, rollback attempted writes on any mismatch. Default disabled, no production write path or hidden permissions. |
| POST | `/modules/{moduleId}/configuration/elo-actions/read-count` |  |
| POST | `/modules/{moduleId}/configuration/elo-actions/test-session` |  |
| POST | `/modules/{moduleId}/configuration/elo-actions/{slot}/inspect-source` |  |
| POST | `/modules/{moduleId}/configuration/elo-actions/{slot}/preview-raw-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-actions/{slot}/read-record` |  |
| POST | `/modules/{moduleId}/configuration/elo-bitmaps/read-headers` |  |
| POST | `/modules/{moduleId}/configuration/elo-bitmaps/{page}/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-bitmaps/{page}/read-next` |  |
| POST | `/modules/{moduleId}/configuration/elo-clock/alarms/{index}/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-clock/options/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-clock/read-record` |  |
| POST | `/modules/{moduleId}/configuration/elo-clock/test-session` |  |
| POST | `/modules/{moduleId}/configuration/elo-colors/edges/{kind}/{page}/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-colors/edges/{kind}/{page}/read-record` |  |
| POST | `/modules/{moduleId}/configuration/elo-colors/palettes/{slot}/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-colors/palettes/{slot}/read-record` |  |
| POST | `/modules/{moduleId}/configuration/elo-colors/test-session` |  |
| POST | `/modules/{moduleId}/configuration/elo-external/test-session` |  |
| POST | `/modules/{moduleId}/configuration/elo-external/{kind}/{index}/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-external/{kind}/{index}/read-record` |  |
| POST | `/modules/{moduleId}/configuration/elo-programs/read-count` |  |
| POST | `/modules/{moduleId}/configuration/elo-programs/test-session` |  |
| POST | `/modules/{moduleId}/configuration/elo-programs/{slot}/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-programs/{slot}/read-record` |  |
| POST | `/modules/{moduleId}/configuration/elo-pushbuttons/test-session` |  |
| POST | `/modules/{moduleId}/configuration/elo-pushbuttons/{index}/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-pushbuttons/{index}/read-record` |  |
| POST | `/modules/{moduleId}/configuration/elo-sensor/read-record` |  |
| POST | `/modules/{moduleId}/configuration/elo-sensor/scalars/{field}/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-sensor/test-session` |  |
| POST | `/modules/{moduleId}/configuration/elo-touch/fields/{field}/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-touch/long-press/preview-verified` |  |
| POST | `/modules/{moduleId}/configuration/elo-touch/read-advanced` |  |
| POST | `/modules/{moduleId}/configuration/elo-touch/read-long-press` |  |
| POST | `/modules/{moduleId}/configuration/elo-touch/test-session` |  |
| GET | `/modules/{moduleId}/configuration/overview/clock-storage/bytes/{address}/live` | Read one byte from this firmware’s stored clock or solar calendar by its decimal EEPROM address. |
| POST | `/modules/{moduleId}/configuration/sensors/simulation/commit` |  |
