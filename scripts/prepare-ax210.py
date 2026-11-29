"""Create a separate Tahoe EFI with the optional AX210 Wi-Fi (and Bluetooth) drivers enabled."""

import argparse
import hashlib
import io
from pathlib import Path, PurePosixPath
import plistlib
import shutil
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

WIFI_ARCHIVE = (
    "https://github.com/laobamac/itlwm/releases/download/v2.4.0-alpha/"
    "AirportItlwm-Tahoe-v2.4.0-RELEASE-alpha-7204c69.zip",
    "a5d098e6752592435c021aa6e8d08c64ee6aab9f2786660a6c72d7af1218fcf9",
)
INTEL_BT_ARCHIVE = (
    "https://github.com/OpenIntelWireless/IntelBluetoothFirmware/releases/download/"
    "v2.4.0/IntelBluetooth-v2.4.0.zip",
    "78418daa11f620012fc53ba68cbd643c2642a45f2f96c594fd01aaf2bc68fe2b",
)
BRCM_ARCHIVE = (
    "https://github.com/acidanthera/BrcmPatchRAM/releases/download/2.7.2/"
    "BrcmPatchRAM-2.7.2-RELEASE.zip",
    "e1c1c55347526d031a8ae2fdd1f52efa3019161e497fb38e1cfa809752f8af21",
)

APPLE_NVRAM = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
# BlueToolFixup 2.7.0+ requires these for Intel Bluetooth (BrcmPatchRAM README).
BT_NVRAM = {
    "bluetoothExternalDongleFailed": b"\x00",
    "bluetoothInternalControllerInfo": bytes(14),
}
# IntelBTPatcher 2.4.0 predates macOS 26; this is its Lilu compatibility flag.
BT_BOOT_ARG = "-ibtcompatbeta"


def fetch(archive, parser):
    url, sha256 = archive
    with urlopen(url, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        parser.exit(1, f"Checksum mismatch for {url}\n")
    return ZipFile(io.BytesIO(data))


def extract_bundle(archive, bundle, kexts):
    """Copy every file of BUNDLE from the archive into the Kexts directory."""
    prefix = f"{bundle}/"
    members = [m for m in archive.infolist() if m.filename.startswith(prefix) and not m.is_dir()]
    if not members:
        raise SystemExit(f"{bundle} is missing from the release archive")
    for member in members:
        relative = PurePosixPath(member.filename)
        if ".." in relative.parts:
            raise SystemExit(f"Unsafe path in archive: {member.filename}")
        path = kexts.joinpath(*relative.parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(archive.read(member))
        if relative.parts[-2:-1] == ("MacOS",):
            path.chmod(0o755)


def kext_entry(bundle, comment, executable=True, min_kernel="", max_kernel=""):
    name = bundle.removesuffix(".kext")
    return {
        "Arch": "x86_64", "BundlePath": bundle, "Comment": comment, "Enabled": True,
        "ExecutablePath": f"Contents/MacOS/{name}" if executable else "",
        "MaxKernel": max_kernel, "MinKernel": min_kernel, "PlistPath": "Contents/Info.plist",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="existing NUC EFI directory")
    parser.add_argument("destination", type=Path, help="new EFI directory")
    parser.add_argument("--bluetooth", action="store_true",
                        help="also add the AX210 Bluetooth stack (IntelBluetoothFirmware + BlueToolFixup)")
    args = parser.parse_args()
    source = args.source.resolve()
    destination = args.destination.resolve()
    if destination.exists() or source == destination or source in destination.parents:
        parser.error("choose an unused destination outside the source EFI")
    config_path = Path("OC/config.plist")
    config = plistlib.loads((source / config_path).read_bytes())
    entries = config["Kernel"]["Add"]
    present = {e["BundlePath"].lower() for e in entries}
    conflicts = {"airportitlwm.kext", "itlwm.kext", "intelbluetoothfirmware.kext",
                 "intelbtpatcher.kext", "bluetoolfixup.kext"}
    if present & conflicts:
        parser.error("use the wired baseline EFI as the source")
    if "lilu.kext" not in present:
        parser.error("the source EFI must load Lilu.kext")

    archives = {"wifi": fetch(WIFI_ARCHIVE, parser)}
    if args.bluetooth:
        archives["intel_bt"] = fetch(INTEL_BT_ARCHIVE, parser)
        archives["brcm"] = fetch(BRCM_ARCHIVE, parser)

    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        efi = Path(staging) / "EFI"
        shutil.copytree(source, efi)
        kexts = efi / "OC/Kexts"

        extract_bundle(archives["wifi"], "AirportItlwm.kext", kexts)
        entries.append(kext_entry("AirportItlwm.kext", "AX210 Tahoe alpha 7204c69",
                                  min_kernel="25.6.0", max_kernel="25.99.99"))

        if args.bluetooth:
            extract_bundle(archives["brcm"], "BlueToolFixup.kext", kexts)
            extract_bundle(archives["intel_bt"], "IntelBluetoothFirmware.kext", kexts)
            extract_bundle(archives["intel_bt"], "IntelBTPatcher.kext", kexts)
            entries.extend([
                kext_entry("BlueToolFixup.kext", "BrcmPatchRAM 2.7.2 BlueToolFixup"),
                kext_entry("IntelBluetoothFirmware.kext", "AX210 Bluetooth firmware 2.4.0"),
                kext_entry("IntelBTPatcher.kext", "AX210 Bluetooth patcher 2.4.0"),
            ])
            nvram = config["NVRAM"]
            add = nvram["Add"].setdefault(APPLE_NVRAM, {})
            delete = nvram["Delete"].setdefault(APPLE_NVRAM, [])
            for key, value in BT_NVRAM.items():
                add[key] = value
                if key not in delete:
                    delete.append(key)
            args_list = add.get("boot-args", "").split()
            if BT_BOOT_ARG not in args_list:
                add["boot-args"] = " ".join(args_list + [BT_BOOT_ARG])

        (efi / config_path).write_bytes(plistlib.dumps(config, sort_keys=False))
        efi.rename(destination)
    print(f"Created AX210 {'Wi-Fi + Bluetooth' if args.bluetooth else 'Wi-Fi'} EFI at {destination}")


if __name__ == "__main__":
    main()
