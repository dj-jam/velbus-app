"""Verify that uploaded archive is runtime-only and safe to unpack."""
import argparse
from app_profile import is_headless, is_portable
from pathlib import PurePosixPath
import tarfile

p = argparse.ArgumentParser()
p.add_argument("archive")
p.add_argument("--version", help="Enforce the version-specific frontend profile")
a = p.parse_args()
with tarfile.open(a.archive, "r:gz") as tar:
    names = set()
    size = 0
    for entry in tar:
        path = PurePosixPath(entry.name)
        assert not path.is_absolute() and ".." not in path.parts
        assert entry.isfile() or entry.isdir(), entry.name
        if entry.isdir():
            continue
        size += entry.size
        assert size <= 600 * 1024 * 1024
        normalized = str(path).removeprefix("./")
        assert normalized not in names
        names.add(normalized)
        assert not any(normalized.endswith(e) for e in (".cs", ".ts", ".pdb", ".env", ".map", ".sln", ".csproj"))
        assert not any(part in (".git", ".ssh", "secret", "src", "node_modules") for part in path.parts)
    headless = a.version is not None and is_headless(a.version)
    if a.version is not None and is_portable(a.version):
        assert {n for n in names if n.startswith("wwwroot/")} == {"wwwroot/manager-config/index.html","wwwroot/manager-config/app.js","wwwroot/manager-config/app.css"}
    elif headless:
        assert not any(name.startswith("wwwroot/") for name in names), "Headless payload includes frontend files"
    else:
        assert "wwwroot/velbus-ui/index.html" in names
    if "Velbus.Signum.Release.dll" in names:
        assert any(name.endswith(".deps.json") for name in names)
    else:
        assert "Velbus.Signum.Release" in names
        assert "appsettings.json" in names
        member = next(m for m in tar.getmembers() if str(PurePosixPath(m.name)).removeprefix("./") == "Velbus.Signum.Release")
        assert member.mode & 0o111
        with tar.extractfile(member) as f:
            header = f.read(20)
        assert header[:4] == b"\x7fELF" and header[4] == 2
        assert int.from_bytes(header[18:20], "little") in (62, 183)
        assert not any(name.endswith(".dll") for name in names)
print(f"PASS compiled-only archive: {len(names)} files, {size} bytes")
