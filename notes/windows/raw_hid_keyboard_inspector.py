#!/usr/bin/env python3
"""Show foreground keyboard, HID, and application-command input on Windows."""

from __future__ import annotations

import ctypes as ct
import struct
import sys
from ctypes import wintypes as wt
from typing import Final


if sys.platform != "win32":
    raise SystemExit("Raw HID Keyboard Inspector requires Windows.")
if sys.version_info < (3, 12):
    raise SystemExit("Raw HID Keyboard Inspector requires Python 3.12 or newer.")


WM_INPUT: Final = 0x00FF
WM_APPCOMMAND: Final = 0x0319
WM_INPUT_DEVICE_CHANGE: Final = 0x00FE
WM_DESTROY: Final = 0x0002

RID_INPUT: Final = 0x10000003
RIDI_DEVICENAME: Final = 0x20000007
UINT_ERROR: Final = 0xFFFFFFFF

RIM_TYPEKEYBOARD: Final = 1
RIM_TYPEHID: Final = 2

RI_KEY_BREAK: Final = 0x0001
RI_KEY_E0: Final = 0x0002
RI_KEY_E1: Final = 0x0004

RIDEV_DEVNOTIFY: Final = 0x00002000
GIDC_ARRIVAL: Final = 1
GIDC_REMOVAL: Final = 2

WS_OVERLAPPEDWINDOW: Final = 0x00CF0000
SW_SHOW: Final = 5
COLOR_WINDOW: Final = 5

APPCOMMAND_NAMES: Final = {
    1: "BROWSER_BACK",
    2: "BROWSER_FORWARD",
    3: "BROWSER_REFRESH",
    4: "BROWSER_STOP",
    5: "BROWSER_SEARCH",
    6: "BROWSER_FAVORITES",
    7: "BROWSER_HOME",
    8: "VOLUME_MUTE",
    9: "VOLUME_DOWN",
    10: "VOLUME_UP",
    11: "MEDIA_NEXT_TRACK",
    12: "MEDIA_PREV_TRACK",
    13: "MEDIA_STOP",
    14: "MEDIA_PLAY_PAUSE",
    15: "LAUNCH_MAIL",
    16: "LAUNCH_MEDIA_SELECT",
    17: "LAUNCH_APP1",
    18: "LAUNCH_APP2",
}

HANDLE = ct.c_void_p
HWND = ct.c_void_p
WPARAM = ct.c_size_t
LPARAM = ct.c_ssize_t
LRESULT = ct.c_ssize_t
WNDPROC = ct.WINFUNCTYPE(LRESULT, HWND, wt.UINT, WPARAM, LPARAM)

user32 = ct.WinDLL("user32", use_last_error=True)
kernel32 = ct.WinDLL("kernel32", use_last_error=True)


class RawInputDevice(ct.Structure):
    _fields_ = [
        ("usage_page", wt.USHORT),
        ("usage", wt.USHORT),
        ("flags", wt.DWORD),
        ("target", HWND),
    ]


class RawInputHeader(ct.Structure):
    _fields_ = [
        ("device_type", wt.DWORD),
        ("size", wt.DWORD),
        ("device", HANDLE),
        ("wparam", WPARAM),
    ]


class RawKeyboard(ct.Structure):
    _fields_ = [
        ("make_code", wt.USHORT),
        ("flags", wt.USHORT),
        ("reserved", wt.USHORT),
        ("virtual_key", wt.USHORT),
        ("message", wt.UINT),
        ("extra_information", wt.UINT),
    ]


