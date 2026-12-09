from struct import pack

import pytest

from notes.windows.raw_packets import describe_payload


@pytest.mark.parametrize(
    ("flags", "state", "scan"),
    [(0, "DOWN", "38"), (1, "UP", "38"), (2, "DOWN", "E0:38"), (5, "UP", "E1:38")],
)
def test_keyboard_scancode_prefix_and_release(
    flags: int, state: str, scan: str,
) -> None:
    data = pack("<HHHHII", 0x38, flags, 0, 0x12, 0, 0)
    assert describe_payload(1, data, "fixture") == (
        f"KEYBOARD | {state:4} | Scan={scan} | VK=0x12 | Device=fixture"
    )


def test_hid_multiple_reports_and_truncation() -> None:
    header = pack("<II", 2, 2)
    assert describe_payload(2, header + b"\x01\x02\x03\x04", "fixture") == (
        "HID | Size=2 | Count=2 | Data=01 02 / 03 04 | Device=fixture"
    )
    assert "Truncated=3/4 bytes" in describe_payload(
        2, header + b"\x01\x02\x03", "fixture",
    )


@pytest.mark.parametrize(("device_type", "label"), [(1, "Keyboard"), (2, "HID")])
def test_short_payloads_fail_cleanly(device_type: int, label: str) -> None:
    with pytest.raises(ValueError, match=f"{label} input packet is incomplete"):
        describe_payload(device_type, b"\x00", "fixture")

def test_keyboard_overrun_is_not_a_key_event() -> None:
    data = pack("<HHHHII", 0xFF, 0, 0, 0, 0, 0)
    assert describe_payload(1, data, "fixture") == (
        "KEYBOARD | OVERRUN | Device=fixture"
    )
