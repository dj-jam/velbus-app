# Manager 2.1 beta.1 — private release candidate

This is a binary-only update of the existing Velbus Manager HA app.
The Manager baseline is private main commit 4ed89d948d8624e6181abd14655fb9e29b3f845d,
with an app-specific, locally tested overlay. Keep the existing app slug
`velbus_manager_2_beta`, persistent installation data, discovery identity,
API token and admin-only Ingress.

## Configuration
- `bus_mode: ui`: default, preserve existing gateways and use Manager UI.
- `bus_mode: usb`: select an explicitly mapped serial device.
- `bus_mode: tcp`: configure gateway IP, port, TLS and optional access key.
- Explicit transport replacement is required for a changed endpoint.
- Raw TCP: off by default, TLS with separate access key; experimental
  read-only or single-client maintenance modes. Map 27015 only when needed.
- REST/WS for HA Core remains token-protected on internal 8098; backend 4201
  remains loopback-only.

## Acceptance and release
Local AMD64 container with no external network passed startup, HTTP/WS auth,
gateway/discovery persistence, two authenticated raw status clients, TLS/CRC
rejection and maintenance mode write guard. Both binary builds completed.
13 configuration tests and 11 transport tests passed (USB via PTY).
Actual HA OS Supervisor, physical USB, native ARM64 runtime, VelbusLink
interoperability and production licensing remain open.

The private candidate workflow builds and tests both architectures without
publishing images. The 2.1 release does not automatically publish an image.
Only dispatch the publishing workflow after explicit release approval; catalog
promotion still requires the multiarch image to be anonymously pullable.
The existing app catalog stays at 0.1.0-beta.6 until that gate passes.
