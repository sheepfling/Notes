import pytest

from notes.windows.app_commands import describe_app_command


@pytest.mark.parametrize(
    ("source_bits", "source"),
    [(0x0000, "KEY"), (0x1000, "OEM"), (0x8000, "MOUSE"), (0x2000, "0x2000")],
)
def test_source_is_from_high_word(source_bits: int, source: str) -> None:
    # A conflicting low-word nibble must not affect the source.
    lparam = ((source_bits | 14) << 16) | 0x1008
    if lparam & 0x80000000:
        lparam -= 1 << 32
    assert describe_app_command(lparam) == (
        f"APP COMMAND | Code=14 (MEDIA_PLAY_PAUSE) | Source={source}"
    )


@pytest.mark.parametrize(
    ("command", "name"),
    [(46, "MEDIA_PLAY"), (47, "MEDIA_PAUSE"), (49, "MEDIA_FAST_FORWARD"),
     (50, "MEDIA_REWIND"), (53, "DELETE"), (54, "DWM_FLIP3D"), (0x0FFF, "UNKNOWN")],
)
def test_media_and_unrecognized_command_names(command: int, name: str) -> None:
    assert describe_app_command(command << 16) == (
        f"APP COMMAND | Code={command} ({name}) | Source=KEY"
    )
