"""Create a separate Tahoe EFI with the optional AX210 Wi-Fi driver enabled."""

import argparse
import hashlib
import io
from pathlib import Path
import plistlib
import shutil
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

ARCHIVE_URL = (
    "https://github.com/laobamac/itlwm/releases/download/v2.4.0-alpha/"
    "AirportItlwm-Tahoe-v2.4.0-RELEASE-alpha-7204c69.zip"
)
SHA256 = "a5d098e6752592435c021aa6e8d08c64ee6aab9f2786660a6c72d7af1218fcf9"
BUNDLE = "AirportItlwm.kext"
PLIST = "Contents/Info.plist"
BINARY = "Contents/MacOS/AirportItlwm"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="existing NUC EFI directory")
    parser.add_argument("destination", type=Path, help="new EFI directory")
    args = parser.parse_args()
    source = args.source.resolve()
    destination = args.destination.resolve()
    if destination.exists() or source == destination or source in destination.parents:
        parser.error("choose an unused destination outside the source EFI")
    config_path = Path("OC/config.plist")
    config = plistlib.loads((source / config_path).read_bytes())
    entries = config["Kernel"]["Add"]
    if any(e["BundlePath"].lower() in {"airportitlwm.kext", "itlwm.kext"} for e in entries):
        parser.error("use the wired baseline EFI as the source")

    with urlopen(ARCHIVE_URL, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        parser.exit(1, "The AX210 archive checksum differs from the pinned release.\n")

    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        efi = Path(staging) / "EFI"
        shutil.copytree(source, efi)
        bundle = efi / "OC/Kexts" / BUNDLE
        bundle.mkdir()
        with ZipFile(io.BytesIO(data)) as archive:
            for member in [PLIST, BINARY]:
                path = bundle / member
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.read(f"{BUNDLE}/{member}"))
        (bundle / BINARY).chmod(0o755)
        entries.append({
            "Arch": "x86_64", "BundlePath": BUNDLE, "Comment": "AX210 Tahoe alpha 7204c69",
            "Enabled": True, "ExecutablePath": BINARY, "PlistPath": PLIST,
            "MinKernel": "25.6.0", "MaxKernel": "25.99.99",
        })
        (efi / config_path).write_bytes(plistlib.dumps(config, sort_keys=False))
        efi.rename(destination)
    print(f"Created AX210 Wi-Fi EFI at {destination}")


if __name__ == "__main__":
    main()
