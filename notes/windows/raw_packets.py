"""Format Raw Input payloads without loading Win32 or accessing a device."""

from struct import Struct
from typing import Final

RIM_TYPEKEYBOARD: Final = 1
RIM_TYPEHID: Final = 2
RI_KEY_BREAK: Final = 0x01
RI_KEY_E0: Final = 0x02
RI_KEY_E1: Final = 0x04
KEYBOARD_OVERRUN_MAKE_CODE: Final = 0xFF

# RAWKEYBOARD has four USHORTs followed by two UINTs. RAWHID starts with
# two DWORDs followed by the opaque reports.
_KEYBOARD: Final = Struct("<HHHHII")
_HID_HEADER: Final = Struct("<II")


def describe_payload(device_type: int, payload: bytes, device: str) -> str:
    """Describe a packet whose pointer-sized RAWINPUTHEADER was already read."""
    if device_type == RIM_TYPEKEYBOARD:
        if len(payload) < _KEYBOARD.size:
            raise ValueError("Keyboard input packet is incomplete.")
        scan, flags, _, virtual_key, _, _ = _KEYBOARD.unpack_from(payload)
        if scan == KEYBOARD_OVERRUN_MAKE_CODE:
            return f"KEYBOARD | OVERRUN | Device={device}"
        state = "UP" if flags & RI_KEY_BREAK else "DOWN"
        prefix = "E1:" if flags & RI_KEY_E1 else "E0:" if flags & RI_KEY_E0 else ""
        return (
            f"KEYBOARD | {state:4} | Scan={prefix}{scan:02X} | "
            f"VK=0x{virtual_key:02X} | Device={device}"
        )

    if device_type == RIM_TYPEHID:
        if len(payload) < _HID_HEADER.size:
            raise ValueError("HID input packet is incomplete.")
        report_size, count = _HID_HEADER.unpack_from(payload)
        expected = report_size * count
        report_data = payload[_HID_HEADER.size:_HID_HEADER.size + expected]
        details = f"Size={report_size} | Count={count}"
        if report_size and count:
            chunks = (
                report_data[i:i + report_size]
                for i in range(0, len(report_data), report_size)
            )
            details += " | Data=" + " / ".join(
                chunk.hex(" ").upper() for chunk in chunks
            )
        if len(report_data) < expected:
            details += f" | Truncated={len(report_data)}/{expected} bytes"
        return f"HID | {details} | Device={device}"

    return f"OTHER | Type={device_type} | Device={device}"
