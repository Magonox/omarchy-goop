# Goop

**A small gooey creature that lives on your windows.** Click it, then *talk* or *type*: it looks at what's in that window and helps. It can explain a web page with a **3D model it builds for you**, read your terminal, sort your files (with your OK), and answer out loud.

An [Omarchy](https://omarchy.org) plugin: a Quickshell overlay and a small Python daemon. Everything about voice runs on your machine.

<p align="center">
  <img src="docs/media/teardown.gif" alt="A goop explaining how a monster truck works: the truck comes apart, snaps back together and drives off" width="720">
  <br><em>A 3D lesson built by Goop: it comes apart to explain each part, snaps back together and drives off.</em>
</p>

## What Goop can do

| | |
|---|---|
| **Talk or type** | Click a goop, then press **Talk** (microphone) or **Type** (pencil). Your words show for a moment before they are sent, so you can fix them. |
| **Understand the window** | A terminal (shell, project, git state), a file manager (folder and files), a web page in Chromium (the real text) or anything else (a screenshot it takes itself). |
| **Build 3D lessons** | Reading about how something works? Goop builds a narrated 3D model, takes it apart one part at a time, and puts it back together. About a minute to build. |
| **Act only with your OK** | Typing a command or moving files shows a card with exactly what will happen, and moves can be undone. You choose how careful it is. |
| **Speak** | An on-device voice, a different one for each goop. Nothing is recorded or sent anywhere. |
| **Live on every window** | Drag a goop onto another window to peel off a copy. The overlay follows the monitor you are using. |

## See it

<table>
  <tr>
    <td width="50%"><img src="docs/media/talk.gif" alt="Click a goop, press Talk and ask a question out loud"><br><b>Say it, don't type it.</b> Click a goop, press Talk and speak.</td>
    <td width="50%"><img src="docs/media/voice.gif" alt="The goop answers in its own voice after reading the project files"><br><b>It talks back.</b> It read the real project files to answer.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/media/drag.gif" alt="Dragging a goop onto another window peels off a copy"><br><b>Drag it, now there are two.</b> One goop per window, each with its own voice.</td>
    <td width="50%"><img src="docs/media/threed.gif" alt="A 3D model of a monster truck built for a lesson"><br><b>Ask for it in 3D.</b> A card asks first, then the lesson builds and plays.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/media/approve.png" alt="A card lists the files Goop wants to move, with the buttons No, don't and Yes, do it"><br><b>Nothing moves until you say so.</b> Every action asks first and can be undone.</td>
    <td width="50%"><img src="docs/media/setup-4.png" alt="The setup card: how careful should Goop be, and 3D lessons"><br><b>You choose how careful it is</b> in the setup card (see Install).</td>
  </tr>
</table>

*Recorded from the real thing.*

## Install

```bash
omarchy plugin add https://github.com/Magonox/omarchy-goop.git --enable
```

The **setup card opens by itself** the first time a goop appears. It is written for the grown-up who sets Goop up. One button, bottom right, moves you on:

1. **Hi! I'm Goop.** What Goop is: an AI, which can be wrong.
2. **Choose the AI.** Claude, or an AI on this computer (experimental). Then one button per step, to install, sign in or start, download, and **Test it**. Optional extras come last.
3. **Give Goop a voice.** Download the voice, hear Goop, and try your microphone.
4. **You're in charge.** How careful Goop should be, whether a child will use it, and 3D lessons.
5. **Let's try Goop!** Ask it something, practise saying no on a pretend card, and watch a ready-made 3D lesson.

<table>
  <tr>
    <td width="50%"><img src="docs/media/setup-1.png" alt="Setup card, page 1: Hi! I'm Goop."><br><b>1. Hi! I'm Goop.</b> What Goop is.</td>
    <td width="50%"><img src="docs/media/setup-2.png" alt="Setup card, page 2: Choose the AI"><br><b>2. Choose the AI</b> Claude, or an AI on this computer.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/media/setup-3.png" alt="Setup card, page 3: Give Goop a voice"><br><b>3. Give Goop a voice</b> Hear Goop and try your microphone.</td>
    <td width="50%"><img src="docs/media/setup-4.png" alt="Setup card, page 4: You're in charge"><br><b>4. You're in charge</b> How careful Goop is, and 3D lessons.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/media/setup-5.png" alt="Setup card, page 5: Let's try Goop!"><br><b>5. Let's try Goop!</b> Ask, practise saying no, watch a lesson.</td>
    <td width="50%"></td>
  </tr>
</table>

Installing a program needs your password: you type it into a terminal window that Goop never reads. **Skip setup** closes the card at any point, and **Run setup again** in the bar popup (the ghost icon) brings it back.

### What it needs

| | |
|---|---|
| **Required** | Omarchy with Hyprland, `grim`, and an AI: the [Claude Code](https://claude.com/claude-code) CLI (`claude`, signed in), or an experimental AI on this computer. The setup card can install either. Claude is paid, for adults (18+), and accounts cannot be shared. |
| **Voice and talking** (optional, **Get the voice** in the setup card) | `python3` and about 450 MB: the voice (about 75 MB) and the speech recognizer (about 140 MB) plus their libraries, in a private folder `~/.local/share/goop`. Needs `paplay` and `parecord` (PipeWire's pulse layer, already on Omarchy). |
| **3D lessons** (optional, Claude only) | `sudo pacman -S qt6-quick3d deno`. `deno` runs the model's shape code in a sandbox with no file, network or process access. |
| **AI on this computer** (optional, experimental) | Ollama and a download of about 2 GB. It is slower, can get things wrong, and has no 3D lessons. |
| **Typing into terminals, reading PDFs** (optional) | `wtype`, `poppler` (`pdftotext`) |
| **Reading web pages** (optional) | Chromium, plus one command: `bin/goop-install-pagereader` (below) |

`omarchy plugin validate .` passes, and the **Setup** list in the bar popup shows which of these you have and the fix for each one you do not.

## Using it

| Do this | To get this |
|---|---|
| Click a goop | **Talk** and **Type** buttons appear beside it. |
| Talk | Speak; about a second of quiet ends the question. Your words show with a bar running down, then it is asked. Type or click to edit instead. |
| Type | A small box opens. Enter sends, Esc closes. |
| Drag a goop onto another window | A copy peels off with its own color and voice. |
| Press **Yes, do it** on a card | The action runs. **No, don't**, or ignoring it for 90 seconds, means nothing happens. |
| Press **Undo** after files were moved | They go back. The button stays for ten minutes. |
| Press **Stop** under a goop | It stops working on the question. A question also ends by itself after three minutes of the AI working. |
| Press **Fix it** under an error | The setup card opens where the AI is connected. |
| Ask for a model: *"explain how this page works with a 3D model"* | A card asks first, then the lesson builds and plays, narrated. **Close lesson** (top right of it) or `bin/goopctl explain3d stop` ends it. |
| Click the ghost icon in the bar | Turn Goop off or on, **Bring my goop here**, and settings: animations, voice, talking, access level, young user, 3D lessons, agent, a setup checklist. |

`bin/goopctl` talks to the running goop: `list`, `say <addr> "..."`, `speak`, `mute`, `hush`, `explain3d <name>`, `config get|set`.

## For learning and teaching

Goop is good at *explaining how things work*, for yourself, a class or a curious friend.

- **Lessons in plain words.** Ask "how does a hot air balloon rise?" and it builds a narrated 3D model, pitched at about a ten-year-old's level: the finished machine, taken apart one part at a time with everyday comparisons, then put back together to do its job.
- **No typing needed.** Click the goop and press **Talk**. Speech runs on the computer and nothing is recorded.
- **Calm when you want it.** Choose **Look only** in the setup card or bar panel, so Goop can see and explain but never change anything, and leave 3D lessons on **On: ask me first** so you approve each one.
- **Good for a projector.** Ask about whatever is on screen and let the model explain it to the room.

## Privacy and permissions

**What leaves your computer.**
- **Your agent.** When you ask, Goop sends the question and that window's context (the terminal's project and recent output, the folder listing, the page text, or a screenshot) to the AI you chose, the same as if you had pasted it yourself. With Claude that is your **Claude Code CLI**; with an AI on this computer it stays on this computer. Goop never looks at a window in the background.
- **3D lessons.** After you approve a card, the topic and a short summary of the page go to a Claude model that plans the lesson (about 20 to 40 cents on the API, or counted against your plan). Set **3D lessons: Off** and nothing is ever sent for this.
- Nothing else. There is no telemetry, no account, no server of ours.

**Voice.** Speaking (Piper) and listening (Moonshine) run on your CPU. The microphone opens only while you are talking, is never recorded to disk, and its audio is never sent anywhere.

**Young user** (setup card or panel, off by default) tells the AI the person may be a child: simple words, child-suitable content, no personal details, ask a grown-up. It guides the AI but is not a content filter or a parental lock, and anyone at the computer can switch it off.

**Access level** (setup card or panel): *Ask first* (default) shows a card before any action; *Ask for everything* adds a card before anything in a window (page text, file names, project notes) is sent, and for every file read, folder listing and screenshot; *Look only* cannot change anything. A privacy block list (password managers, anything titled "bank", "password"...) is never read or captured.

**The page reader (Chromium extension).** It needs permission to read pages (`tabs`, `scripting`, access to all sites) because Chromium offers no narrower way to read the page you ask about. It does nothing until a goop asks for the page you are on, sends that one tab's text to Goop over a private socket on this computer, and keeps nothing. It is off in incognito windows. Read its entire source in `browser/pagereader/` (one 62-line script). The installer adds it to the `--load-extension` list in `~/.config/chromium-flags.conf` (after backing that file up) and writes a native-messaging host file. Remove it with `bin/goop-install-pagereader --uninstall`.

**Files Goop writes:** `~/.config/goop/` (settings), `~/.local/share/goop/` (voice and the Python environment), `~/.cache/goop/` (logs, screenshots, saved conversations, built lessons; safe to delete). Everything in `~/.cache/goop/` can contain what you asked and what was on your windows, so Goop keeps that folder readable by you only (folders `0700`, files `0600`) and tightens an older, more open folder the next time it writes.

## Choosing the agent

Choose it on page 2 of the setup card: **Claude** (the default; 3D lessons need it), or **an AI on this computer** through Ollama. Other online services and LM Studio are marked "coming soon" there because they have not been tried for real.

**An AI on this computer is experimental** (Ollama, LM Studio): replies may be slow or wrong, there are **no 3D lessons**, and Goop asks it not to think, to keep replies to 800 tokens and to use temperature 0.2 (change with `reasoning_effort`, `max_tokens`, `temperature` in its entry; `null` leaves one out). For Ollama it makes a `goop-...` copy of the model with room for 16384 tokens.

**By hand:** `python3 daemon/connect.py choices` lists the named choices and which local programs are running, and `connect.py use <name>` tests one and switches only if it answers (a key goes in on stdin with `--stdin`). Or write the entry yourself: add any **OpenAI-compatible** endpoint (OpenAI, xAI Grok, Gemini's compatible endpoint, Ollama, LM Studio, OpenRouter, Groq, Together...) to `~/.config/goop/config.json`:

```json
{
  "provider": "grok",
  "providers": {
    "grok":   { "base_url": "https://api.x.ai/v1", "model": "<model id>", "api_key_file": "~/.config/goop/keys/xai", "vision": true },
    "ollama": { "base_url": "http://localhost:11434/v1", "model": "<model id>" }
  }
}
```

- **Keys never go in the config.** Use `api_key_file` (a file containing only the key; `chmod 600` it; takes effect immediately) or
  `api_key_env` (a variable in `~/.config/uwsm/env.d/*`; needs a re-login). A local server like Ollama needs neither.
- `vision: true` only if the model can read images; otherwise the goop uses text context instead of screenshots.
- The model must support **tool calling**. Tools, approval cards and every safety limit are the same for every provider.
- Check setup: `python3 daemon/providers.py` (what is ready) and `python3 daemon/providers.py --test grok` (sends one tiny request).
- A conversation is remembered per goop for a week (`~/.cache/goop/sessions/`), so "yes, keep going" works with any provider.

## Animations and performance

Goops cost about 7% of one CPU core in the default **Full** mode (liquid wobble, drips), 1.7% in **Reduced** (plain round, still blinking) and 1% in **Off**. Pick a level in the bar panel on an older machine. The speech recognizer holds about 400 MB while loaded and lets go three minutes after you last used it; a playing 3D lesson uses about 10% of a core and 260 MB.

## Configuration

Everything in the panel and the setup card is saved to `~/.config/goop/config.json` and applies instantly. Other keys: `tts.speed`, `stt.model` (`tiny`, `small`, `medium`), `stt.auto_send_ms`, `question_timeout` (seconds the AI may work on one question, 180 by default; time a card waits for you does not count), `explain_model`, `explain_part_effort`, `deny_classes`, `deny_title_regex`. `bin/goopctl config get [key]` and `config set <key> <value>` read and write it.

## Troubleshooting

| | |
|---|---|
| Goop says the AI is not installed or not signed in | Press **Fix it**, or **Run setup again** in the bar popup, and use the buttons on page 2. |
| No voice / no Talk button | Setup card, page 3: **Get the voice**. Check that talking is switched on in the bar popup. |
| A web page is only read by screenshot | Run `bin/goop-install-pagereader` and **restart Chromium**. |
| 3D lessons say they need something | `sudo pacman -S qt6-quick3d deno`. |
| Goop disappears after a theme change | Some theme tools rewrite `~/.config/omarchy/shell.json` and drop third-party plugins; re-add `{"id": "io.github.magonox.goop"}` to `.plugins` in your post-theme hook (see `docs/DEVELOPMENT.md`). |

## Uninstall

```bash
bin/goop-install-pagereader --uninstall      # only if you installed the page reader
omarchy plugin remove io.github.magonox.goop
rm -rf ~/.local/share/goop ~/.cache/goop ~/.config/goop
```

## Development

See [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md). Tests (no GPU, audio or network needed): `python3 -I -m unittest discover -s daemon/tests`. Roadmap: [`docs/BACKLOG.md`](docs/BACKLOG.md). Changes: [`CHANGELOG.md`](CHANGELOG.md).

## Third-party software

Goop's own code is MIT. `setup.sh` installs these into a private folder on your machine; none of them is bundled or redistributed by Goop:
**Piper** text-to-speech (GPL-3.0-or-later) with the default voice trained on LibriTTS-R (CC BY 4.0), **Moonshine** speech recognition and its English models (MIT), and `onnxruntime` and `numpy` (permissive). The optional `deno` (MIT) and `qt6-quick3d` (LGPL) come from your package manager.

## License

[MIT](LICENSE). Goop's page reader and 3D lessons were shaped by ideas from [Teardown](https://github.com/elvarofficial/teardown) (MIT).
