# Development handoff

State as of 2026-10-26. Everything below was built and verified live on an Intel i7-8559U laptop (Omarchy, Hyprland 0.56.2,
Quickshell 0.3.2, single 2x display).

## Run and develop

Goop is an **Omarchy plugin** (`manifest.json`: kind `overlay`, `keepLoaded: true`), so it starts with the Omarchy shell.

- Dev checkout lives in `~/ai_apps/goop`, symlinked into `~/.config/omarchy/plugins/io.github.magonox.goop` (Omarchy follows the symlink).
- After editing QML or Python: `bin/goopctl reload` (= `omarchy-shell shell rescanPlugins`). Python daemon scripts are started
  fresh per request, so most daemon edits apply immediately; the long-lived ones (`tts_server.py`, `cursor.py`) need a reload.
- Full restart, same as login: `omarchy-restart-shell`. Goops are ephemeral: after a restart the first window gets one again.
- Tests: `python3 -I -m unittest discover -s daemon/tests` (70, stdlib only, no hardware).
- Standalone (outside the plugin system): `quickshell -n -p shell`. Don't run it while the plugin is enabled: you get two overlays.
- Anything written under `~/.cache/goop` goes through `daemon/goop/private.py` (`makedirs`, `open_file`): the folder is `0700` and files `0600` because they hold the user's questions, answers and screenshots. A plain `os.makedirs` or `open(..., "w")` there would be world-readable. Shell and `bin/` scripts use `mkdir -m 700`.
- Logs: `quickshell log -p /usr/share/omarchy/shell | grep -i goop`. Audit of tool calls: `~/.cache/goop/audit.log`.
- Voice runtime is outside the repo (plugins may not contain symlinks, and venvs do): `setup.sh` -> `~/.local/share/goop/{venv,voices}`.

**Gotcha: Omagen.** It rewrites `~/.config/omarchy/shell.json` on every theme change and drops third-party plugins. The user's
hook `~/.config/omarchy/hooks/theme-set.d/zz-shell-overrides.sh` re-adds `io.github.magonox.goop` (a `jq` line next to `shawn.idle`). Without
it the day/night theme timer would switch goop off at sunset.

## Bar button and settings panel

- `shell/GoopPanel.qml` is the manifest's `barWidget` entry (a `Panel` from `qs.Ui`: bar button + `KeyboardPanel` popup). The overlay
  (`Goop.qml`) and the panel are separate components in the same plugin.
- **They cannot see each other.** Third-party plugins only get scoped `PluginBarApi` / `PluginShellApi` facades (no `panelLoaders`),
  so they communicate through files: the overlay writes `~/.cache/goop/status.json` (debounced, only when the state really changes);
  the panel watches it. Settings flow the other way through `~/.config/goop/config.json` (`daemon/settings.py`, watched by the overlay).
- Open it without a click: `omarchy-shell io.github.magonox.goop open` (or `close`). It dismisses itself after a few seconds without interaction.
- **Hot reload only covers the overlay's visuals.** A changed bar widget, a new IPC function or a manifest change needs
  `omarchy-restart-shell` (about 2 s, same as login).
- Placing the widget on a bar that already lists the plugin: `omarchy plugin disable io.github.magonox.goop && omarchy plugin enable io.github.magonox.goop`
  (`omarchy bar put` skips a plugin it thinks is already placed). The user's theme hook re-adds both the plugin and the bar button.
- Screenshots of the screen can include whatever the owner is doing: crop tightly when checking visuals.

## Architecture

```
shell/Goop.qml        overlay: goops, peel/drop, bubbles, quick replies, approval cards, ask box, mouth bar, voice client
shell/Eyes.qml        eyes: personality from a seed, blink, gaze, moods (idle/startled/thinking/happy/error)
daemon/state.py       window geometry + pending approvals, polled by the shell every 250 ms
daemon/drop.py        hit-test the window under the cursor, build its context packet
daemon/agent.py       one question about one window -> provider -> JSON-lines events (start/thinking/text/tool_use/done/error)
daemon/mcp_server.py  stdio MCP server exposing goop/tools.py for ONE window (fixed by env GOOP_WINDOW)
daemon/tts_server.py  warm Piper process; speaks sentence by sentence, emits mouth levels
daemon/cursor.py      cursor position stream for gaze
daemon/goop/          adapters/ (terminal, folder), agent/ (provider interface + claude), tts/, tools.py, actions.py (all safety
                      rules, pure and tested), approvals.py (file handshake with the shell), config.py, hypr.py, ...
```

Flow of a question: click goop -> ask box -> the shell starts `agent.py --stdin` and writes the question to its stdin as one JSON line (never on the command line: argv is world-readable in `/proc`, and `claude -p` gets its prompt on stdin for the same reason) -> `agent.py` builds a packet, writes an MCP config, runs `claude -p` (prompt on stdin)
-> Claude calls tools through `mcp_server.py` -> acting tools block on an approval card (`approvals.py`) -> events stream back ->
bubble, mood, voice. Sessions resume per goop (`--resume`), so "yes, keep going" has context.

## Decisions worth remembering

- **Access level is the one "may I?" switch** (`goop/access.py`); tools, tool lists and the prompt all consult it. Add new acting tools to
  `access.ACTING`. Tests must stay hermetic: patch `goop.config.load` instead of reading the developer's real config.

