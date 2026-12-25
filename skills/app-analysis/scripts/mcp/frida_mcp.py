#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["frida==17.32.3", "frida-tools", "fastmcp>=4"]
# [tool.uv]
# # frida-tools is used only for its bridge .js files; its websockets<14 pin clashes with fastmcp 4
# override-dependencies = ["websockets>=15.0.1"]
# ///
"""Small MCP server for Frida 17: list processes, run/keep scripts, read their output.

Java/ObjC/Swift bridges are not built into Frida 17 scripts; the copies shipped in
frida-tools are injected only when the script mentions them.
"""
import itertools, json, re, threading, time
from collections import deque
from pathlib import Path

import frida, frida_tools
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

BRIDGES = Path(frida_tools.__file__).parent / "bridges"
MAX_CHARS = 12000
ATTACH_TIMEOUT = 25
mcp = FastMCP("frida", instructions="Dynamic instrumentation with Frida 17. device is 'local' (this Mac) or an adb serial. "
              "Java, ObjC and Swift globals are available in scripts. Android needs a running frida-server: "
              "the skill's scripts/frida-android start.")
_hooks, _ids, _lock = {}, itertools.count(1), threading.Lock()


def _call(fn, *args, **kw):
    """Run a blocking Frida call, cancelling it if it hangs (e.g. on a macOS password dialog)."""
    c = frida.Cancellable()
    timer = threading.Timer(ATTACH_TIMEOUT, c.cancel)
    timer.start()
    try:
        with c:
            return fn(*args, **kw)
    except frida.OperationCancelledError:
        raise ToolError(f"timed out after {ATTACH_TIMEOUT}s. On this Mac, macOS may be showing a password dialog "
                        "(fix: the user runs `sudo DevToolsSecurity -enable`).")
    except (frida.PermissionDeniedError, frida.NotSupportedError) as e:
        raise ToolError(f"{e}. Apple-signed or hardened apps cannot be attached to while SIP is on.")
    except frida.ServerNotRunningError as e:
        raise ToolError(f"{e}. Start it with scripts/frida-android start <serial>")
    except Exception as e:
        raise ToolError(f"{type(e).__name__}: {e}")
    finally:
        timer.cancel()


def _device(name):
    if name == "local":
        return frida.get_local_device()
    return _call(frida.get_device, name, timeout=5)


def _with_bridges(source):
    head = ""
    for name in ("Java", "ObjC", "Swift"):
        if re.search(rf"\b{name}\b", source):
            code = "(function(){" + (BRIDGES / f"{name.lower()}.js").read_text() + "\n;return bridge;})()"
            head += (f"Object.defineProperty(globalThis,'{name}',{{value:Script.evaluate("
                     f"'/bridges/{name.lower()}.js',{json.dumps(code)})}});")
    return head + source


def _drain(log):
    out = []
    while log:
        out.append(log.popleft())
    text = "\n".join(out)
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + f"\n...(cut, {len(text)} chars total; print less in the script)"
    return text or "(no output)"


@mcp.tool
def list_devices() -> str:
    """List Frida devices (this Mac, adb devices, USB iPhones)."""
    return "\n".join(f"{d.id}\t{d.type}\t{d.name}" for d in frida.enumerate_devices())


@mcp.tool
def list_processes(device: str = "local", filter: str = "", apps: bool = False) -> str:
    """List processes, or installed apps with apps=True (pid 0 = not running), filtered by substring."""
    d = _device(device)
    if apps:
        rows = [(a.pid, f"{a.identifier}\t{a.name}") for a in _call(d.enumerate_applications)]
    else:
        rows = [(p.pid, p.name) for p in _call(d.enumerate_processes)]
    rows = [f"{pid}\t{n}" for pid, n in rows if filter.lower() in n.lower()]
    more = f"\n... {len(rows) - 100} more, use filter" if len(rows) > 100 else ""
    return ("\n".join(rows[:100]) + more) or "no match"


@mcp.tool
def run_script(target: str, source: str, device: str = "local", spawn: bool = False,
               seconds: float = 3, keep: bool = False) -> str:
    """Load JavaScript into a process and return its console.log/send/error output.

    target: pid, process name, or app identifier. With spawn=True, a package name or executable
    path that is started fresh with the hooks in place before its code runs.
    seconds: how long to collect output (max 60). keep=True leaves hooks loaded and returns a
    hook id for read_hook/stop_hook.
    """
    d = _device(device)
    if spawn:
        pid = _call(d.spawn, target)
    elif target.isdigit():
        pid = int(target)
    else:
        pid = next((a.pid for a in _call(d.enumerate_applications) if a.pid and a.identifier == target), None)
        pid = pid or _call(d.get_process, target).pid
    log, session = deque(maxlen=5000), None

    def on_message(m, data):
        if m["type"] == "error":
            log.append("ERROR " + (m.get("stack") or m.get("description", "")))
        else:
            log.append(json.dumps(m.get("payload"), ensure_ascii=False) + (f" +{len(data)}B {data[:64].hex()}" if data else ""))

    try:
        session = _call(d.attach, pid)
        session.on("detached", lambda reason, *_: log.append(f"[detached: {reason}]"))
        script = _call(session.create_script, _with_bridges(source))
        script.on("message", on_message)
        script.set_log_handler(lambda level, text: log.append(text if level == "info" else f"{level}: {text}"))
        _call(script.load)
        if spawn:
            _call(d.resume, pid)
    except Exception:
        if session:
            session.detach()
        if spawn:
            d.kill(pid)
        raise
    time.sleep(max(0, min(seconds, 60)))
    if keep:
        with _lock:
            hook = f"h{next(_ids)}"
            _hooks[hook] = (session, log, f"{device} pid={pid} {target}")
        return f"[{hook} pid={pid}]\n{_drain(log)}"
    out = _drain(log)
    if not session.is_detached:
        session.detach()
    return f"[pid={pid}]\n{out}"


@mcp.tool
def read_hook(hook: str = "") -> str:
    """Return new output from a kept hook since the last read. Without an id, list kept hooks."""
    if not hook:
        return "\n".join(f"{k}\t{v[2]}\t{len(v[1])} pending" for k, v in _hooks.items()) or "no hooks"
    if hook not in _hooks:
        raise ToolError(f"no such hook: {hook}")
    return _drain(_hooks[hook][1])


@mcp.tool
def stop_hook(hook: str) -> str:
    """Unload a kept hook and return its remaining output. The process keeps running."""
    if hook not in _hooks:
        raise ToolError(f"no such hook: {hook}")
    session, log, _ = _hooks.pop(hook)
    if not session.is_detached:
        session.detach()
    return _drain(log)


if __name__ == "__main__":
    mcp.run()
