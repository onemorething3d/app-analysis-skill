#!/bin/bash
# jeb_mcp.sh start|stop|status|start-gui : run JEB Pro's MCP server (127.0.0.1:8425) without the user clicking.
# start (default) = HEADLESS, no window: java/JebHeadlessMcp (this JEB build ignores "-c --mcp", so a
#   tiny launcher starts HeadlessClientContext + JebMcpServerInstance). stop = SIGTERM to that java process only.
# start-gui = old way: opens the JEB app and clicks the File menu (window comes to the front for a moment).
# stop quits a GUI JEB only when this script launched it; a JEB the user opened is left alone.
STATE="$HOME/.cache/jeb_mcp.pid"; mkdir -p "$HOME/.cache"
pid() { /usr/bin/pgrep -f 'com\.pnfsoftware\.jeb\.rcpclient\.Launcher' | head -1; }
up() { /usr/bin/nc -z 127.0.0.1 8425 2>/dev/null; }
ui() { /usr/bin/osascript - "$1" "$2" 2>&1 <<'A'
on run {p, act}
with timeout of 20 seconds
tell application "System Events" to tell (first process whose unix id is (p as integer))
  if act is "ready" then
    if exists window "오늘의 팁" then click (first button of window "오늘의 팁" whose name contains "닫기")
    if not (exists window "JEB Pro") and (count of windows) is 0 then return "wait"
    set frontmost to true
    delay 0.4
    if (count of menu bar items of menu bar 1) < 4 then return "wait"
    return "ready"
  else if act is "mcp" then
    set frontmost to true
    delay 0.3
    ignoring application responses
      click (first menu item of menu 1 of menu bar item 3 of menu bar 1 whose name contains "MCP")
    end ignoring
    delay 1.5
  else if act is "quit" then
    set frontmost to true
    delay 0.3
    ignoring application responses
      click (last menu item of menu 1 of menu bar item 3 of menu bar 1)
    end ignoring
    delay 1.5
  else if act is "ok" then
    repeat with w in windows
      if exists button "OK" of w then
        click button "OK" of w
        return "closed"
      end if
    end repeat
    return "none"
  end if
end tell
end timeout
end run
A
}
HL_SRC="$(cd "$(dirname "$0")" && pwd)/java/JebHeadlessMcp.java"; HL_DIR="$HOME/.cache/app-analysis/jeb"; mkdir -p "$HL_DIR"; HL_PID="$HOME/.cache/jeb_mcp_headless.pid"; HL_LOG="$HOME/.cache/jeb_mcp_headless.log"
JEB_HOME=$(ls -d /Applications/JEB-*/ 2>/dev/null | sort -V | tail -1)
JEB_JAR="${JEB_HOME}bin/app/jeb.jar"
JAVA_BIN="${JEB_HOME}bin/runtime/bin/java"
[ -x "$JAVA_BIN" ] || JAVA_BIN=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home/bin/java
hl_pid() { local p; p=$(cat "$HL_PID" 2>/dev/null); [ -n "$p" ] && /bin/ps -p "$p" -o command= 2>/dev/null | grep -q JebHeadlessMcp && echo "$p"; }
hl_start() {
  [ -f "$JEB_JAR" ] || { echo "JEB not found (looked for /Applications/JEB-*/bin/app/jeb.jar)"; return 1; }
  if up; then echo "already on"; return 0; fi
  # (re)compile the launcher when missing or older than its source
  if [ ! -f "$HL_DIR/JebHeadlessMcp.class" ] || [ "$HL_SRC" -nt "$HL_DIR/JebHeadlessMcp.class" ]; then
    "$(dirname "$JAVA_BIN")/javac" -cp "$JEB_JAR" -d "$HL_DIR" "$HL_SRC" || { echo "launcher compile failed"; return 1; }
  fi
  : > "$HL_LOG"
  # shellcheck disable=SC2086
  nohup "$JAVA_BIN" -Djava.awt.headless=true ${JEB_JVM_OPTS:-} -cp "$JEB_JAR:$HL_DIR" JebHeadlessMcp >> "$HL_LOG" 2>&1 < /dev/null &
  echo $! > "$HL_PID"; disown 2>/dev/null
  for _ in $(seq 1 120); do up && break; kill -0 "$(cat "$HL_PID")" 2>/dev/null || break; sleep 0.5; done
  up && echo "on, headless (pid $(cat "$HL_PID"))" || { echo "headless MCP did not start; see $HL_LOG"; return 1; }
}
hl_stop() {
  local p; p=$(hl_pid); [ -n "$p" ] || return 1
  kill -TERM "$p"   # shutdown hook stops the MCP server and the client context cleanly; never kill -9
  for _ in $(seq 1 40); do kill -0 "$p" 2>/dev/null || { rm -f "$HL_PID"; echo "stopped (headless)"; return 0; }; sleep 0.5; done
  echo "headless JEB did not exit (pid $p)"; return 2
}
CMD="$1"; [ "$CMD" = start ] && [ -z "${JEB_MCP_GUI:-}" ] && { hl_start; exit $?; }
[ "$CMD" = start-gui ] && CMD=start
case "$CMD" in
status) if up; then echo "on ($([ -n "$(hl_pid)" ] && echo "headless pid $(hl_pid)" || echo "GUI pid $(pid)"))"; else echo "off (JEB pid: $(pid))"; fi;;
start)
  if up; then echo "already on"; exit 0; fi
  FRONT=$(/usr/bin/osascript -e 'tell application "System Events" to get unix id of first process whose frontmost is true')
  P=$(pid); OWN=0
  if [ -z "$P" ]; then OWN=1
    CFG=$(ls -d /Applications/JEB-*/ | sort -V | tail -1)bin/jeb-client.cfg
    [ -s "$CFG" ] && cp -p "$CFG" "$HOME/.cache/jeb-client.cfg.bak"
    open -g -a /Applications/JEB.app; fi
  for _ in $(seq 1 60); do
    [ -n "$P" ] || P=$(pid)
    [ -n "$P" ] && [ "$(ui "$P" ready)" = ready ] && break
    sleep 0.5
  done
  [ -n "$P" ] || { echo "JEB did not start; see ~/Library/Logs/JEB-launcher.log"; exit 1; }
  [ $OWN = 1 ] && echo "$P" > "$STATE"
  # A click made while JEB is still loading is lost, so repeat it, only while the port is closed (the item is a toggle)
  for _ in 1 2 3 4 5; do
    up && break
    [ "$(ui "$P" ready)" = ready ] && ui "$P" mcp >/dev/null
    for _ in $(seq 1 8); do up && break; sleep 0.5; done
  done
  sleep 0.5; ui "$P" ok >/dev/null
  /usr/bin/osascript -e "tell application \"System Events\" to set frontmost of (first process whose unix id is ${FRONT:-0}) to true" >/dev/null 2>&1
  up && echo "on (pid $P)" || { echo "MCP did not start; look at the JEB window"; exit 1; };;
stop)
  if [ -n "$(hl_pid)" ]; then hl_stop; exit $?; fi
  P=$(pid); [ -n "$P" ] || { rm -f "$STATE"; echo "JEB is not running"; exit 0; }
  if [ "$(cat "$STATE" 2>/dev/null)" != "$P" ]; then echo "JEB was opened by the user; left running"; exit 0; fi
  # Quit from the menu only: killing the process makes JEB reset its settings file (theme, layout, history)
  for _ in 1 2 3; do ui "$P" ok >/dev/null; [ "$(ui "$P" ready)" = ready ] && break; sleep 0.5; done
  ui "$P" quit >/dev/null
  for _ in $(seq 1 24); do kill -0 "$P" 2>/dev/null || { rm -f "$STATE"; echo "stopped"; exit 0; }; sleep 0.5; done
  echo "JEB is still open, maybe asking to save. Read the dialog; do not kill the process."; exit 1;;
*) echo "usage: jeb_mcp.sh start|stop|status|start-gui"; exit 2;;
esac
