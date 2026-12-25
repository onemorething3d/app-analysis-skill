#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp<2"]
# ///
"""Run Ghidra MCP headless for one binary, call tools, print results, exit.

  ghidra_ask.py [--max-chars N] BINARY TOOL [key=value ...] [-- TOOL key=value ...]
  ghidra_ask.py BINARY tools        # list tool names and arguments
"""
import argparse, asyncio, hashlib, json, os, shutil, sys
from datetime import timedelta
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HOME = Path.home()
ROOT = Path(os.environ.get("APP_ANALYSIS_TOOLS", HOME / "tools")) / "ghidra-mcp"   # GhidraMCP.jar + projects/
LOG = HOME / "Library/Logs/ghidra-ask.log"
GHIDRA = os.environ.get("GHIDRA_INSTALL_DIR", "/opt/homebrew/opt/ghidra/libexec")
JAVA = os.environ.get("GHIDRA_JAVA_HOME", "/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home")


def parse_calls(words):
    calls, cur = [], []
    for w in words + ["--"]:
        if w == "--":
            if cur:
                bad = [x for x in cur[1:] if "=" not in x]
                if bad:
                    sys.exit(f"arguments must be key=value: {bad}")
                calls.append((cur[0], dict(x.split("=", 1) for x in cur[1:])))
            cur = []
        else:
            cur.append(w)
    return calls


def clip(s, n):
    return s if len(s) <= n else s[:n] + f"\n... [{len(s) - n} more chars; narrow with filter/limit/offset or raise --max-chars]"


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-chars", type=int, default=12000, help="per call")
    ap.add_argument("--analyze-timeout", type=int, default=1700)
    ap.add_argument("binary", type=Path)
    ap.add_argument("calls", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    binary = a.binary.expanduser().resolve()
    if not binary.is_file():
        sys.exit(f"not found: {binary}")
    calls = parse_calls(a.calls) or [("get_program_info", {})]
    with open(binary, "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()[:8]
    env = dict(os.environ, JAVA_HOME=JAVA)
    params = StdioServerParameters(
        command=shutil.which("ghidra-mcp") or str(HOME / ".local/bin/ghidra-mcp"),
        args=["--headless", "--binary", str(binary), "--project", str(ROOT / "projects"),
              "--project-name", f"{binary.stem}_{digest}",
              "--ghidra-install-dir", GHIDRA,
              "--extension-jar", str(ROOT / "GhidraMCP.jar"),
              "--ready-timeout", str(a.analyze_timeout), "--timeout", "300"],
        env=env)
    (ROOT / "projects").mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    failed = False
    with open(LOG, "w") as log:
        async with stdio_client(params, errlog=log) as (r, w):
            async with ClientSession(r, w, read_timeout_seconds=timedelta(seconds=a.analyze_timeout + 60)) as s:
                await s.initialize()
                tools = {t.name: t for t in (await s.list_tools()).tools}
                for name, kv in calls:
                    if name == "tools":
                        for t in tools.values():
                            print(t.name, ", ".join(t.inputSchema.get("properties", {})))
                        continue
                    print(f"== {name} {kv or ''}")
                    if name not in tools:
                        print("unknown tool; run 'tools' to list"); failed = True; continue
                    props = tools[name].inputSchema.get("properties", {})
                    args = {k: int(v, 0) if props.get(k, {}).get("type") == "integer" else v for k, v in kv.items()}
                    res = await s.call_tool(name, args)
                    text = "\n".join(c.text for c in res.content if hasattr(c, "text"))
                    try:
                        d = json.loads(text)
                        if isinstance(d, dict):
                            text = "\n".join(f"{k}:\n{v}" if isinstance(v, str) and "\n" in v
                                             else f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in d.items())
                    except ValueError:
                        pass
                    print(clip(text, a.max_chars))
                    failed |= bool(res.isError)
    sys.exit(1 if failed else 0)

asyncio.run(main())
