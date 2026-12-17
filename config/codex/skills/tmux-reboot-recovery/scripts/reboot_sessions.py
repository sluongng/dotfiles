#!/usr/bin/env python3
"""Capture, plan, and restore local interactive sessions without replay."""
import argparse
from contextlib import nullcontext
import copy
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import sqlite3
import subprocess
import tempfile

SCRIPTS = Path(__file__).resolve().parent
TOKEN = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\Z")
BOOT_ID = Path("/proc/sys/kernel/random/boot_id")
PANE_FIELDS = (
    "session_name window_id window_index window_name window_layout window_active "
    "window_width window_height pane_id pane_index pane_active pane_pid "
    "pane_current_command pane_current_path pane_title window_linked_sessions"
).split()


class Tmux:
    def __init__(self, socket, isolated=False):
        self.command = ["tmux", "-S", str(socket)] if socket else ["tmux", "-L", "default"]
        if isolated:
            self.command.extend(["-f", "/dev/null"])

    def run(self, *args, empty=False):
        result = subprocess.run(
            [*self.command, *args], capture_output=True, text=True, timeout=15,
        )
        if result.returncode:
            if empty and ("no server running" in result.stderr or "No such file or directory" in result.stderr):
                return ""
            raise RuntimeError(f"tmux {args[0]}: {result.stderr.strip()}")
        return result.stdout.rstrip("\n")

    def rows(self, command, fields, *args, empty=False):
        fmt = "\t".join(f"#{{{field}}}" for field in fields)
        out = []
        for line in self.run(command, *args, "-F", fmt, empty=empty).splitlines():
            values = line.split("\t")
            if len(values) != len(fields):
                raise RuntimeError(f"Cannot parse {command}: unexpected tab or newline in tmux metadata")
            out.append(dict(zip(fields, values)))
        return out

    def panes(self):
        return self.rows("list-panes", PANE_FIELDS, "-a", empty=True)

    def clients(self):
        return self.rows("list-clients", ("client_name", "session_name", "window_id", "pane_id"), empty=True)


def write_json(path, data):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        json.dump(data, tmp, indent=2)
        tmp.write("\n")
    os.replace(tmp.name, path)


def boot_id():
    return BOOT_ID.read_text().strip()


def thread_prefix(pane):
    return pane["pane_title"].removesuffix("...").removesuffix("…")


def find_thread(db, pane):
    prefix = thread_prefix(pane)
    if len(prefix) < 24 or not re.fullmatch(r"[0-9a-f-]+", prefix):
        return None
    rows = db.execute(
        "SELECT id,cwd FROM threads WHERE id LIKE ? LIMIT 2", (prefix + "%",)
    ).fetchall()
    if len(rows) != 1 or not TOKEN.fullmatch(rows[0][0]):
        return None
    return dict(id=rows[0][0], cwd=rows[0][1])


def nvim_sockets():
    out = subprocess.check_output(["ss", "-xlpnH"], text=True, timeout=8)
    sockets = {}
    for row in out.splitlines():
        match = re.search(r'"nvim",pid=(\d+)', row)
        if match:
            for name in row.split():
                if name.startswith("/") and Path(name).is_socket():
                    sockets[Path(name)] = match[1]
    return sockets


def descendants(pid):
    pending, seen = [pid], set()
    while pending:
        current = pending.pop()
        seen.add(current)
        try:
            pending.extend(Path(f"/proc/{current}/task/{current}/children").read_text().split())
        except FileNotFoundError:
            pass
    return seen


