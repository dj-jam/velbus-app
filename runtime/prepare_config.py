#!/usr/bin/env python3
"""Validate HA Supervisor options; never print passwords."""
import ipaddress
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

def build_config(o):
    mode = o.get("bus_mode", "existing")
    if mode == "existing":
        mode = "ui"  # Preserve legacy stored gateway identities.
    raw = o.get("raw_mode", "off")
    if mode not in ("ui", "usb", "tcp") or raw not in ("off", "read_only", "maintenance"):
        raise ValueError("Invalid bus/raw mode")
    dev = o.get("serial_device", "")
    host = o.get("gateway_host", "")
    port = o.get("gateway_port", 27015)
    tls = o.get("gateway_tls", True)
    upstream = o.get("gateway_key", "")
    key = o.get("raw_key", "")
    replace = o.get("replace_transport", False)
    if type(port) is not int or not 1 <= port <= 65535 or type(tls) is not bool or type(replace) is not bool:
        raise ValueError("Invalid TCP/transport options")
    if not isinstance(upstream, str) or not isinstance(key, str):
        raise ValueError("Invalid key options")
    if mode == "usb" and (not isinstance(dev, str) or not re.fullmatch(r"/dev/(?:tty(?:ACM|USB)[0-9]+|serial/by-(?:id|path)/[^/\x00-\x1f]+)", dev)):
        raise ValueError("Select the Velbus USB serial interface")
    if mode == "tcp":
        try:
            ip = ipaddress.ip_address(host)
        except (ValueError, TypeError):
            raise ValueError("A valid gateway IP address is required") from None
        if ip.is_unspecified or ip.is_multicast:
            raise ValueError("Invalid gateway IP address")
        if upstream and not tls:
            raise ValueError("An upstream authentication key requires TLS")
    if raw != "off":
        if mode not in ("usb", "tcp"):
            raise ValueError("Raw TCP requires a single configured USB or TCP bus")
        if not re.fullmatch(r"[!-~]{16,128}", key):
            raise ValueError("Raw TCP requires an access key of 16–128 printable ASCII characters")
        if mode == "tcp" and (ip.is_loopback and port == 27015 or key == upstream):
            raise ValueError("Raw gateway and upstream must use distinct endpoints/keys")
    level = o.get("log_level", "Information")
    if level not in ("Information", "Warning", "Error", "Debug"):
        raise ValueError("Invalid log level")
    return {"HaApp": {
        "Enabled": True, "BusMode": mode, "SerialDevice": dev if mode == "usb" else "",
        "GatewayHost": host if mode == "tcp" else "", "GatewayPort": port,
        "GatewayTls": tls, "GatewayKey": upstream if mode == "tcp" else "",
        "ReplaceTransport": replace,
        "Raw": {"Mode": raw, "Key": key if raw != "off" else ""}},
        "DefaultGateway": {"CreateLocal": False},
        "Authentication": {"Enabled": False},
        "Manager": {"Testing": {"Passwordless": False, "LocalCommissioning": {"Enabled": False}},
                    "Source20": {"EnableHardwareMemoryTests": False}},
        "Logging": {"LogLevel": {"Default": level}}}

def build_simple_config(o):
    """Expose just USB/TCP and clock sync. The old modes are migration inputs only."""
    mode = o.get("bus_mode", "usb")
    enabled = o.get("clock_sync", False)
    if type(enabled) is not bool:
        raise ValueError("Invalid clock sync option")
    if mode not in ("usb", "tcp", "existing", "ui"):
        raise ValueError("Invalid connection type")
    clean = {"bus_mode": mode, "raw_mode": "off", "replace_transport": False}
    if mode == "usb":
        dev = o.get("serial_device") or ""
        if dev:
            clean["serial_device"] = dev
        else:
            clean["bus_mode"] = "existing"
    elif mode == "tcp":
        host = o.get("gateway_host") or ""
        if host:
            clean.update(gateway_host=host, gateway_port=o.get("gateway_port", 27015),
                         gateway_tls=o.get("gateway_tls", True), gateway_key=o.get("gateway_key", ""))
        else:
            clean["bus_mode"] = "existing"
    result = build_config(clean)
    result["HaApp"]["ClockSync"] = enabled
    return result

def build_portable_config():
    config = build_config({"bus_mode": "existing", "raw_mode": "off"})
    config["Manager"]["ConfigurationUI"] = {"Enabled": True}
    return config

def main():
    os.umask(0o077)
    data = pathlib.Path("/data")
    options_path = pathlib.Path(os.environ.get("MANAGER_SERIAL_OPTIONS_FILE", str(data / "options.json")))
    builder = build_simple_config if os.environ.get("VELBUS_APP_PROFILE") == "simple" else build_config
    config = build_portable_config() if os.environ.get("VELBUS_APP_PROFILE") == "portable" else builder(json.loads(options_path.read_text()))
    root = data / ".manager-runtime"
    root.mkdir(mode=0o700, exist_ok=True)
    if root.is_symlink() or root.stat().st_uid != os.getuid():
        raise ValueError("Private runtime directory ownership invalid")
    root.chmod(0o700)
    raw = config["HaApp"]["Raw"]
    if raw["Mode"] != "off":
        cert, key = root / "raw-cert.pem", root / "raw-key.pem"
        if cert.is_symlink() or key.is_symlink():
            raise ValueError("TLS path must not be a symlink")
        if not cert.exists() and not key.exists():
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                            "-days", "365", "-subj", "/CN=Velbus Manager",
                            "-keyout", str(key), "-out", str(cert)],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not cert.is_file() or not key.is_file():
            raise ValueError("Raw TLS key/certificate incomplete")
        key.chmod(0o600)
        raw.update(Certificate=str(cert), PrivateKey=str(key))
    fd, path = tempfile.mkstemp(dir=root, prefix="config-", suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump(config, f)
    os.replace(path, root / "manager.json")
    print("Validated HA app configuration (" + config["HaApp"]["BusMode"] + ", raw " + raw["Mode"] + ")")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        print("Invalid app configuration: " + type(e).__name__, file=sys.stderr)
        sys.exit(1)
