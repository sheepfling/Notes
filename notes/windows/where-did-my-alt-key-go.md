# Where Did My Alt Key Go?

> Type: troubleshooting
> Status: current
> Updated: 2026-12-09
> Tags: windows, keyboard, raw-input, python

Left Alt stopped working. Before pulling a switch or resetting the keyboard, I
wanted to see whether Windows delivered the key to an independent app. A
foreground-only Python inspector can show that delivery. Silence only means the
inspector saw no matching event: a driver, profile, or remapper can suppress a
key before it reaches Raw Input.

## Three ways a button can show up

An ordinary key can arrive as a `RAWKEYBOARD` packet, with a make code, a
virtual-key code, and flags for press, release, and extended keys. On a typical
keyboard, Left Alt shows scan `38` while Right Alt shows `E0:38`. Look at the
prefix as well as the number. A media button may show up as a raw HID report, a
`WM_APPCOMMAND` such as `MEDIA_PLAY_PAUSE`, or both. The command describes what
Windows thinks the button means; it does not identify the physical keyboard.
[Raw Input overview][win1] · [Application command messages][win2]

## What the inspector listens for

The script uses the standard library’s `ctypes` to create a small Win32 window
and register three top-level collections: keyboard (`01:06`), consumer controls
(`0C:01`), and system controls (`01:80`). It asks for device arrival and removal
notifications. The inspector window needs focus to receive raw input; there’s no
background capture or log file. Events go to the terminal, and the last raw
event appears in the window title.

For `WM_INPUT`, the script asks `GetRawInputData` how much space it needs, reads
the packet, and checks its header before choosing a parser. `RAWHID` can carry
several reports in one packet: the two leading 32-bit values give the report
size and count. The inspector shows the report bytes rather than guessing which
bits mean which button. The window procedure forwards foreground `WM_INPUT` to
`DefWindowProcW` for cleanup, even if parsing fails. [WM_INPUT][win3] · [RAWHID
structure][win4]

## Try the test in this order

Run the [inspector module](raw_hid_keyboard_inspector.py) from the repository
root in a Windows terminal. It requires Python 3.12 or later and has no
third-party dependencies:

```powershell
py -3.12 -m notes.windows.raw_hid_keyboard_inspector
```

Substitute your installed version if it is newer, for example `py -3.13`.

1. Click the inspector window. Press and release a known-good key, then Left Alt
   and Right Alt separately. Compare the `DOWN` and `UP` lines and make sure
   they came from the keyboard you meant to test.

2. If Left Alt shows up here but its shortcut fails in one app, start with that
   app’s bindings or remapping software. A raw event confirms Windows saw an
   input; it doesn’t prove the shortcut was interpreted correctly.

3. If only Left Alt is silent, repeat over wired USB and, if possible, on
   another machine. If the failure persists, check the keyboard profile or
   onboard remapping before concluding it’s a switch or socket. For a
   hot-swappable board out of warranty, moving a known-good switch into that
   position helps separate the switch from the socket.

4. Try one media button. A `HID` line is useful even without a decoded button
   name. An `APP COMMAND` line tells you the translated action. Don’t count the
   two lines as two separate presses.

The module prints the command and forwards it to Windows for normal handling.
The command names and source masks follow [WM_APPCOMMAND][win2]. You can test
the decoder without a Windows device using `python -m pytest tests/windows`
after installing pytest.

## What counts as a useful result

“Right Alt produces down and up, Left Alt produces nothing, wired USB on two
computers” is a much better support report than “Alt is broken.” It narrows the
problem without claiming the inspector can diagnose a particular failed
component. Before sharing any output, strip device paths and omit unrelated
keystrokes; those paths can contain device identifiers. Close the window when
the test is done.

[win1]: https://learn.microsoft.com/en-us/windows/win32/inputdev/about-raw-input
[win2]: https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-appcommand
[win3]: https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-input
[win4]: https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-rawhid
