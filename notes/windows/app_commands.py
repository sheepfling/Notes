"""Format Win32 application commands without loading any Windows APIs."""

from typing import Final

# Reference: Microsoft WM_APPCOMMAND and GET_DEVICE_LPARAM documentation.
APPCOMMAND_NAMES: Final = {
    1: "BROWSER_BACKWARD",
    2: "BROWSER_FORWARD",
    3: "BROWSER_REFRESH",
    4: "BROWSER_STOP",
    5: "BROWSER_SEARCH",
    6: "BROWSER_FAVORITES",
    7: "BROWSER_HOME",
    8: "VOLUME_MUTE",
    9: "VOLUME_DOWN",
    10: "VOLUME_UP",
    11: "MEDIA_NEXTTRACK",
    12: "MEDIA_PREVIOUSTRACK",
    13: "MEDIA_STOP",
    14: "MEDIA_PLAY_PAUSE",
    15: "LAUNCH_MAIL",
    16: "LAUNCH_MEDIA_SELECT",
    17: "LAUNCH_APP1",
    18: "LAUNCH_APP2",
    19: "BASS_DOWN",
    20: "BASS_BOOST",
    21: "BASS_UP",
    22: "TREBLE_DOWN",
    23: "TREBLE_UP",
    24: "MICROPHONE_VOLUME_MUTE",
    25: "MICROPHONE_VOLUME_DOWN",
    26: "MICROPHONE_VOLUME_UP",
    27: "HELP",
    28: "FIND",
    29: "NEW",
    30: "OPEN",
    31: "CLOSE",
    32: "SAVE",
    33: "PRINT",
    34: "UNDO",
    35: "REDO",
    36: "COPY",
    37: "CUT",
    38: "PASTE",
    39: "REPLY_TO_MAIL",
    40: "FORWARD_MAIL",
    41: "SEND_MAIL",
    42: "SPELL_CHECK",
    43: "DICTATE_OR_COMMAND_CONTROL_TOGGLE",
    44: "MIC_ON_OFF_TOGGLE",
    45: "CORRECTION_LIST",
    46: "MEDIA_PLAY",
    47: "MEDIA_PAUSE",
    48: "MEDIA_RECORD",
    49: "MEDIA_FAST_FORWARD",
    50: "MEDIA_REWIND",
    51: "MEDIA_CHANNEL_UP",
    52: "MEDIA_CHANNEL_DOWN",
    53: "DELETE",
    54: "DWM_FLIP3D",
}


def describe_app_command(lparam: int) -> str:
    """Decode the command and source from the Win32 LPARAM high word."""
    high_word = (lparam >> 16) & 0xFFFF
    command = high_word & 0x0FFF
    source_code = high_word & 0xF000
    source = {0x0000: "KEY", 0x1000: "OEM", 0x8000: "MOUSE"}.get(
        source_code, f"0x{source_code:04X}",
    )
    name = APPCOMMAND_NAMES.get(command, "UNKNOWN")
    return f"APP COMMAND | Code={command} ({name}) | Source={source}"
