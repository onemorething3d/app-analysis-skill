#!/bin/bash
# jadx_mcp.sh start [file] | open <file> | stop | status | start-gui <file>
# Headless backend for the `jadx-mcp-server` MCP (python, talks to 127.0.0.1:8650). The jadx-ai-mcp plugin that answers on
# :8650 normally lives inside jadx-gui; java/JadxHeadlessMcp runs the plugin's own server without a window
# (no Dock icon). Control API 127.0.0.1:8652: /open?path= /status /quit. Both ports listen on 127.0.0.1 only.
# jadx-gui and headless can't share 8650: start-gui stops headless first.
SRC="$(cd "$(dirname "$0")" && pwd)/java/JadxHeadlessMcp.java"; DIR="$HOME/.cache/app-analysis/jadx"; mkdir -p "$DIR"; PIDF="$HOME/.cache/jadx_mcp_headless.pid"; LOG="$HOME/.cache/jadx_mcp_headless.log"; mkdir -p "$HOME/.cache"
PORT=8650; CTL=8652
JAVA_HOME_21=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home
JADX_ALL=$(ls /opt/homebrew/Cellar/jadx/*/libexec/lib/jadx-*-all.jar 2>/dev/null | sort -V | tail -1)
PLUGIN=$(ls "$HOME/Library/Application Support/io.github.skylot.jadx/plugins/installed/"jadx-ai-mcp-*.jar 2>/dev/null | sort -V | tail -1)
CP="$JADX_ALL:$PLUGIN:$DIR"
up() { /usr/bin/nc -z 127.0.0.1 "$PORT" 2>/dev/null; }
ctl_up() { /usr/bin/nc -z 127.0.0.1 "$CTL" 2>/dev/null; }
hpid() { local p; p=$(cat "$PIDF" 2>/dev/null); [ -n "$p" ] && /bin/ps -p "$p" -o command= 2>/dev/null | grep -q JadxHeadlessMcp && echo "$p"; }
abs() { case "$1" in /*) echo "$1";; *) echo "$PWD/$1";; esac; }
need_jars() { [ -f "$JADX_ALL" ] && [ -f "$PLUGIN" ] || { echo "jadx or the jadx-ai-mcp plugin jar is missing"; return 1; }; }
build() {
  if [ ! -f "$DIR/JadxHeadlessMcp.class" ] || [ "$SRC" -nt "$DIR/JadxHeadlessMcp.class" ] || [ "$JADX_ALL" -nt "$DIR/JadxHeadlessMcp.class" ] || [ "$PLUGIN" -nt "$DIR/JadxHeadlessMcp.class" ]; then
    "$JAVA_HOME_21/bin/javac" -nowarn -cp "$JADX_ALL:$PLUGIN" -d "$DIR" "$SRC" 2>&1 | grep -E 'error' -A2 && { echo "launcher compile failed (jadx/plugin API changed?)"; return 1; }
  fi
  return 0
}
do_start() {
  need_jars || return 1
  if [ -n "$1" ] && [ ! -f "$1" ]; then echo "no such file: $1"; return 1; fi
  if ctl_up; then
    echo "already on (headless pid $(hpid)) $(/usr/bin/curl -s -m 5 "http://127.0.0.1:$CTL/status")"
    [ -z "$1" ] && return 0
    echo "did NOT open $1: this server may belong to another session. If it is yours, run: jadx_mcp.sh open <file>"; return 1
  fi
  if up; then echo "port $PORT is taken (jadx-gui?). Close it or run: jadx_mcp.sh stop"; return 1; fi
  build || return 1
  : > "$LOG"
  # shellcheck disable=SC2086
  nohup "$JAVA_HOME_21/bin/java" -Dapple.awt.UIElement=true ${JADX_JVM_OPTS:-} -cp "$CP" JadxHeadlessMcp "$PORT" "$CTL" ${1:+"$(abs "$1")"} >> "$LOG" 2>&1 < /dev/null &
  echo $! > "$PIDF"; disown 2>/dev/null
  for _ in $(seq 1 240); do grep -q 'headless ready' "$LOG" && break; kill -0 "$(cat "$PIDF")" 2>/dev/null || break; sleep 0.5; done
  grep -q 'headless ready' "$LOG" && echo "on, headless (pid $(cat "$PIDF"))${1:+, opened $(abs "$1")}" || { echo "headless JADX did not start; see $LOG"; return 1; }
}
case "$1" in
start) do_start "$2";;
open)
  [ -n "$2" ] || { echo "usage: jadx_mcp.sh open <file>"; exit 2; }
  [ -f "$2" ] || { echo "no such file: $2"; exit 1; }
  if ctl_up; then /usr/bin/curl -s -m 600 -G --data-urlencode "path=$(abs "$2")" "http://127.0.0.1:$CTL/open"; echo
  else do_start "$2"; fi;;
status)
  if ctl_up; then echo "on, headless (pid $(hpid)) $(/usr/bin/curl -s -m 5 http://127.0.0.1:$CTL/status)"
  elif up; then echo "port $PORT is open but not headless (jadx-gui?)"
  else echo "off"; fi;;
stop)
  p=$(hpid); [ -n "$p" ] || { echo "headless JADX is not running"; rm -f "$PIDF"; exit 0; }
  /usr/bin/curl -s -m 5 "http://127.0.0.1:$CTL/quit" >/dev/null
  for _ in $(seq 1 20); do kill -0 "$p" 2>/dev/null || { rm -f "$PIDF"; echo "stopped"; exit 0; }; sleep 0.5; done
  kill -TERM "$p"; sleep 1; kill -0 "$p" 2>/dev/null && { echo "still running (pid $p)"; exit 1; }; rm -f "$PIDF"; echo "stopped";;
start-gui)
  [ -n "$2" ] || { echo "usage: jadx_mcp.sh start-gui <file>"; exit 2; }
  [ -n "$(hpid)" ] && "$0" stop
  nohup /opt/homebrew/bin/jadx-gui "$(abs "$2")" >/dev/null 2>&1 < /dev/null & disown 2>/dev/null
  echo "jadx-gui opened; its plugin serves MCP on $PORT";;
*) echo "usage: jadx_mcp.sh start [file]|open <file>|stop|status|start-gui <file>"; exit 2;;
esac
