#!/usr/bin/env python3
from pathlib import Path
import sys

project = Path(sys.argv[1])
source = project / "app/src/main/java/com/musicplayer/app/HomePlayerScreen.kt"
text = source.read_text(encoding="utf-8")

def scan_balanced(source_text: str, start: int, opening: str, closing: str) -> int:
    depth = 0
    in_string = False
    escaped = False
    in_line_comment = False
    in_block_comment = False
    i = start
    while i < len(source_text):
        ch = source_text[i]
        nxt = source_text[i + 1] if i + 1 < len(source_text) else ""
        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
        elif in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                i += 1
        elif in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        else:
            if ch == "/" and nxt == "/":
                in_line_comment = True
                i += 1
            elif ch == "/" and nxt == "*":
                in_block_comment = True
                i += 1
            elif ch == '"':
                in_string = True
            elif ch == opening:
                depth += 1
            elif ch == closing:
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    raise SystemExit(f"Unbalanced Kotlin {opening}{closing} block")

def wrap_row_after(marker: str, source_text: str) -> str:
    marker_at = source_text.find(marker)
    if marker_at < 0:
        raise SystemExit(f"Expected layout marker not found: {marker}")
    row_at = source_text.find("Row(", marker_at)
    if row_at < 0:
        raise SystemExit(f"Row after marker not found: {marker}")

    paren_end = scan_balanced(source_text, row_at, "(", ")")
    end = paren_end
    while end < len(source_text) and source_text[end].isspace():
        end += 1
    # Compose Row supplies its content as a trailing lambda, outside the parentheses.
    if end < len(source_text) and source_text[end] == "{":
        end = scan_balanced(source_text, end, "{", "}")

    prefix = "CompositionLocalProvider(androidx.compose.ui.platform.LocalLayoutDirection provides androidx.compose.ui.unit.LayoutDirection.Ltr) {\n            "
    suffix = "\n        }"
    return source_text[:row_at] + prefix + source_text[row_at:end] + suffix + source_text[end:]

markers = [
    "// Header: corner controls, matching the supplied player reference.",
    "// Five playback actions, matching the supplied reference.",
    "// Secondary glass toolbar; keeps the existing queue, lyrics and options actions."
]
for marker in markers:
    text = wrap_row_after(marker, text)

# Preserve the original weighted spacer so the bottom toolbar remains anchored
# near the bottom edge instead of floating in the middle of the player.
old_artwork_limit = "                artworkSize.dp,"
if old_artwork_limit not in text:
    raise SystemExit("Expected album artwork size limit not found; refusing an uncertain resize.")
text = text.replace(old_artwork_limit, "                maxWidth * 0.82f,", 1)

source.write_text(text, encoding="utf-8")
print("Applied RTL row-direction and player spacing fixes.")