def capture_editor(root, pane, sockets):
    pids = descendants(pane["pane_pid"])
    matches = [socket for socket, pid in sockets.items() if pid in pids]
    if len(matches) != 1:
        raise RuntimeError("could not identify one Neovim RPC socket owned by this pane")
    dest = root / f"editor-{pane['pane_id'][1:]}"
    dest.mkdir()
    # Use a small RPC expression, never terminal keys or a file write to an edited buffer.
    lua = (
        "(function() local old=vim.env.TMUX_REBOOT_CAPTURE;"
        f"vim.env.TMUX_REBOOT_CAPTURE={json.dumps(str(dest))};"
        f"local ok,n=pcall(dofile,{json.dumps(str(SCRIPTS / 'capture-editor.lua'))});"
        "vim.env.TMUX_REBOOT_CAPTURE=old; assert(ok,n); return n end)()"
    )
    result = subprocess.run(
        ["nvim", "--server", str(matches[0]), "--remote-expr", "luaeval(" + json.dumps(lua) + ")"],
        text=True, capture_output=True, timeout=12, check=True,
    )
    state = json.loads((dest / "buffers.json").read_text())
    if int(result.stdout.strip()) != len(state["buffers"]) or not (dest / "Session.vim").is_file():
        raise RuntimeError("incomplete Neovim capture")
    pane["nvim_snapshot"] = dest.name
    return len(state["buffers"])


def layout_leaves(node):
    if node["t"] == "p":
        return [node]
    return [leaf for child in node["c"] for leaf in layout_leaves(child)]


def groups(panes):
    windows = {}
    for pane in panes:
        windows.setdefault((pane["session_name"], pane["window_id"]), []).append(pane)
    return sorted(
        (sorted(group, key=lambda p: int(p["pane_index"])) for group in windows.values()),
        key=lambda group: (group[0]["session_name"], int(group[0]["window_index"])),
    )


def validated_layout(group):
    try:
        layout = json.loads(group[0]["window_layout"])
        leaves = layout_leaves(layout["L"])
        if {leaf["I"] for leaf in leaves} == {pane["pane_id"] for pane in group}:
            return layout
    except (ValueError, TypeError, KeyError):
        pass
    raise RuntimeError(f"Unsupported tmux layout for window {group[0]['window_id']}; expected JSON with exact pane IDs")


def save(tmux, state, codex_home, exclude_windows=()):
    live = tmux.panes()
    if not live:
        raise RuntimeError("No live tmux panes to save")
    excluded = set(exclude_windows)
    unknown = excluded - {pane["window_id"] for pane in live}
    if unknown:
        raise RuntimeError(f"Unknown excluded tmux windows: {', '.join(sorted(unknown))}")
    panes = [pane for pane in live if pane["window_id"] not in excluded]
    if not panes:
        raise RuntimeError("Excluding these windows would leave nothing to save")
    omitted = {}
    for group in groups(live):
        if int(group[0]["window_linked_sessions"] or "1") > 1:
            raise RuntimeError("Linked windows across tmux sessions need manual reconciliation")
        window = group[0]["window_id"]
        if window in excluded:
            if len(group) != 1 or group[0]["pane_current_command"] != "codex":
                raise RuntimeError(f"Excluded tmux window {window} must contain one Codex pane")
            omitted[window] = group[0]
            continue
        validated_layout(group)
    session_names = {pane["session_name"] for pane in panes}
    sessions = [
        session for session in tmux.rows("list-sessions", ("session_name", "session_width", "session_height"))
        if session["session_name"] in session_names
    ]
    clients = [client for client in tmux.clients() if client["window_id"] not in excluded]
    gaps, editor_buffers = [], 0
    db = None
    database = codex_home / "state_5.sqlite"
    if database.is_file() and any(p["pane_current_command"] == "codex" for p in live):
        db = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
    identity = [(p["session_name"], p["pane_id"], p["pane_pid"], p["window_id"]) for p in live]
    try:
        for window, pane in omitted.items():
            if db is None or find_thread(db, pane) is None:
                raise RuntimeError(f"Excluded tmux window {window} has no exact Codex conversation")
        state.mkdir(mode=0o700, parents=True, exist_ok=True)
        label = dt.datetime.now().astimezone().strftime("%Y%m%dT%H%M%S%z")
        root = Path(tempfile.mkdtemp(prefix=label + "-", dir=state))
        sockets = nvim_sockets() if any(p["pane_current_command"] == "nvim" for p in panes) else {}
        for pane in panes:
            command, pid = pane["pane_current_command"], pane["pane_id"]
            pane["effective_pane_base_index"] = tmux.run("show-options", "-wAv", "-t", pane["window_id"], "pane-base-index")
            if command == "codex":
                info = find_thread(db, pane) if db is not None else None
                if info:
                    pane["codex"] = info
                else:
                    gaps.append(f"{pid}: exact Codex conversation could not be resolved")
            elif command == "nvim":
                try:
                    editor_buffers += capture_editor(root, pane, sockets)
                except (OSError, ValueError, subprocess.SubprocessError, RuntimeError):
                    gaps.append(f"{pid}: live Neovim state could not be captured")
        for session in sessions:
            session["effective_base_index"] = tmux.run("show-options", "-Av", "-t", session["session_name"], "base-index")
    finally:
        if db is not None:
            db.close()
    current = tmux.panes()
    after = [(p["session_name"], p["pane_id"], p["pane_pid"], p["window_id"]) for p in current]
    if after != identity:
        raise RuntimeError(f"Tmux panes changed during capture; latest was not moved ({root})")
    for pane in current:
        previous = omitted.get(pane["window_id"])
        if previous is not None and (
            pane["pane_current_command"] != previous["pane_current_command"]
            or thread_prefix(pane) != thread_prefix(previous)
        ):
            raise RuntimeError(f"Excluded tmux window {pane['window_id']} changed during capture; latest was not moved ({root})")
    manifest = dict(
        saved_at=dt.datetime.now().astimezone().isoformat(), boot_id=boot_id(),
        sessions=sessions, panes=panes, clients=clients, gaps=gaps,
    )
    if excluded:
        manifest["excluded_windows"] = sorted(excluded)
    write_json(root / "manifest.json", manifest)
    # Keep dated snapshots; atomically publish only a complete manifest.
    link = state / (".latest-" + root.name)
    link.symlink_to(root.name)
    os.replace(link, state / "latest")
    result = dict(snapshot=str(root), windows=len(groups(panes)), panes=len(panes),
                  codex=sum("codex" in p for p in panes), editor_buffers=editor_buffers, gaps=gaps)
    if excluded:
        result["excluded_windows"] = manifest["excluded_windows"]
    return result


