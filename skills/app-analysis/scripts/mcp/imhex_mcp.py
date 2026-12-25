#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["fastmcp>=4"]
# ///
"""MCP server for ImHex: headless pattern parsing (`ImHex --pl`) and hex dumps.

ImHex's own MCP server (1.39 nightly) takes a single client and can crash the GUI when
files are switched quickly, so this does not use it. Files are only read, never changed.
"""
import json, os, subprocess, tempfile
from pathlib import Path
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

BIN = Path("/Applications/ImHex.app/Contents/MacOS")
PATTERNS = BIN / "patterns"
USER_PATTERNS = Path.home() / "Library/Application Support/imhex/patterns"
mcp = FastMCP("imhex", instructions="Hex dumps and binary structure parsing with ImHex patterns, without opening its window. "
              "Read-only. Use run_pattern with a bundled pattern (list_patterns) and `select` to narrow the result.")


def _file(file):
    p = Path(file).expanduser().resolve()
    if not p.is_file():
        raise ToolError(f"not a file: {p}")
    return p


def _pattern_files():
    return {str(p.relative_to(r)).removesuffix(".hexpat"): p
            for r in (PATTERNS, USER_PATTERNS, Path(__file__).parent / "patterns") if r.is_dir() for p in sorted(r.rglob("*.hexpat"))}


def _shrink(v, depth, items):
    if isinstance(v, dict):
        if depth <= 0:
            return "{%d fields: %s}" % (len(v), ", ".join(list(v)[:8]))
        return {k: _shrink(x, depth - 1, items) for k, x in v.items()}
    if isinstance(v, list):
        if len(v) > 4 and all(isinstance(x, int) and 0 <= x < 256 for x in v):
            return "hex:" + bytes(v[:32]).hex() + (f"...({len(v)} bytes)" if len(v) > 32 else "")
        if depth <= 0:
            return f"[{len(v)} items]"
        out = [_shrink(x, depth - 1, items) for x in v[:items]]
        return out + [f"... {len(v) - items} more"] if len(v) > items else out
    if isinstance(v, str) and len(v) > 300:
        return v[:300] + f"...({len(v)} chars)"
    return v


@mcp.tool
def list_patterns(filter: str = "") -> str:
    """List bundled ImHex pattern names (file formats that run_pattern can parse), optionally filtered by substring."""
    names = [n for n in _pattern_files() if filter.lower() in n.lower()]
    return ", ".join(names) or "no match"


@mcp.tool
def read_hex(file: str, offset: int = 0, size: int = 256) -> str:
    """Hex dump of a file region (max 4096 bytes per call)."""
    if offset < 0 or size < 1:
        raise ToolError("offset must be >= 0 and size >= 1")
    path = _file(file)
    if offset >= path.stat().st_size:
        raise ToolError(f"offset is past the end of the file ({path.stat().st_size} bytes)")
    with open(path, "rb") as f:
        f.seek(offset)
        data = f.read(min(size, 4096))
    return "\n".join(f"{offset + i:08x}  {data[i:i+16].hex(' '):<47}  "
                     + "".join(chr(b) if 32 <= b < 127 else "." for b in data[i:i+16]) for i in range(0, len(data), 16))


@mcp.tool
def run_pattern(file: str, pattern: str = "", code: str = "", select: str = "", depth: int = 3,
                max_items: int = 10, max_chars: int = 8000, timeout: int = 120) -> str:
    """Parse a file's structure with ImHex and return the decoded fields.

    Give either `pattern` (a name from list_patterns, e.g. "dex", "elf", "macho") or `code`
    (ImHex Pattern Language source). `select` picks one part of the result by dotted path, e.g.
    "header.magic" or "sections.3". `depth` and `max_items` limit how much is expanded. std::print output is not returned; put values in fields instead.
    """
    if bool(pattern) == bool(code):
        raise ToolError("give exactly one of pattern or code")
    if pattern:
        files = _pattern_files()
        if pattern not in files:
            raise ToolError(f"unknown pattern; similar: {[n for n in files if pattern.lower() in n.lower()][:20]}")
        source = files[pattern]
    path = _file(file)
    with tempfile.TemporaryDirectory(prefix="imhex-mcp-") as tmp:
        if code:
            source = Path(tmp) / "pattern.hexpat"
            source.write_text(code, encoding="utf-8")
        dest = Path(tmp) / "out.json"
        try:
            r = subprocess.run([str(BIN / "ImHex"), "--pl", "format", "-i", str(path), "-p", str(source),
                                "-I", str(BIN / "includes"), "-I", str(PATTERNS), "-f", "json", "-o", str(dest)],
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout, cwd=tmp)
        except subprocess.TimeoutExpired:
            raise ToolError(f"pattern did not finish in {timeout}s; parse less with `code`, or raise timeout")
        console = (r.stdout + r.stderr).decode("utf-8", "replace").strip()
        if r.returncode < 0:
            raise ToolError("ImHex aborted while exporting, usually because of non-UTF-8 strings. Use `code` with only the "
                            "structs you need and u8 instead of char (for .dex use pattern 'dex_header').\n" + console[-1500:])
        if r.returncode != 0 or not dest.is_file():
            raise ToolError(f"pattern failed (exit {r.returncode}):\n{console[-3000:]}")
        text = dest.read_text(encoding="utf-8", errors="replace")
    try:
        result = json.loads(text, strict=False)
    except ValueError as e:
        raise ToolError(f"ImHex wrote invalid JSON ({e}); pass `code` with only the structs you need")
    for part in filter(None, select.split(".")):
        try:
            result = result[int(part)] if isinstance(result, list) else result[part]
        except (KeyError, IndexError, ValueError, TypeError):
            opts = list(result)[:40] if isinstance(result, dict) else f"list of {len(result)}" if isinstance(result, list) else "a value"
            raise ToolError(f"'{part}' not found; available: {opts}")
    out = json.dumps(_shrink(result, depth, max_items), ensure_ascii=False, indent=1)
    if len(out) > max_chars:
        out = out[:max_chars] + f"\n... [{len(out) - max_chars} more chars; use select, or lower depth/max_items]"
    return out + (f"\n-- console --\n{console[:2000]}" if console else "")


@mcp.tool
def open_in_imhex(file: str) -> str:
    """Show a file in the ImHex window for the user. Only when they want to look at it themselves."""
    path = _file(file)
    subprocess.run(["/usr/bin/open", "-a", "/Applications/ImHex.app", str(path)], check=True)
    return f"opened {path}"


if __name__ == "__main__":
    mcp.run(show_banner=False)
