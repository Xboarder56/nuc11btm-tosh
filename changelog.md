# Changelog

## 2026-11-28 — Tahoe installer for NUC 11 Extreme

- Migrated the Monterey EFI from OpenCore 0.8.5 to 1.0.8 RELEASE, including the bootloader, UEFI tools, drivers, picker resources and config schema. Removed the duplicate HFS driver. [OpenCore release](https://github.com/acidanthera/OpenCorePkg/releases/tag/1.0.8) · [Picker resources](https://github.com/acidanthera/OcBinaryData/tree/640e7e9240938f2529e725351e1e1150dc3569db)
- Kept the MacPro7,1 identity model, Comet Lake CPUID emulation and RX 6800 graphics settings. Removed the forced i9 CPU label and replaced shared identifiers with placeholders. Personalized copies belong under the ignored `local-install/` directory.
- Rebuilt the board SSDT against the i7 BIOS 0075 firmware tables. The macOS override selects the legacy RTC, supplies EC and USBX devices and sets the PR00 CPU plugin type. Removed invalid HPET writes, a missing Radeon device path and cosmetic device overrides. [Editable SSDT](ACPI/SSDT-NUC.dsl)
- Corrected the main controller’s 19-entry USB map to 15 ports using Windows discovery and firmware pairing. Restored the internal SuperSpeed hub and card-reader lanes.
- Replaced FakeSMC and its sensor plugins with VirtualSMC 1.3.8. Added AppleIGC v1.9 for I225-LM Ethernet. Updated Lilu to 1.7.2, WhateverGreen to 1.7.1, RestrictEvents to 1.1.6, CpuTscSync to 1.1.2, NVMeFix to 1.1.3 and USBToolBox to 1.2.0.
- Removed the Monterey wireless, Bluetooth and analog-audio stack from the default installer. Enabled verbose boot and configured Tahoe updates with `SecureBootModel=Disabled` and `revpatch=sbvmm`. SIP remains enabled and DMG loading requires a signature.
- Added an optional AX210 Wi-Fi build using a pinned, checksum-verified Tahoe driver. The helper preserves the source EFI and its machine identity.

OpenCore configuration and AML compilation were checked locally. The i7 ACPI simulation exercised RTC selection, CPU plugin properties, EC and USBX. Installation, peripheral operation and sleep/wake still need testing on the physical kits.
