"""Verify the signature, CPU architecture and deployment targets of a macOS App."""
import argparse
import json
from pathlib import Path
import plistlib
import re
import subprocess


MACH_O_MAGIC = {
    b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe",
    b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe",
    b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca",
    b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca",
}


def version_tuple(text):
    return tuple(int(part) for part in text.split(".")) + (0,) * (3 - len(text.split(".")))


def verify(application, expected_arch=None):
    application = application.resolve()
    with (application / "Contents/Info.plist").open("rb") as stream:
        info = plistlib.load(stream)
    minimum = info["LSMinimumSystemVersion"]
    assert info["LSUIElement"] is True
    assert info["CFBundleIdentifier"] == "com.naiwa.deleter"
    assert info["CFBundleShortVersionString"] != "0.0.0"
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(application)], check=True)
    executable = application / "Contents/MacOS" / info["CFBundleExecutable"]
    archs = subprocess.check_output(["/usr/bin/lipo", "-archs", str(executable)], text=True).split()
    if expected_arch is not None:
        assert archs == [expected_arch], f"Expected {expected_arch}, found {archs}"
    highest_minimum = "0.0"
    checked = 0
    for path in application.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as stream:
            if stream.read(4) not in MACH_O_MAGIC:
                continue
        binary_archs = subprocess.check_output(["/usr/bin/lipo", "-archs", str(path)], text=True).split()
        assert set(archs).issubset(binary_archs), f"Architecture mismatch: {path} ({binary_archs})"
        output = subprocess.check_output(["/usr/bin/xcrun", "vtool", "-show-build", str(path)], text=True)
        targets = re.findall(r"^\s*minos\s+([\d.]+)\s*$", output, re.MULTILINE)
        targets += re.findall(r"LC_VERSION_MIN_MACOSX\b.*?\n\s*version\s+([\d.]+)", output, re.DOTALL)
        assert targets, f"Missing macOS deployment target: {path}"
        for target in targets:
            assert version_tuple(target) <= version_tuple(minimum), (
                f"{path.relative_to(application)} requires macOS {target}, above declared {minimum}"
            )
            if version_tuple(target) > version_tuple(highest_minimum):
                highest_minimum = target
        checked += 1
    return {
        "architectures": archs,
        "version": info["CFBundleShortVersionString"],
        "minimum_macos": minimum,
        "highest_binary_minimum": highest_minimum,
        "binaries_checked": checked,
        "signature": "passed",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("application", type=Path)
    parser.add_argument("--arch", choices=("x86_64", "arm64"))
    arguments = parser.parse_args()
    print(json.dumps(verify(arguments.application, arguments.arch)))
