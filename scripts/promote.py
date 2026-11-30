"""Create/update public HA app manifest after verified image publication."""
from pathlib import Path
import re
import sys
import shutil
from app_profile import is_headless, is_simple, is_portable, is_testport

assert len(sys.argv) == 2
version = sys.argv[1]
assert re.fullmatch(r"(?:0\.\d+\.\d+|2\.1\.\d+)-beta\.\d+", version), version
root = Path(__file__).resolve().parents[1]
app = root / "velbus_manager_2_beta"
manifest = app / "config.yaml"
if manifest.exists():
    original = manifest.read_text()
    found = re.search(r'^version: "(.*?)"$', original, re.M)
    assert found, "Unrecognized version format"
    previous = found.group(1)
    if previous == version:
        print("Already current: " + version)
        sys.exit(0)
    def v_parts(v):
        m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)-beta\.(\d+)", v)
        assert m
        return tuple(map(int, m.groups()))
    assert v_parts(version) > v_parts(previous), "Refusing release downgrade"
    new = original.replace('version: "' + previous + '"', 'version: "' + version + '"', 1)
else:
    template = (root / ".github" / "app-config.template.yaml").read_text()
    new = template.replace("__VERSION__", version)
if version.startswith("2.1."):
    template = root / ".github" / ("app-config.21-testport.template.yaml" if is_testport(version) else "app-config.21-portable.template.yaml" if is_portable(version) else "app-config.21-simple.template.yaml" if is_simple(version) else "app-config.21-headless.template.yaml" if is_headless(version) else "app-config.21.template.yaml")
    new = template.read_text().replace("__VERSION__", version)
    shutil.copytree(root / (".github/translations21-portable" if is_portable(version) else ".github/translations21-simple" if is_simple(version) else ".github/translations21-headless" if is_headless(version) else ".github/translations21"), app / "translations", dirs_exist_ok=True)
assert 'version: "' + version + '"' in new
manifest.write_text(new)
changelog = app / "CHANGELOG.md"
old = changelog.read_text()
notes = ("- Manager 2.1 self-contained binary; USB/TCP configuration and optional protected raw TCP.\n" if version.startswith("2.1.") else "")
if is_testport(version):
    notes = "- Optional test host port mapped to the existing bearer-authenticated API; disabled by default. Manual token display through administrator-only Ingress. No raw bus port.\n"
elif is_portable(version):
    notes = "- Portable Manager settings interface through Home Assistant Ingress; empty app options. USB/TCP, scan, VLP import, clock and security. No raw bus listener.\n"
elif is_simple(version):
    notes += "- Simplified USB/TCP configuration and opt-in hourly clock synchronization; no raw bus listener.\n"
elif is_headless(version):
    notes += "- Headless Manager: configure USB/TCP in the Home Assistant app; no Ingress or separate web UI. Existing connections retained.\n"
security_note = "- Internal bearer-authenticated API; raw host port disabled by default." if is_headless(version) else "- Ingress-only admin UI; raw host port disabled by default."
changelog.write_text(f"# Changelog\n\n## {version}\n\n- Approved compiled Manager beta image for Home Assistant Apps.\n{notes}{security_note}\n- USB device selection is restricted to serial USB interfaces.\n\n" + old.removeprefix("# Changelog\n").lstrip())
print("Prepared HA app catalogue release", version)
