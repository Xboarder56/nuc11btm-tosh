# macOS Tahoe on Intel NUC 11 Extreme

OpenCore 1.0.8 EFI for a fresh macOS 26 installation on a NUC11BTMi7 or NUC11BTMi9 with a Radeon RX 6800. Connect the monitor to HDMI or DisplayPort on the Radeon.

The ACPI and USB configuration was checked against an i7-11700B running BIOS `DBTGL579.0075.2026.0827.2308`. The original EFI came from an i9. Both models still need a physical Tahoe boot test. [Changelog](changelog.md)

## Install from USB

1. Create a **full Tahoe installer** on a spare GUID-partitioned USB drive. Apple’s `createinstallmedia` erases the selected volume. Have wired Ethernet available for installation. [Apple’s installer instructions](https://support.apple.com/en-us/101578)
2. Personalize a copy of `EFI/OC/config.plist` under `PlatformInfo → Generic`. Generate a MacPro7,1 serial and matching MLB with `macserial -m MacPro7,1 -n 1`, generate a UUID with `uuidgen`, and set ROM to six bytes of Data. Keep one identity per machine across reinstalls. The tracked EFI contains placeholders. If you already have a personalized `local-install/EFI`, use that copy. [Identity setup](https://dortania.github.io/OpenCore-Post-Install/universal/iservices.html)
3. Mount the USB’s EFI System Partition and copy the personalized `EFI` folder to its root. Verify `EFI/BOOT/BOOTx64.efi` exists. In the NUC firmware, use UEFI boot, turn off UEFI Secure Boot and select PCIe graphics if available.
4. Press **F10**, select the USB’s UEFI entry and choose **Install macOS Tahoe**. In Disk Utility, choose **View → Show All Devices**. The inspected i7 has three NVMe controllers. Confirm the destination by model and capacity before erasing it as GUID/APFS. Continue booting OpenCore from USB through the restarts, selecting **macOS Installer** on the target while it appears, then the installed system.
5. At the desktop, check Radeon Metal acceleration, Ethernet DHCP, USB storage and a cold boot. Back up the internal EFI partition before copying in the same personalized EFI. Preserve Windows Boot Manager and keep the USB for recovery.

## Hardware status

| Component | Configuration and first check |
| --- | --- |
| Radeon RX 6800 | The i7 reports `1002:73BF`. WhateverGreen applies `agdpmod=pikera`. Check Metal in System Information → Graphics/Displays. For an AMD connector panic, see [Dortania’s Tahoe notes](https://dortania.github.io/OpenCore-Install-Guide/extras/tahoe.html). |
| Intel UHD | Disabled for installation. WhateverXe lists the i7’s `8086:9A60` and requires a post-install graphics package. Tiger Lake-H45 remains unverified upstream. [WhateverXe compatibility](https://github.com/b00t0x/WhateverXe#compatibility) |
| Intel I225-LM Ethernet | AppleIGC matches `8086:15F2` revision 03. Windows negotiated 2.5 Gbps. Test auto-negotiation and DHCP on the same cable and switch port. [AppleIGC](https://github.com/SongXiaoXi/AppleIGC) |
| Audio | Windows detected USB audio on internal port 11. Check USB and Radeon display audio in Sound settings. Tahoe removed AppleHDA, which the previous analog audio setup required. |
| Sleep and sensors | Windows exposes S3 on the i7. The previous i9 EFI panicked on wake. Test sleep after a successful cold boot and retain any panic report. VirtualSMC sensor coverage needs a hardware check. |

## USB ports

Try a USB 3 installer in the socket used by the Logitech receiver on the inspected i7. BIOS 0075 pairs its USB 2 lane (7) with SuperSpeed lane 22. The second enabled external pair is 5/20. A USB 2 hub can help when using another socket.

The main controller maps USB 2 ports **1, 3 and 5–13** and SuperSpeed ports **17, 18, 20 and 22**. Windows identified the audio hub on 11, AX210 Bluetooth on 12, USB serial on 13, the SuperSpeed hub on 17 and the card reader on 18. The separate Thunderbolt USB controller maps ports 3 and 4. Physical socket assignments on the i9, card-reader operation in Tahoe and Thunderbolt hot-plug remain unverified.

## Stock Intel AX210 Wi-Fi

The i7’s AX210 (`8086:2725`) matches the native Wi-Fi driver in laobamac’s AirportItlwm 2.4.0-alpha. Use the wired EFI for the first install. To test Wi-Fi afterward, run this from the repository root with Python 3 and internet access:

```sh
python3 scripts/prepare-ax210.py local-install/EFI local-install/ax210/EFI
```

On a fresh clone, supply your personalized EFI as the first path. The script downloads build `7204c69`, checks its SHA-256, copies your EFI to a new directory and enables the driver for Darwin 25.6.0–25.99.99. This conservative cutoff avoids earlier Tahoe builds with reported Wi-Fi driver loading failures. Keep the wired EFI available and test the new copy from USB. [Driver release](https://github.com/laobamac/itlwm/releases/tag/v2.4.0-alpha) · [Early Tahoe issue](https://github.com/laobamac/itlwm/issues/47)

After booting, open **System Settings → Wi-Fi**, join a WPA2-Personal network and verify DHCP and connectivity with Ethernet unplugged. The driver uses the native Wi-Fi menu. Wi-Fi 6 is opt-in upstream; WPA3-only networks, mandatory PMF and AirDrop are unsupported by this build. AX210 Bluetooth uses a separate USB interface on port 12 and requires its own driver stack. Bluetooth and installer Wi-Fi remain unverified. [Driver capabilities](https://github.com/laobamac/itlwm/blob/7204c69/README.md)
