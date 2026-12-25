"""Strict, dependency-free TOML subset parser for Cargo manifests.

Python 3.10 does not ship ``tomllib``. Instead of a best-effort regular
expression scan, this module parses the TOML constructs used by the TiviRust
``Cargo.toml`` files (tables, array-of-tables headers, dotted keys, strings,
arrays, inline tables, booleans and integers) and fails closed with a clear
error on anything outside that subset (for example multiline strings or
floats). The SBOM tooling only trusts values it could parse deterministically.
"""

from __future__ import annotations

import re

_BARE_KEY_RE = re.compile(r"[A-Za-z0-9_-]+")
_ESCAPES = {
    "b": "\b",
    "t": "\t",
    "n": "\n",
    "f": "\f",
    "r": "\r",
    '"': '"',
    "\\": "\\",
}


class TomlSubsetError(ValueError):
    """Raised when a manifest uses TOML syntax outside the supported subset."""


class _Parser:
    def __init__(self, text: str, source: str) -> None:
        self.text = text
        self.source = source
        self.pos = 0
        self.length = len(text)
        self.root: dict = {}
        self.current: dict = self.root
        self.defined_tables: set[tuple[str, ...]] = set()

    def error(self, message: str) -> TomlSubsetError:
        line = self.text.count("\n", 0, self.pos) + 1
        last_newline = self.text.rfind("\n", 0, self.pos)
        column = self.pos - last_newline
        return TomlSubsetError(f"{self.source}:{line}:{column}: {message}")

    def _skip_inline_ws(self) -> None:
        while self.pos < self.length and self.text[self.pos] in " \t":
            self.pos += 1

    def _skip_comment(self) -> None:
        if self.pos < self.length and self.text[self.pos] == "#":
            while self.pos < self.length and self.text[self.pos] not in "\r\n":
                self.pos += 1

    def _skip_ws_and_comments(self, *, newlines: bool = False) -> None:
        while self.pos < self.length:
            char = self.text[self.pos]
            if char in " \t" or (newlines and char in "\r\n"):
                self.pos += 1
            elif char == "#":
                self._skip_comment()
            else:
                return

    def _expect_line_end(self) -> None:
        self._skip_inline_ws()
        self._skip_comment()
        if self.pos >= self.length:
            return
        if self.text[self.pos] in "\r\n":
            return
        raise self.error(
            f"unexpected character {self.text[self.pos]!r} after value or table header"
        )

    def _parse_key_segment(self) -> str:
        if self.pos >= self.length:
            raise self.error("expected a key")
        char = self.text[self.pos]
        if char == '"':
            return self._parse_basic_string()
        if char == "'":
            return self._parse_literal_string()
        match = _BARE_KEY_RE.match(self.text, self.pos)
        if not match:
            raise self.error("expected a bare or quoted key")
        self.pos = match.end()
        return match.group(0)

    def _parse_key_path(self) -> list[str]:
        parts: list[str] = []
        while True:
            self._skip_inline_ws()
            parts.append(self._parse_key_segment())
            self._skip_inline_ws()
            if self.pos < self.length and self.text[self.pos] == ".":
                self.pos += 1
                continue
            return parts

    def _parse_basic_string(self) -> str:
        if self.text.startswith('"""', self.pos):
            raise self.error("multiline basic strings are not supported")
        self.pos += 1
        output: list[str] = []
        while self.pos < self.length:
            char = self.text[self.pos]
            if char == '"':
                self.pos += 1
                return "".join(output)
            if char in "\r\n":
                raise self.error("newline in single-line basic string")
            if char == "\\":
                self.pos += 1
                if self.pos >= self.length:
                    raise self.error("unterminated escape sequence")
                escape = self.text[self.pos]
                self.pos += 1
                if escape in _ESCAPES:
                    output.append(_ESCAPES[escape])
                elif escape in ("u", "U"):
                    digits = 4 if escape == "u" else 8
                    hex_text = self.text[self.pos : self.pos + digits]
                    if len(hex_text) != digits or not re.fullmatch(
                        r"[0-9A-Fa-f]+", hex_text
                    ):
                        raise self.error("invalid unicode escape in string")
                    try:
                        output.append(chr(int(hex_text, 16)))
                    except ValueError as exc:
                        raise self.error(
                            "invalid unicode code point in string"
                        ) from exc
                    self.pos += digits
                else:
                    raise self.error(f"unsupported escape sequence \\{escape}")
            else:
                if ord(char) < 0x20 and char != "\t":
                    raise self.error("control character in string")
                output.append(char)
                self.pos += 1
        raise self.error("unterminated basic string")

    def _parse_literal_string(self) -> str:
        if self.text.startswith("'''", self.pos):
            raise self.error("multiline literal strings are not supported")
        self.pos += 1
        start = self.pos
        while self.pos < self.length:
            char = self.text[self.pos]
            if char == "'":
                value = self.text[start : self.pos]
                self.pos += 1
                return value
            if char in "\r\n":
                raise self.error("newline in single-line literal string")
            self.pos += 1
        raise self.error("unterminated literal string")

    def _parse_array(self) -> list:
        self.pos += 1
        items: list = []
        while True:
            self._skip_ws_and_comments(newlines=True)
            if self.pos >= self.length:
                raise self.error("unterminated array")
            if self.text[self.pos] == "]":
                self.pos += 1
                return items
            items.append(self._parse_value())
            self._skip_ws_and_comments(newlines=True)
            if self.pos >= self.length:
                raise self.error("unterminated array")
            if self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.text[self.pos] == "]":
                self.pos += 1
                return items
            raise self.error(
                f"expected ',' or ']' in array, found {self.text[self.pos]!r}"
            )

    def _parse_inline_table(self) -> dict:
        self.pos += 1
        result: dict = {}
        while True:
            self._skip_ws_and_comments(newlines=True)
            if self.pos >= self.length:
                raise self.error("unterminated inline table")
            if self.text[self.pos] == "}":
                self.pos += 1
                return result
            path = self._parse_key_path()
            self._skip_inline_ws()
            if self.pos >= self.length or self.text[self.pos] != "=":
                raise self.error("expected '=' in inline table")
            self.pos += 1
            value = self._parse_value()
            self._assign_dotted(result, path, value)
            self._skip_ws_and_comments(newlines=True)
            if self.pos >= self.length:
                raise self.error("unterminated inline table")
            if self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.text[self.pos] == "}":
                self.pos += 1
                return result
            raise self.error(
                f"expected ',' or '}}' in inline table, found {self.text[self.pos]!r}"
            )

    def _parse_value(self) -> object:
        self._skip_inline_ws()
        if self.pos >= self.length:
            raise self.error("expected a value")
        char = self.text[self.pos]
        if char == '"':
            return self._parse_basic_string()
        if char == "'":
            return self._parse_literal_string()
        if char == "[":
            return self._parse_array()
        if char == "{":
            return self._parse_inline_table()
        boolean = re.match(
            r"(true|false)(?![A-Za-z0-9_-])", self.text[self.pos :]
        )
        if boolean:
            self.pos += boolean.end()
            return boolean.group(1) == "true"
        number = re.match(r"[+-]?[0-9][0-9_]*", self.text[self.pos :])
        if number:
            end = self.pos + number.end()
            if end < self.length and self.text[end] in ".:eE":
                raise self.error("floating-point values are not supported")
            token = number.group(0).replace("_", "")
            self.pos = end
            return int(token)
        raise self.error(
            f"unsupported value starting with {self.text[self.pos]!r}"
        )

    def _assign_dotted(self, table: dict, path: list[str], value: object) -> None:
        node = table
        for part in path[:-1]:
            if part not in node:
                node[part] = {}
            elif not isinstance(node[part], dict):
                raise self.error(
                    f"key {part!r} is already defined as a non-table value"
                )
            node = node[part]
        last = path[-1]
        if last in node:
            raise self.error(f"duplicate key {last!r}")
        node[last] = value

    def _parse_key_value(self, table: dict) -> None:
        path = self._parse_key_path()
        self._skip_inline_ws()
        if self.pos >= self.length or self.text[self.pos] != "=":
            raise self.error("expected '=' after key")
        self.pos += 1
        value = self._parse_value()
        self._assign_dotted(table, path, value)

    def _parse_table_header(self) -> None:
        is_array = self.text.startswith("[[", self.pos)
        self.pos += 2 if is_array else 1
        path = self._parse_key_path()
        self._skip_inline_ws()
        closing = "]]" if is_array else "]"
        if not self.text.startswith(closing, self.pos):
            raise self.error(f"expected {closing!r} to close table header")
        self.pos += len(closing)
        self._expect_line_end()
        if is_array:
            node = self.root
            for part in path[:-1]:
                if part not in node:
                    node[part] = {}
                elif not isinstance(node[part], dict):
                    raise self.error(
                        f"key {part!r} is already defined as a non-table value"
                    )
                node = node[part]
            last = path[-1]
            if last not in node:
                node[last] = []
            elif not isinstance(node[last], list):
                raise self.error(
                    f"key {last!r} is already defined as a non-array table"
                )
            entry: dict = {}
            node[last].append(entry)
            self.current = entry
            return
        key = tuple(path)
        if key in self.defined_tables:
            raise self.error(
                f"table [{'.'.join(path)}] is defined more than once"
            )
        self.defined_tables.add(key)
        node = self.root
        for part in path:
            if part not in node:
                node[part] = {}
            elif not isinstance(node[part], dict):
                raise self.error(
                    f"key {part!r} is already defined as a non-table value"
                )
            node = node[part]
        self.current = node

    def parse(self) -> dict:
        while True:
            self._skip_ws_and_comments(newlines=True)
            if self.pos >= self.length:
                return self.root
            if self.text[self.pos] == "[":
                self._parse_table_header()
            else:
                self._parse_key_value(self.current)
                self._expect_line_end()


def parse_toml_subset(text: str, source: str) -> dict:
    """Parse a Cargo manifest subset of TOML into nested dicts/lists.

    ``source`` is only used in error messages (for example ``Cargo.toml`` or
    ``crates/tivirust-core/Cargo.toml``).
    """
    return _Parser(text, source).parse()
