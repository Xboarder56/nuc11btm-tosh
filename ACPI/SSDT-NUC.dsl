DefinitionBlock ("", "SSDT", 2, "NUC11", "BTM", 1)
{
    External (STAS, FieldUnitObj)
    External (_SB.PR00, ProcessorObj)
    External (_SB.PC00.LPCB, DeviceObj)

    If (_OSI ("Darwin"))
    {
        // BIOS 0075 uses STAS to select either AWAC or the legacy RTC.
        // \_SB._INI runs before device _STA evaluation; a root \_INI is
        // an ACPICA extension that macOS is not guaranteed to execute.
        // The firmware tables define no \_SB._INI of their own.
        Method (\_SB._INI, 0, NotSerialized)
        {
            If (CondRefOf (\STAS))
            {
                \STAS = One
            }
        }

        Scope (\_SB.PR00)
        {
            Method (_DSM, 4, NotSerialized)
            {
                If (Arg2 == Zero)
                {
                    Return (Buffer () { 0x03 })
                }
                Return (Package () { "plugin-type", One })
            }
        }

        // Keep the native H_EC and its firmware methods intact.
        Device (\_SB.PC00.LPCB.EC)
        {
            Name (_HID, "ACID0001")
        }

        Device (\_SB.USBX)
        {
            Name (_ADR, Zero)
            Method (_DSM, 4, NotSerialized)
            {
                If (Arg2 == Zero)
                {
                    Return (Buffer () { 0x03 })
                }
                Return (Package ()
                {
                    "kUSBSleepPowerSupply",      0x13EC,
                    "kUSBSleepPortCurrentLimit", 0x0834,
                    "kUSBWakePowerSupply",       0x13EC,
                    "kUSBWakePortCurrentLimit",  0x0834
                })
            }
        }
    }
}