def window_marker(root, group):
    return f"{root.name}:{group[0]['window_id']}"


def plan(tmux, root, saved):
    live = tmux.panes()
    same_boot = saved["boot_id"] == boot_id()
    # Old snapshots predate window tags; an already-open editor/shell at the
    # saved position is retained, not overwritten by a second copy.
    old_snapshot = "windows" in saved
    markers = {}
    for window in {p["window_id"] for p in live}:
        marker = tmux.run("show-options", "-wqv", "-t", window, "@tmux_reboot_source")
        if marker:
            markers[window] = marker
    actions = []
    for group in groups(saved["panes"]):
        name = group[0]["session_name"]
        mapping = {}
        tagged = [p for p in live if markers.get(p["window_id"]) == window_marker(root, group)]
        for pane in group:
            thread = pane.get("codex", {}).get("id")
            if thread:
                if not TOKEN.fullmatch(thread):
                    raise RuntimeError("Invalid saved Codex UUID")
                matches = [
                    p for p in live if p["pane_current_command"] == "codex"
                    and len(thread_prefix(p)) >= 24 and thread.startswith(thread_prefix(p))
                ]
            else:
                matches = [p for p in tagged if p["pane_index"] == pane["pane_index"]]
                if not matches and same_boot:
                    matches = [p for p in live if p["pane_id"] == pane["pane_id"]
                               and p["pane_pid"] == pane["pane_pid"]]
                elif not matches and old_snapshot:
                    fields = ("session_name", "window_index", "window_name", "pane_index",
                              "pane_current_command", "pane_current_path")
                    matches = [p for p in live if all(p[f] == pane[f] for f in fields)]
            if len(matches) > 1 or any(p["session_name"] != name for p in matches):
                raise RuntimeError(f"Conflicting live route for {pane['pane_id']}; reconcile it before restore")
            if matches:
                mapping[pane["pane_id"]] = matches[0]
        if tagged and any(p["window_id"] not in {x["window_id"] for x in mapping.values()} for p in tagged):
            raise RuntimeError(f"Prior restore still initializing or incomplete: {group[0]['window_name']}")
        if mapping and len(mapping) != len(group):
            raise RuntimeError(f"Saved window is partially live: {group[0]['window_name']}; intact panes left alone")
        actions.append((group, mapping))
    return live, actions


