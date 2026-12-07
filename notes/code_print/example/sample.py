"""Synthetic sample; no repository or customer data."""


def classify(label: str, count: int, floor: int = 10) -> str:
    if count >= floor and label != "unlabeled":
        return f"{label}: {count:03d} items are ready for review."
    return "Check the label and try again."


# A long line deliberately exercises continuity markers and easily confused characters.
EXAMPLE = 'O0 I1 l1 rn m 0x1f <= >= != == := [] {} () | & _ + - / quote: " punctuation stays where it belongs.'
