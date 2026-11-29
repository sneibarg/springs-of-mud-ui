from __future__ import annotations


def expand_tabs(text: str, tab_size: int = 4) -> str:
    if "\t" not in text:
        return text

    parts: list[str] = []
    column = 0

    for ch in text:
        if ch == "\t":
            spaces = tab_size - (column % tab_size)
            parts.append(" " * spaces)
            column += spaces
            continue

        parts.append(ch)
        column += 1

    return "".join(parts)


def split_terminal_lines(text: str) -> list[str]:
    if text == "":
        return [""]

    lines: list[str] = []
    current: list[str] = []
    i = 0

    while i < len(text):
        ch = text[i]

        if ch == "\r":
            lines.append("".join(current))
            current.clear()
            if i + 1 < len(text) and text[i + 1] == "\n":
                i += 1
        elif ch == "\n":
            lines.append("".join(current))
            current.clear()
        else:
            current.append(ch)

        i += 1

    if current or not lines:
        lines.append("".join(current))

    return lines


def wrap_visual_line(text: str, max_columns: int, tab_size: int = 4) -> list[str]:
    if max_columns <= 0:
        return [text]
    if text == "":
        return [""]

    lines: list[str] = []
    current: list[str] = []
    column = 0

    for ch in text:
        width = _char_width(ch, column, tab_size)

        if current and column + width > max_columns:
            lines.append("".join(current))
            current = [ch]
            column = _char_width(ch, 0, tab_size)
            continue

        current.append(ch)
        column += width

    if current or not lines:
        lines.append("".join(current))

    return lines


def _char_width(ch: str, column: int, tab_size: int) -> int:
    if ch == "\t":
        return tab_size - (column % tab_size)
    return 1