class Point(ct.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


class Message(ct.Structure):
    _fields_ = [
        ("hwnd", HWND),
        ("message", wt.UINT),
        ("wparam", WPARAM),
        ("lparam", LPARAM),
        ("time", wt.DWORD),
        ("point", Point),
        ("private", wt.DWORD),
    ]


class WindowClass(ct.Structure):
    _fields_ = [
        ("style", wt.UINT),
        ("window_proc", WNDPROC),
        ("class_extra", ct.c_int),
        ("window_extra", ct.c_int),
        ("instance", HANDLE),
        ("icon", HANDLE),
        ("cursor", HANDLE),
        ("background", HANDLE),
        ("menu_name", wt.LPCWSTR),
        ("class_name", wt.LPCWSTR),
    ]


user32.RegisterRawInputDevices.argtypes = [
    ct.POINTER(RawInputDevice),
    wt.UINT,
    wt.UINT,
]
user32.RegisterRawInputDevices.restype = wt.BOOL

user32.GetRawInputData.argtypes = [
    HANDLE,
    wt.UINT,
    ct.c_void_p,
    ct.POINTER(wt.UINT),
    wt.UINT,
]
user32.GetRawInputData.restype = wt.UINT

user32.GetRawInputDeviceInfoW.argtypes = [
    HANDLE,
    wt.UINT,
    ct.c_void_p,
    ct.POINTER(wt.UINT),
]
user32.GetRawInputDeviceInfoW.restype = wt.UINT

kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = HANDLE
user32.RegisterClassW.argtypes = [ct.POINTER(WindowClass)]
user32.RegisterClassW.restype = wt.ATOM
user32.CreateWindowExW.argtypes = [
    wt.DWORD,
    wt.LPCWSTR,
    wt.LPCWSTR,
    wt.DWORD,
    ct.c_int,
    ct.c_int,
    ct.c_int,
    ct.c_int,
    HWND,
    HANDLE,
    HANDLE,
    ct.c_void_p,
]
user32.CreateWindowExW.restype = HWND
user32.DefWindowProcW.argtypes = [HWND, wt.UINT, WPARAM, LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.SetWindowTextW.argtypes = [HWND, wt.LPCWSTR]
user32.SetWindowTextW.restype = wt.BOOL
user32.ShowWindow.argtypes = [HWND, ct.c_int]
user32.ShowWindow.restype = wt.BOOL
user32.UpdateWindow.argtypes = [HWND]
user32.UpdateWindow.restype = wt.BOOL
user32.GetMessageW.argtypes = [ct.POINTER(Message), HWND, wt.UINT, wt.UINT]
user32.GetMessageW.restype = ct.c_int
user32.TranslateMessage.argtypes = [ct.POINTER(Message)]
user32.TranslateMessage.restype = wt.BOOL
user32.DispatchMessageW.argtypes = [ct.POINTER(Message)]
user32.DispatchMessageW.restype = LRESULT
user32.PostQuitMessage.argtypes = [ct.c_int]
user32.DestroyWindow.argtypes = [HWND]
user32.DestroyWindow.restype = wt.BOOL


_device_names: dict[int, str] = {}


def _pointer_value(value: int | None) -> int:
    """Return a pointer-sized unsigned value from an LPARAM or handle."""
    return int(value or 0) & ((1 << (ct.sizeof(ct.c_void_p) * 8)) - 1)


def _device_label(device: int | None) -> str:
    value = _pointer_value(device)
    if not value:
        return "0x0 (unknown device)"

    name = _device_names.get(value)
    if name is None:
        size = wt.UINT()
        handle = HANDLE(value)
        result = user32.GetRawInputDeviceInfoW(
            handle, RIDI_DEVICENAME, None, ct.byref(size)
        )
        if result != UINT_ERROR and size.value:
            buffer = ct.create_unicode_buffer(size.value)
            result = user32.GetRawInputDeviceInfoW(
                handle,
                RIDI_DEVICENAME,
                ct.cast(buffer, ct.c_void_p),
                ct.byref(size),
            )
            if result != UINT_ERROR:
                name = buffer.value
        if not name:
            name = "device name unavailable"
        _device_names[value] = name

    return f"0x{value:X} ({name})"


def register_devices(hwnd: int) -> None:
    # Generic Desktop/Keyboard, Consumer/Consumer Control, and
    # Generic Desktop/System Control top-level collections.
    devices = (RawInputDevice * 3)(
        RawInputDevice(0x01, 0x06, RIDEV_DEVNOTIFY, hwnd),
        RawInputDevice(0x0C, 0x01, RIDEV_DEVNOTIFY, hwnd),
        RawInputDevice(0x01, 0x80, RIDEV_DEVNOTIFY, hwnd),
    )
    if not user32.RegisterRawInputDevices(
        devices, len(devices), ct.sizeof(RawInputDevice)
    ):
        raise ct.WinError(ct.get_last_error())


def read_raw_input(raw_handle: int) -> str:
    size = wt.UINT()
    header_size = ct.sizeof(RawInputHeader)
    handle = HANDLE(_pointer_value(raw_handle))

    result = user32.GetRawInputData(
        handle, RID_INPUT, None, ct.byref(size), header_size
    )
    if result == UINT_ERROR:
        raise ct.WinError(ct.get_last_error())
    if size.value < header_size:
        raise ValueError(f"Raw input packet is too small ({size.value} bytes).")

    buffer = ct.create_string_buffer(size.value)
    result = user32.GetRawInputData(
        handle, RID_INPUT, buffer, ct.byref(size), header_size
    )
    if result == UINT_ERROR:
        raise ct.WinError(ct.get_last_error())
    if result < header_size:
        raise ValueError(f"Raw input packet is incomplete ({result} bytes).")

    packet = buffer.raw[:result]
    header = RawInputHeader.from_buffer_copy(packet)
    device = _device_label(header.device)
    payload = packet[header_size:]

    if header.device_type == RIM_TYPEKEYBOARD:
        if len(payload) < ct.sizeof(RawKeyboard):
            raise ValueError("Keyboard input packet is incomplete.")
        key = RawKeyboard.from_buffer_copy(payload)
        state = "UP" if key.flags & RI_KEY_BREAK else "DOWN"
        if key.flags & RI_KEY_E1:
            prefix = "E1:"
        elif key.flags & RI_KEY_E0:
            prefix = "E0:"
        else:
            prefix = ""
        return (
            f"KEYBOARD | {state:4} | Scan={prefix}{key.make_code:02X} | "
            f"VK=0x{key.virtual_key:02X} | Device={device}"
        )

    if header.device_type == RIM_TYPEHID:
        if len(payload) < 8:
            raise ValueError("HID input packet is incomplete.")
        report_size, count = struct.unpack_from("<II", payload)
        expected = report_size * count
        report_data = payload[8 : 8 + expected]
        details = f"Size={report_size} | Count={count}"
        if report_size and count:
            chunks = [
                report_data[i : i + report_size]
                for i in range(0, len(report_data), report_size)
            ]
            details += " | Data=" + " / ".join(
                chunk.hex(" ").upper() for chunk in chunks
            )
        if len(report_data) < expected:
            details += f" | Truncated={len(report_data)}/{expected} bytes"
        return f"HID | {details} | Device={device}"

    return f"OTHER | Type={header.device_type} | Device={device}"


@WNDPROC
def window_proc(hwnd: int, message: int, wparam: int, lparam: int) -> int:
    if message == WM_INPUT:
        try:
            event = read_raw_input(lparam)
            print(event, flush=True)
            # Keep the caption readable when a device path is very long.
            user32.SetWindowTextW(hwnd, event[:180])
        except Exception as exc:
            print(f"ERROR reading input: {exc}", flush=True)
        # Required by Windows for foreground WM_INPUT cleanup.
        return user32.DefWindowProcW(hwnd, message, wparam, lparam)

    if message == WM_INPUT_DEVICE_CHANGE:
        device = _pointer_value(lparam)
        _device_names.pop(device, None)
        if wparam == GIDC_ARRIVAL:
            print(f"DEVICE | ARRIVAL | Handle=0x{device:X}", flush=True)
        elif wparam == GIDC_REMOVAL:
            print(f"DEVICE | REMOVAL | Handle=0x{device:X}", flush=True)
        return 0

    if message == WM_APPCOMMAND:
        packed = _pointer_value(lparam)
        command = (packed >> 16) & 0x0FFF
        source_code = packed & 0xF000
        source = {0x0000: "MOUSE", 0x1000: "OEM", 0x8000: "KEY"}.get(
            source_code, f"0x{source_code:04X}"
        )
        name = APPCOMMAND_NAMES.get(command, "UNKNOWN")
        print(
            f"APP COMMAND | Code={command} ({name}) | Source={source}",
            flush=True,
        )
        return 1

    if message == WM_DESTROY:
        user32.PostQuitMessage(0)
        return 0

    return user32.DefWindowProcW(hwnd, message, wparam, lparam)


def main() -> None:
    instance = kernel32.GetModuleHandleW(None)
    class_name = "RawHIDKeyboardInspectorWindow"
    window_class = WindowClass(
        style=0,
        window_proc=window_proc,
        class_extra=0,
        window_extra=0,
        instance=instance,
        icon=None,
        cursor=None,
        background=HANDLE(COLOR_WINDOW + 1),
        menu_name=None,
        class_name=class_name,
    )

    if not user32.RegisterClassW(ct.byref(window_class)):
        raise ct.WinError(ct.get_last_error())

    hwnd = user32.CreateWindowExW(
        0,
        class_name,
        "Raw HID Keyboard Inspector - focus this window and press keys",
        WS_OVERLAPPEDWINDOW,
        100,
        100,
        900,
        220,
        None,
        None,
        instance,
        None,
    )
    if not hwnd:
        raise ct.WinError(ct.get_last_error())

    try:
        register_devices(hwnd)
    except Exception:
        user32.DestroyWindow(hwnd)
        raise

    user32.ShowWindow(hwnd, SW_SHOW)
    user32.UpdateWindow(hwnd)

    print("Raw HID Keyboard Inspector", flush=True)
    print("Focus the inspector window and press keys.", flush=True)
    print("Input is foreground-only; close the window to exit.", flush=True)
    print("Device names are queried from Windows; no input is written to a file.", flush=True)
    print("-" * 90, flush=True)

    message = Message()
    while True:
        status = user32.GetMessageW(ct.byref(message), None, 0, 0)
        if status == 0:
            break
        if status == -1:
            raise ct.WinError(ct.get_last_error())
        user32.TranslateMessage(ct.byref(message))
        user32.DispatchMessageW(ct.byref(message))


if __name__ == "__main__":
    try:
        main()
    except OSError as exc:
        print(f"Windows API error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