- **Tools live behind MCP**, with one safety model for every provider. Claude's own Bash/Edit/Write stay disabled; Read/Glob/Grep
  are only on for real project windows. Outside projects it uses `read_file`/`list_files` (scoped to the window's folder).
- **TTS: Piper `en_US-libritts_r-medium`**, chosen by benchmark on this CPU (`docs/tts-benchmark/`): first audio ~70 ms, ~25x
  real time. Kokoro was too slow (~1.6 s), Kitten/Supertonic fine but not better. Speed 0.94, 220 ms sentence pauses.
- **Replies are short on purpose** (about 60 words, spoken style); a longer explanation ends in a question and the bubble shows
  Keep going / Enough pills.
- **Safe-command allowlist** (`actions.is_safe_command`): `ls cd pwd du df whoami uname uptime free`, `git status|log`, plain words only.
  The prompt line is cleared with Ctrl+U before typing so half-typed text can't merge into a command.

## Gotchas that cost time

- **Never load Qt Quick 3D (or any heavy GPU toolkit) inside the Omarchy shell.** It crashed the whole shell once (assertion in Quick 3D's renderer).
  Run it as its own process (`shell/explainer3d/`, started with `goopctl explain3d`). A plugin shares the shell's process: its bugs are the bar's bugs.
- **Visual tests on an empty workspace,** or the screenshots capture the owner's live screen: `hyprctl dispatch 'hl.dsp.focus({ workspace = "9" })'`
  and back. Run separate-process tests with `QS_DISABLE_CRASH_HANDLER=1 quickshell -n -p <dir>`.
- Do not `pkill -f <pattern>` from a shell command whose own text contains the pattern: it kills itself (exit 144). Find pids with `pgrep -x quickshell`
  and read `/proc/<pid>/cmdline`.

- Hyprland 0.56 is Lua-configured: `hyprctl dispatch 'hl.dsp.focus({ window = "address:0x.." })'`; `hl.dsp.cursor.move({x=,y=})`.
  `hypr.focus_window` falls back to the classic dispatcher for older versions.
- Never hide a drag source mid-drag (Qt cancels its mouse grab). Never resize a layer surface per keystroke (flicker): keep it
  fixed and resize an inner item. An exclusive-keyboard layer is a modal in Hyprland: click-away needs a full-screen transparent
  exclusive surface with a MouseArea behind the box. `follow_mouse` makes on-demand keyboard focus unusable.
- Ghostty runs all windows under one pid: windows are mapped to shells by title (Claude Code titles start with a spinner glyph;
  an idle shell's title is `~`) and the result is `high` or `medium` confidence.
- A tool that raises an unexpected error must not kill the MCP server: `tools.call` converts it to a `ToolError`.
- Paths: the QML finds its own directory with `Qt.resolvedUrl("Goop.qml")`; `Quickshell.shellDir` would be Omarchy's.

## What is tracked where

- **Plan:** [`BACKLOG.md`](BACKLOG.md): prioritized items with IDs, decisions needed, ideas.
- **History:** [`../CHANGELOG.md`](../CHANGELOG.md) and `git log` (commit messages start with the backlog ID).
- **Publishing facts:** [`PUBLISHING.md`](PUBLISHING.md).
- **Evidence for decisions:** `tts-benchmark/`.
- Verified live so far: a real reboot, the file-sort flow end to end, the OpenAI-compatible provider against a fake server and through
  `agent.py` (not yet against a real remote model: BACKLOG A1).

## Publishing and releases (details in PUBLISHING.md)

- The repo is public (`github.com/Magonox/omarchy-goop`) and listed on the Omarchy plugin marketplace. MIT license, the permanent id `io.github.magonox.goop` (renaming it would orphan every user's settings and the listing), author in `manifest.json`.
- The listing is bound to one commit. Moving `main` past it needs a new "Verify" issue on `omacom/omarchy-plugin-marketplace`, and a reviewer may read the change again. Check the issue before any push to `main`. Work goes on a branch and a pull request; CI (`unit`, `manifest`) must pass.
- Before a release run `omarchy plugin validate .` (no symlinks inside the plugin folder; the venv is kept outside for that reason) and the tests.
- Piper (GPL-3.0) is installed by `setup.sh` from PyPI, not bundled; voices have their own licenses.
- Publishing, pushing, merging and filing the verify issue are outward-facing: the owner says yes first.

## Looking at 3D lessons (visual loop)
`bin/goop-snap lesson.json [--times auto|5,20,45] [--out DIR]` renders a lesson to pictures plus a labelled contact sheet (`sheet.png`) without touching a real screen: it makes a
throwaway virtual monitor with `hyprctl output create headless`, starts the real lesson window there (`GOOP_OUTPUT`, `GOOP_CLOCK_FILE` step the clock), captures only that monitor with
`grim -o`, and removes it again. Use it after every change to the 3D code: read the sheet, fix what looks wrong, render again. `--times auto` takes the middle of each step and the finale second by second.
The bar and wallpaper of the Omarchy shell appear on the virtual monitor too; they are not part of the lesson. Plain `qml6` with `QT_QPA_PLATFORM=offscreen` does not draw 3D (blank picture), and a second
headless Hyprland did not start here, so this is the way. Needs Hyprland, grim, quickshell, qt6-quick3d, ImageMagick and deno.