def pane_command(root, pane, layout_only):
    if layout_only:
        return ["zsh", "-f"]
    if "codex" in pane:
        info = pane["codex"]
        body = ["codex", "resume", "--remote", "unix://", "--cd", info["cwd"], "--include-non-interactive"]
        if info.get("model"):
            body += ["--model", info["model"]]
        if info.get("reasoning_effort"):
            body += ["-c", f"model_reasoning_effort={json.dumps(info['reasoning_effort'])}"]
        body += [info["id"]]
    elif "nvim_snapshot" in pane:
        editor = root / pane["nvim_snapshot"]
        lua = "lua dofile(" + json.dumps(str(SCRIPTS / "restore-editor.lua")) + ")"
        body = ["env", f"TMUX_REBOOT_NVIM_SNAPSHOT={editor}", "nvim", "-n", "-S", str(editor / "Session.vim"), "-c", lua]
    elif "pager_report" in pane:
        body = ["less", "--", str(root / pane["pager_report"])]
    else:
        return ["env", "DISABLE_AUTO_UPDATE=true", "zsh", "-il"]
    return ["env", "DISABLE_AUTO_UPDATE=true", "zsh", "-lic", shlex.join(body) + "; exec zsh -il"]


def restore(tmux, root, saved, idle, layout_only):
    lock_context = nullcontext() if layout_only else (root / "recovery.lock").open("a")
    with lock_context as lock:
        if lock is not None:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        live, actions = plan(tmux, root, saved)
        if layout_only and live:
            raise RuntimeError("Layout check needs a fresh isolated tmux socket")
        blocked = {}
        for group, match in actions:
            if match or layout_only:
                continue
            unknown = {p["codex"]["id"] for p in group if "codex" in p} - idle
            if unknown:
                blocked[group[0]["pane_id"]] = sorted(unknown)
        missing = [p for group, match in actions if not match and group[0]["pane_id"] not in blocked for p in group]
        for p in missing:
            dirs = [p["pane_current_path"]]
            if "codex" in p:
                dirs.append(p["codex"]["cwd"])
            if not all(Path(d).is_dir() for d in dirs):
                raise RuntimeError(f"Saved working directory missing for {p['pane_id']}")
            if "nvim_snapshot" in p and not all((root / p["nvim_snapshot"] / name).is_file() for name in ("Session.vim", "buffers.json")):
                raise RuntimeError(f"Saved Neovim capture incomplete for {p['pane_id']}")
            if "pager_report" in p and not (root / p["pager_report"]).is_file():
                raise RuntimeError(f"Saved pager report absent for {p['pane_id']}")
        for group, match in actions:
            if not match and group[0]["pane_id"] not in blocked:
                validated_layout(group)

        live_sessions = {p["session_name"] for p in live}
        selection, result = {}, {}
        sessions = {s["session_name"]: s for s in saved["sessions"]}
        for group, match in actions:
            first = group[0]
            if match:
                result.update({key: {"pane": p["pane_id"], "reused": True} for key, p in match.items()})
                continue
            if first["pane_id"] in blocked:
                continue
            name = first["session_name"]
            index = int(first["window_index"])
            current = tmux.panes()
            newly_live = {
                entry["codex"]["id"] for entry in group if "codex" in entry
                and any(p["pane_current_command"] == "codex" and len(thread_prefix(p)) >= 24
                        and entry["codex"]["id"].startswith(thread_prefix(p)) for p in current)
            }
            if newly_live and not layout_only:
                blocked[first["pane_id"]] = sorted(newly_live)
                continue
            occupied = {int(p["window_index"]) for p in current if p["session_name"] == name}
            if index in occupied:
                index = max(occupied | {int(p["window_index"]) for p in saved["panes"] if p["session_name"] == name}) + 1
            options = ["-d", "-P", "-F", "#{window_id}\t#{pane_id}", "-n", first["window_name"], "-c", first["pane_current_path"]]
            command = shlex.join(pane_command(root, first, layout_only))
            if not occupied:
                s = sessions[name]
                width = s["session_width"] or first["window_width"]
                height = s["session_height"] or first["window_height"]
                output = tmux.run("new-session", *options, "-s", name, "-x", width, "-y", height, command)
                tmux.run("set-option", "-t", name, "base-index", s["effective_base_index"])
            else:
                output = tmux.run("new-window", *options, "-t", f"{name}:{index}", command)
            window, pane = output.split("\t")
            tmux.run("set-option", "-w", "-t", window, "@tmux_reboot_source", window_marker(root, group))
            tmux.run("set-option", "-w", "-t", window, "automatic-rename", "off")
            tmux.run("set-option", "-w", "-t", window, "pane-base-index", first["effective_pane_base_index"])
            if int(tmux.run("display-message", "-p", "-t", window, "#{window_index}")) != index:
                tmux.run("move-window", "-d", "-s", window, "-t", f"{name}:{index}")
            mapping = {first["pane_id"]: pane}
            for p in group[1:]:
                command = shlex.join(pane_command(root, p, layout_only))
                mapping[p["pane_id"]] = tmux.run(
                    "split-window", "-d", "-P", "-F", "#{pane_id}", "-t", pane,
                    "-c", p["pane_current_path"], command,
                )
            layout = copy.deepcopy(validated_layout(group))
            for leaf in layout_leaves(layout["L"]):
                leaf["I"] = mapping[leaf["I"]]
            tmux.run("select-layout", "-t", window, json.dumps(layout, separators=(",", ":")))
            active = next(p for p in group if p["pane_active"] == "1")
            tmux.run("select-pane", "-t", mapping[active["pane_id"]])
            if name not in live_sessions and first["window_active"] == "1":
                selection[name] = window
            result.update({key: {"pane": value, "reused": False} for key, value in mapping.items()})
        for window in selection.values():
            tmux.run("select-window", "-t", window)
        receipt = {"snapshot": str(root), "layout_only": layout_only, "routes": result, "blocked": blocked}
        if not layout_only:
            write_json(root / "recovery-routes.json", receipt)
        return receipt


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=Path.home() / ".local/state/tmux-reboot")
    parser.add_argument("--socket", type=Path, help="Explicit tmux socket path")
    actions = parser.add_subparsers(dest="action", required=True)
    save_action = actions.add_parser("save")
    save_action.add_argument(
        "--exclude-window", action="append", default=[], metavar="WINDOW_ID",
        help="Omit an exact tmux window ID containing one resolved Codex pane (repeatable)",
    )
    for action in ("plan", "restore"):
        sub = actions.add_parser(action)
        sub.add_argument("--snapshot", type=Path)
        if action == "restore":
            sub.add_argument("--idle", action="append", default=[], metavar="UUID")
            sub.add_argument("--layout-only", action="store_true", help="Create shell placeholders on a fresh test socket")
    args = parser.parse_args()
    tmux = Tmux(args.socket, getattr(args, "layout_only", False))
    try:
        if args.action == "save":
            home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).expanduser().resolve()
            out = save(tmux, args.state_dir.expanduser(), home, args.exclude_window)
        else:
            root = (args.snapshot or args.state_dir / "latest").expanduser().resolve(strict=True)
            saved = json.loads((root / "manifest.json").read_text())
            changed = saved["boot_id"] != boot_id()
            if args.action == "restore":
                if args.layout_only and (not args.socket or args.socket.exists()):
                    raise RuntimeError("--layout-only requires an explicit, unused socket path")
                if not args.layout_only and not changed:
                    raise RuntimeError("Boot ID has not changed; live sessions left untouched")
                out = restore(tmux, root, saved, set(args.idle), args.layout_only)
            else:
                _, planned = plan(tmux, root, saved)
                out = dict(snapshot=str(root), boot_changed=changed, gaps=saved.get("gaps", []), windows=[
                    dict(name=group[0]["window_name"], session=group[0]["session_name"],
                         reused={p["pane_id"]: p["pane_title"] for p in match.values()},
                         missing=[] if match else [p.get("codex", {}).get("id") for p in group])
                    for group, match in planned
                ])
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
