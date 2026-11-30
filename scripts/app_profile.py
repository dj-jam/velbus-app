"""Stable release profile selection; historical app tags retain their original packaging."""
import re
import sys

def version_parts(version):
    m = re.fullmatch(r"(0\.\d+\.\d+|2\.1\.\d+)-beta\.(\d+)", version.removeprefix("v"))
    if not m:
        raise ValueError("Invalid app beta version")
    return (*map(int, m.group(1).split(".")), int(m.group(2)))

def is_portable(version):
    return version_parts(version) >= (2, 1, 0, 5)

def is_testport(version):
    return version_parts(version) >= (2, 1, 0, 6)

def is_headless(version):
    return (2, 1, 0, 3) <= version_parts(version) < (2, 1, 0, 5)

def is_simple(version):
    return (2, 1, 0, 4) <= version_parts(version) < (2, 1, 0, 5)

def dockerfile(version):
    parts = version_parts(version)
    if is_testport(version):
        return "release/Dockerfile.21-testport"
    if is_portable(version):
        return "release/Dockerfile.21-portable"
    if is_simple(version):
        return "release/Dockerfile.21-simple"
    if is_headless(version):
        return "release/Dockerfile.21-headless"
    return "release/Dockerfile.21" if parts[0] == 2 else "release/Dockerfile"

if __name__ == "__main__":
    assert len(sys.argv) == 2
    print(dockerfile(sys.argv[1]))
