# Goop

An Omarchy plugin: a Quickshell overlay (`shell/`) plus a stdlib Python daemon (`daemon/`). Plugin id `io.github.magonox.goop`.
**Read `docs/DEVELOPMENT.md` first**: architecture, decisions and the gotchas that cost time. The plan is `docs/BACKLOG.md`; history is `CHANGELOG.md`.

## Commands
- Reload after editing QML or Python: `bin/goopctl reload`. A changed bar widget, IPC function or manifest needs `omarchy-restart-shell`.
- Tests (stdlib only, no hardware): `python3 -I -m unittest discover -s daemon/tests`
- Logs: `quickshell log -p /usr/share/omarchy/shell | grep -i goop`; tool-call audit: `~/.cache/goop/audit.log`
- Do not run `quickshell -n -p shell` while the plugin is enabled: two overlays.

## Rules
- Never load Qt Quick 3D or other heavy GPU toolkits inside the Omarchy shell; it crashed the whole shell once. Run them as a separate process (`shell/explainer3d/`).
- No symlinks inside the plugin folder (`omarchy plugin validate .` must pass); the voice venv lives in `~/.local/share/goop`.
- All safety rules live in `daemon/goop/actions.py`; the access switch is `daemon/goop/access.py`. Add new acting tools to `access.ACTING`.
- Anything written under `~/.cache/goop` uses `daemon/goop/private.py` (folders 0700, files 0600): it holds private questions and screenshots.
- Tests must stay hermetic: patch `goop.config.load`, never read the developer's real config.
- Do not `pkill -f <pattern>` from a command containing that pattern; use `pgrep -x quickshell`.
- Visual tests and screenshots go on an empty workspace; a screenshot can capture whatever else is on screen.

## Workflow
Pick a backlog item, build it with tests, add a line under *Unreleased* in `CHANGELOG.md`, commit with the item ID first (`V1: wobbly outline`), then remove it from the backlog.
