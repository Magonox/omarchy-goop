# Changelog

Format: [Keep a Changelog](https://keepachangelog.com). Versions follow the manifest `version`.
Work is planned in [`docs/BACKLOG.md`](docs/BACKLOG.md).

## [Unreleased]

### Fixed
- W1 (part), Q5: **plain error messages.** Instead of "oops: " and raw text that faded after eight seconds, a goop says what happened in a plain sentence (spoken too, if the voice is on) and keeps it until you press **OK**. When the setup card can help (not signed in, not installed, no key, cannot reach the AI) there is a **Fix it** button that opens its check page. The raw text is kept in `~/.cache/goop/last_error.txt` (owner-only). An unexpected crash now says something instead of nothing. Online services and local servers run their own free check when a question fails, so a server that is not running, a missing key or a half-finished setup is named as such; no message asks for a typed command.
- W1 (part): **the setup check says whether the AI is really ready.** Before, finding a program called `claude` was enough, so a signed-out computer showed everything as fine. Now Claude's sign-in status is asked (only the yes/no is read), other services and local servers must be reachable and accept their key, and the setup card has a **"Test it"** button that asks the model one word and reports the result in a plain sentence (`daemon/readiness.py`).
- W1 (part): **a goop and the setup card no longer need a window.** On a screen with nothing open, a goop waits at the top and says to open a window; the setup card opens (and "Run setup again" works) with no windows. New **"Bring my goop here"** button in the bar popup (`goopctl bring`): a goop on another workspace comes to the window you are using, or wiggles if one is already on screen. Needs `omarchy-restart-shell`.

### Security
- K4: **"Young user" setting** (`young_user`, off by default; a switch in the setup card and the bar popup). The agent, whatever the provider, is told the person may be a child: simple words, child-suitable content, point to a trusted grown-up when something is wrong, no personal details, no buying or accounts. It is guidance to the model, not a filter or a lock.
- K3: **what is in a window follows the access setting and the privacy block list.** With "Ask for everything", page text, file names, project notes and history are sent only after a card (saying no sends just the question and the window's name, and Goop does not look again for that question; the card names the folder once, as `~/…`), other terminals' folders and session records are left out, and reading the window again or listing a folder asks too; Claude is not run inside the project folder then, since it reads the project's notes by itself. With file reading off or set to ask, the notes file no longer goes along. The block list now also checks a web page's own title and address when the question is sent and before a screenshot. Dropping a goop on a window no longer takes a picture.
- K2: **safer file moves.** The home folder (or anything containing it) and hidden folders cannot be rearranged, hidden files cannot be moved and nothing can be renamed into a hidden file, a folder found by name counts as uncertain when the search gave up early, and the card shows the full folder path. After a move an **Undo** button appears beside the goop for ten minutes (`daemon/undo.py`); it needs no model.
- K1: **the approval card shows everything, in plain words.** Every file of a move or undo is listed (the list scrolls; before, only the first 14 were sent and 12 lines drawn), a sentence says what the action means, risky commands get a "Careful!" warning (`daemon/goop/risk.py`, a list of common dangers, not a guarantee), the card's heading is capped so a long window title cannot push the buttons off the screen, "No, don't" is the prominent button, and "Yes, do it" only works a moment after the card appears. Card text is drawn as plain text.
- L8: a model sheet can no longer use up memory before it is refused. The vertex limit is charged while shapes and `radial` copies are built (not measured afterwards), all components of a lesson share a limit of 200,000 vertices, and no component past the 24-part limit is built. `daemon/tests/test_vertex_budget.py`.

### Added
- `SECURITY.md` (how to report a vulnerability privately, what counts, what Goop sends where) and GitHub issue templates (bug report asking for the `daemon/doctor.py` output and redacted logs, idea or feature request including the 3D topic, a link to the private security route). `CONTRIBUTING.md` points to both.
- **Gear links.** In a model sheet only the driver of a mechanism has a real period; every part it drives gives just its axis and pivot, and `links` say how it is driven: `mesh` (gears touching, at a connection point), `chain` or `belt` (same way round, with a ratio), `shaft` (turn as one). Speeds and directions are worked out from the geometry (`blueprint._links`): at the point where two gears touch both surfaces must move together, which gives the right direction for side-by-side gears, crown wheels and pinions alike, and the speed from the two radii. Turning one part of a train turns all of it. Mistakes (no contact point, a driven part given its own speed, a chain without a ratio, a part nothing drives) go back to the model as sentences. The prompt asks for one driver, links, gear teeth (radial boxes) and a cutaway when gears are explained.
- **What a step points at can always be seen.** When a step labels or highlights a part, anything between the camera and that part (a truck body around its engine, a big wheel in front of small gears) turns see-through for that step, worked out from the camera position (`timeline._eye`, `_segment_hits`).
- **3D lessons in the app use the model sheet, with a router.** New setting `explain_method` (default `auto`). The lesson builder (`explain_run.py`) first asks for a model sheet of the whole object; the sheet prompt itself is the router: for a topic that is not a physical object (a process, signals, a living thing, an idea) the model answers `{"route": "diagram"}` in a few seconds (wifi 6 s, digestion 3 s, checked live) and the builder uses the outline method with its network and step layouts. If a sheet cannot be made after its repairs, the outline method is tried too, so a lesson still appears. A sheet lesson opens complete (about a minute or more, no early start). `explain_method: outline` keeps the old behaviour. A sheet needs no deno, so lessons work without it in `auto`. `daemon/tests/test_explain_route.py`.
- **Model sheet (prototype): `plan_lesson.py --sheet`.** One model call draws the whole finished object as a sheet (design in `docs/design/3d-model-sheet.md`): components built from features (box, beam, cylinder, tube, ring, revolve incl. hollow bodies, sphere, band, radial copies) in one shared frame, each stating its extents in the front, side and top views, plus the points where components connect, real spin periods, and the narration. Code builds every component (`goop/explainer/solids.py`), checks the sheet's own claims (views against features, connection points on both components, no floating parts) and sends exact sentences back for repair; components get their way out for taking apart by sliding their box along the six axes (`layout.explode: "free"`); a part with a spin turns about its own pivot at its real rate (hands of a watch, with a lesson timelapse). Tried on a chair (first attempt, 16 components, 63 s) and an analog wristwatch (11 components, hollow case, hands turning clockwise at 1 : 12 : 720); both pass all 14 scene invariants. Fixtures `chair-sheet` and `watch-sheet`, `daemon/tests/test_sheet.py`. Not in the in-app builder (`explain_run.py`) yet.
- **Joints and members for frames.** A blueprint lesson can name its joints (points in the machine frame) and draw every tube, rod or bar as a `member` part that runs from one joint to another, so tubes always meet where the real ones do; a part can sit at a joint by naming it in `at`. Members are made in code (`daemon/goop/explainer/members.py`, rounded tubes), cost no model call, and the planner prompt requires them for anything tubular (bicycle frames, forks, towers, cranes). The first bicycle built this way is a connected diamond frame with stays, fork, bars, saddle and chainring; before, the frame tubes did not meet and the crank floated. `daemon/tests/test_members.py`, fixture `bicycle-joints`.
- Labels: pill positions are computed in `lesson.js` from the camera numbers (`project`), not by Qt's scene-to-screen mapping (which lags the camera by a frame), and pills that would cover each other are lifted apart (`spreadLabels`). A label appears once the camera has settled. New invariants: `labels_in_picture`, `labels_dont_overlap`.
- Camera: a shot now frames every part the step labels, highlights or reveals (up to eight), fitted to the 34 degree field of view with room above for the label text, and never closer than 60% of the way out to the whole-model shot.
- `bin/goop-snap`: renders a 3D lesson to pictures and a labelled contact sheet on a throwaway virtual monitor (nothing on a real screen, no real window captured), so a lesson can be looked at, by a person or by Claude, after every change. `GOOP_OUTPUT=NAME` makes the lesson window open on a named monitor.
- L12: **scene invariants.** `daemon/goop/explainer/invariants.py` runs the renderer's own `state()` (lesson.js, in node, no GPU) over a built lesson and checks what a viewer would see against the real geometry: connections, people, sizes, mesh integrity, labels on their parts, streams touching parts, explode distance, camera framing (opening and finale), effect sizes, rolling and spin axes, coupled motion (gears and chains). `daemon/check_lessons.py` prints a lesson-by-invariant table; `daemon/tests/test_scene_invariants.py` plays 10 saved lessons and lists what is wrong today (the list must stay accurate, so a fix has to remove its entry). On the saved lessons it measured, for example, labels up to 2.6 units off a part, streams ending 2.0 to 2.6 units from their parts, parts pulled apart by 39 to 50% of the model, and a bicycle crank turning 14,188 degrees while its rear wheel turned 20,520 against the 39,016 a 2.75 chain ratio needs.
- L11 (prototype, not wired into the planner yet): **geometry validator** (`daemon/goop/explainer/validate.py`, 10 tests). Reads a built scene and reports, in sentences with numbers, parts that float, cut partly into each other, sit outside the part the plan put them inside, are not attached where the plan said, came out the wrong size, sit below the ground, or are people. About half a second per lesson. On four saved lessons it found a hot-air part 4.3 units away from its envelope, an envelope 2.9 units off its burner, and the bicycle rider.
- S3: **Turn off Goop.** A "Turn off Goop" / "Turn on Goop" button at the top of the bar popup (the popup now scrolls when taller than the screen), and `goopctl on|off|toggle`, set the new `enabled` config key. Off hides every goop and stops the voice, microphone, cursor and window-state processes; the agent refuses to run. The bar button stays, so it can be turned back on.

### Security
- **Lesson code can no longer load files.** Code parts that use `import`, `export`, `eval`, `Function`, `constructor`, `Deno`, `fetch`, `require`, `WebSocket`, `Worker` or `globalThis` are refused before the sandbox starts. Deno does not ask for file permission to load a local module, so generated code could have imported a private text file and returned it in an error that goes back to the model. Reproduced with deno 2.9.8 and fixed: a static `import ... with {type: "text"}` returned a file's text in the error. A dynamic import is refused by Deno itself, so the check covers the static `import` and `export ... from` forms, which cannot be disguised.
- **Reading files in a project follows the access setting.** Claude's own `Read`, `Glob` and `Grep` were offered whenever a project was detected, so "Ask for everything" and `read_files: off` or `ask` did not apply there. They are now offered only when files in the window's folder may be read at once.
- **Reply images are not fetched.** The reply bubble renders Markdown and Qt loads image links by itself, so a reply that came from a web page could send private text to another server in an image address. Images and raw HTML are removed before the bubble draws.
- **Lesson topics and narration stay out of the process list.** Spoken text goes through a private file (`goopctl speakfile`, `daemon/goop/say.py`) instead of an argument, and the failure notification no longer contains the topic or the error text. This needs `omarchy-restart-shell` to load the new IPC function.
- **The question no longer appears in the process list.** The shell used to start `agent.py --command "<question>"`, which any local account could read in `/proc/<pid>/cmdline`. It now sends the question as one JSON line on stdin (`agent.py --stdin`); `--command` stays for use by hand. Found by the marketplace security review (issue #13859). A test fails if `shell/Goop.qml` ever passes `--command` again.
- **Everything under `~/.cache/goop` is now owner-only.** Questions, answers, saved conversations (`sessions/`, written with the OpenAI-compatible provider), screenshots, the tool-call log and undo records were world-readable (folders `0755`, files `0644`), so another local account could read them wherever the parent folders were traversable. Found by the marketplace security review (issue #13859). The folder is now created `0700` and files `0600`, through one helper (`daemon/goop/private.py`) used by every writer; an existing open folder is tightened the next time Goop writes. Tests check the modes at each write site.

### Changed
- **Taking apart looks like an exploded-view drawing.** Components that leave the same way are staggered in layers (a watch's dial, hands and crystal open up along the axis instead of moving off together), a sheet component states its way out (`out`: +x to -z, or none for the body that stays), the view turns further round when parts come out toward the viewer, and whole-model shots leave room for labels. Glass is clear enough to see through. A `pulse` outside a signal lesson is a short burst of small rings at the part (a spark) that ends with its step; before, radio-wave rings spread over the ground for the rest of an engine lesson. Components the sheet joins may reach into each other (a crown's stem in the case) without being reported as a collision. Found and checked by reading rendered frames (`bin/goop-snap`).
- F: **explode, labels and streams use real sizes.** Parts are pulled apart by about their own size, at most a quarter of the model's radius, instead of a fixed 2.4 to 2.8 units (`layout._scale_explode`). A label's dot sits on the top of the part as it really is, wherever it has been pulled to, and a stream runs from the surface of one part to the surface of the other where they are now, with drops sized against the smaller part (`lesson.js`, which learns a part's real size when its geometry file is read). Streams now name the parts they join in the timeline (`from`, `to`). On the ten saved lessons this clears the label, stream and explode checks everywhere (see `daemon/tests/test_scene_invariants.py`, whose KNOWN list shrank accordingly). Needs a look by eye: the thresholds (own size, quarter of the model) are a starting point.
- L10: **3D lessons follow the real machine.** The outline prompt now asks the model to start from how the real machine is built (real components, counts and proportions, numbers only when sure), to open up the part that does the work with a cutaway, and to check that parts touch, nothing overlaps and sizes match the briefs; the part prompt asks for the real part's telling features and for shapes to stay inside their box. Ideas from the review of the `teardown` skill (elvarofficial/teardown, MIT), not its code. Tried on two topics: the engine lesson gained a cutaway of the cylinder, no overlapping boxes and more detailed parts, and the owner picked it over the old prompts in a blind side-by-side; the balloon lesson gained two cutaways and a hot-air part but some parts got simpler (not judged by eye). Build time was unchanged within noise (61 s against 66 s, 38 s against 32 s). Lessons also never include people, riders, passengers or animals any more (a rider was placed wrongly on a bicycle seat); both prompts say so.
- L9: **README gallery.** The two long GIF-and-bullets blocks at the top are replaced by one 3D-lesson GIF, a short "What Goop can do" table and a six-item "See it" gallery: five short GIFs (talk, the spoken answer, dragging a goop to another window to peel off a copy, a 3D lesson, an approval card) and the safety choices still. The Install section now shows the first-run setup card (steps 1 and 4). All of it is cut from the marketing videos and the real setup card; the talk GIF is removed.
- E8: **lessons build in parallel and start early.** The agent tool now starts a detached builder (`daemon/explain_run.py`) and returns at once. Stage 1: one model call writes
  the outline (steps, narration, and for each part a brief and a target size, so the layout is final before any code exists). Stage 2: one call per part, all at the same
  time, each writing only that part's code; every part's geometry goes to its own file the moment it passes the sandbox, and a part that cannot be made to work becomes a
  glass stand-in. The lesson window opens as soon as the first step's parts exist and the renderer loads the others as their files appear. New `--scene` mode in
  `goop-explain`; the finished lesson is saved with all its code for replay. Settings `explain_outline_effort` (medium) and `explain_part_effort` (low): thinking was
  most of the waiting, and `--effort low` writes a part in about 10 s instead of 27-35 s. Measured on the Blu-ray topic: window open after 50 s (was 100+), all parts after
  67 s. A first parallel version without effort settings took 112 s (bigger parts, thinking on). A bug found by the tests: the last repair's error message was lost.

- E5c: **lessons are made entirely from model-written code.** The planner no longer offers ready-made shapes or the basic-pieces recipe (both removed: `custom`
  kind, `custom.py`, the `explain_parts` setting); every part is `kind: "code"` and a plan that uses anything else is sent back for repair. 3D lessons now need
  `deno` (the sandbox); without it the tool says how to install it. The network layout works with code parts: one part with `"sender": true`, blockers
  are any part with `"between"`. The hand-written jet engine, Wi-Fi, spacecraft and antenna lessons stay as demos and tests (they use the old library).
  Measured: a code-built lesson plays at about 10% of one core and 257 MB, the same as the library lessons.

### Fixed
- The setup card's and the panel's goop was a plain orb; the mascot is now drawn from the real goop parts (`shell/GoopMark.qml`: the wobbling liquid body and the drip), with a wet gloss and
  a drip that ride on the live outline. A gloss anchored to a fixed spot had floated off the body as it wobbled.
- Voices that talk too fast: every Piper speaker has its own natural pace (on the voices in use, 20 to 29 characters of speech per second; speaker 358 was 40% faster than speaker 233) and one
  global speed left the fast ones fast. `goop/tts/pace.py` measures each speaker's pace on a fixed paragraph and the engine stretches fast talkers and tightens slow ones to the median pace;
  `tts.speed` still scales it. Piper's `length_scale` turned out to be a weak lever (pace changes roughly as length_scale to the power -0.45: doubling it slows a voice by only about a quarter), so each speaker's stretch is solved, not assumed: predicted from that curve, measured, and corrected once from the voice's own response (`--refine`). A table for every speaker of the default voice ships in `goop/tts/pace_<model>.json` (made by `daemon/calibrate_voices.py --all`, then `--refine`); any other model measures a
  speaker the first time it talks and remembers it in `~/.cache/goop/voice_pace.json`. Switch off with the engine's `even_pace`. 10 tests.
- Wheels turned about the vertical axis (the `spin` verb always did). Blueprint parts now carry a spin axis taken from their box (a disc or rod turns about its odd side: a
  wheel about its axle) or from an optional `spin_axis`; the driving finale rolls the wheels one circumference per circumference travelled; a demonstration spin stops when
  the finale begins. A node-based test runs the renderer's own `state()` to check this.

### Added
- Marketplace launch kit: `preview.png` (the listing card), `docs/media/teardown.gif` (README), the first-run setup card, multi-monitor support (the overlay follows the focused monitor),
  config migrations, a deterministic lesson clock (`GOOP_CLOCK_FILE`) so footage can be filmed frame by frame, the renamed id `io.github.magonox.goop`, an MIT `LICENSE`.
- P1: **the page reader.** A tiny Chromium extension (`browser/pagereader/`, pinned id, permissions tabs/scripting/nativeMessaging, not allowed in incognito) plus a native-messaging host
  (`daemon/pagereader_host.py`, a private 0600 Unix socket `~/.cache/goop/page.sock`) lets a goop read the text of the page you are on, only when asked: title, address, headings, your selection
  and the readable text without menus, footers and sidebars. New agent tool `read_page` (untrusted-data marking, the privacy deny list also checks the page's title and address, a card at
  Ask-for-everything), the page text now arrives in the packet for browser windows, and it feeds Moonshine as speech context so names on the page are heard right. `bin/goop-install-pagereader`
  (backs up and merges into the `--load-extension` list of `~/.config/chromium-flags.conf`, writes the host file; `--uninstall` reverses it); the browser must be restarted. Chrome 136+ ignores a
  debugging port on the real profile, which is why this is an extension. Tested end to end in a throwaway headless Chromium. 21 tests.
- E9: **the finale, and machines that really fit together.** A lesson can end with `finale: {say, motion, emitter}`: the machine is put together and does its job, then
  everything vanishes. `launch` (rocket: ignition shake, flame and smoke on a pad, climbs away), `drive` (truck: dust, road, drives off), `sink` (submarine: water surface,
  sways down with bubbles, fades), `fly` (contrail). The whole assembled body moves as one group; effects stream from the `emitter` part. New **blueprint** layout: the
  outline draws every part as a box (`size` [w,h,d], `at` one centre per copy) in one shared machine frame (front at +x, ground at y=0), the part's code is scaled to fill
  its box, so the assembled machine is right by construction (four wheels are one part with four centres). Boxes that pass through each other or float loose are rejected
  with numbers so the model fixes them (an idea taken from Teardown: real dimensions in one frame, collisions fixed with numbers). Blueprint lessons play as a teardown:
  step 1 shows the finished machine, then it hangs apart while each part is explained (the camera aims where the part hangs), and it snaps back together for the finale.
  The window opens once most of the machine's parts exist. `GOOP_START=<seconds>` starts playback partway in (for testing endings). 24 new tests.
- T4: **talk to goops.** Clicking a goop shows two round buttons beside it, **Talk** (microphone) and **Type** (pencil); the microphone stays closed until Talk is
  chosen. Talk opens the ask box already listening: a pulsing mic button, your words appearing live, a pause of about a second ends the question, the text stays
  on screen for 1.5 s with a bar running down (type or click to edit, Enter sends at once), then it is asked. Speech-to-text is Moonshine small streaming (142 MB,
  on-device, 5.5x real time on this laptop; tiny/medium selectable as `stt.model`), run by `daemon/stt_server.py` with the microphone read through `parecord`
  (PipeWire), nothing recorded or sent anywhere. The window title is passed as context so names come out right. The model unloads 3 minutes after the last use
  (it holds about 400 MB). Settings: panel toggle "Talk to goops", config `stt`; setup.sh installs it; the checklist has a "Talk to goops" line. 17 tests (fake mic and
  engine, plus one with the real model). A noise estimate that only learned during quiet would have let a humming fan keep a question open forever; found by the tests.
- E5b: **model-written code parts** (`kind: "code"`, `goop/explainer/codegen.py`): the model writes each part's geometry as a small JavaScript function using the renderer's
  own mesh helpers (box, lathe, extrude, torus, raw triangles, loops). It runs in **Deno with no permissions** (no files, network, environment or subprocesses), a 256 MB
  memory cap, a 6 s limit and output checks; errors go back to the model for repair. Lessons use it by default when `deno` is installed (setting `explain_parts`:
  auto/code/pieces) and fall back to basic pieces if code cannot be made to work. Blu-ray test: 8 parts, 101 s to plan, 3.6 MB scene (the pieces version took 40 s).
  `daemon/plan_lesson.py` plans from the command line. 7 new tests, including hostile code.
- E5: **custom parts**: the model can now describe a part it has no ready-made shape for as a recipe of up to 24 basic pieces (box, cylinder, cone, sphere,
  ring, disc with a hole, `lathe` = a profile revolved into a bottle/bowl/disc, `extrude` = an outline pushed into a gear/bracket), with material, look (glass,
  glow...), turn and repeat (a circle of bolts or pits). Data only, validated with repairable errors (`goop/explainer/custom.py`); the engine measures and places the
  part like any other. The planner is told never to borrow a ready-made kind for something else. Test: a hand-written Blu-ray lesson and one planned by opus.
- E4: a **Close lesson** pill in the lesson window (the only part that takes clicks) and `goopctl explain3d stop`.
- E3/E7: **Goop can build a 3D lesson itself.** New agent tool `explain_in_3d(topic, notes)`: a card asks first (the offer), then a strong model
  (`explain_model`, default opus, a bare `claude` call of a fraction of a cent of input) writes the storyboard (`goop/explainer/planner.py`), the validator's exact
  errors go back for up to two repairs, and the lesson plays narrated by the goop that was asked (`goop/explainer/play.py`, `bin/goop-explain --stop`).
  New setting `explainers`: Offer first (default) / Build automatically / Never (panel section 3D LESSONS, `goopctl config set explainers ...`); Never also
  withholds the tool. Network lessons now place every non-wall part around the sender. 17 new tests.
- E2: **explainer vocabulary**: storyboard JSON schema with repair-friendly errors (`goop/explainer/`), a parts library (fans, compressors, chambers, routers, capsules, tanks...),
  three layout templates (axis, network, assembly), a timeline/camera director, and a generic Quick 3D renderer (`shell/explainer3d/Lesson3D.qml`).
  Proven by three hand-written kid-level lessons (`bin/goop-explain jet_engine|wifi|spacecraft`, about 90-120 s each, 11-24% CPU). 21 new tests.
- E1: **3D explainer spike**: `bin/goopctl explain3d dam` plays a 30 s windowless 3D animation of a hydroelectric dam (built up, taken apart,
  water followed through) as its own short-lived Quick 3D process (`shell/explainer3d/`); geometry is generated by code, no assets. Needs the
  optional package `qt6-quick3d`, now checked in the setup list. A canvas-only version (`shell/Explainer.qml`, `goopctl explain dam`) exists as a
  zero-dependency fallback but costs far more CPU. Not in the shell process: loading Quick 3D there once crashed the Omarchy shell.
- S2c: **access level** (`goop/access.py`): Look only / Ask first (default) / Ask for everything, one switch in the settings panel (ACCESS) and
  `goopctl config set access ...`. Enforced in `tools.call` (acting tools refused at Look only), withheld from the tool lists the models see
  (Claude's allowed/denied lists, the MCP `tools/list`, the OpenAI-compatible provider), and stated in the system prompt so the agent explains its
  limits. At Ask for everything, screenshots and file reads also show a card. `read_files` and `auto_approve_safe` remain as explicit overrides.
  Tests no longer depend on the developer's own config. 14 new tests.
- S1: **settings button in the bar** (`shell/GoopPanel.qml`, manifest kind `bar-widget`): animations, voice mute (now saved in config), agent picker,
  and a setup checklist from `daemon/doctor.py` (`goop/doctor.py`, 6 tests). Changing the agent is validated against the configured providers.
- V2: drips. A bulge forms at the bottom of a goop, stretches on a thin neck, lets go and falls (`shell/Drip.qml`).
- Animation levels `full` / `reduced` / `off`, switchable live (`goopctl animations ...`, `~/.config/goop/config.json`). Measured CPU for the
  whole shell: about 7% / 1.7% / 1.0% of one core. `off` also stops the cursor-tracking process. `daemon/settings.py` and `goopctl config`
  read and change settings safely (validated, atomic writes).
- V1 (first pass): liquid goop bodies. A smooth closed curve whose rim moves with slow waves and a travelling slosh bump, a heavier bottom,
  jelly squash-and-stretch breathing, and livelier motion while speaking, thinking or startled. The peel blobs use the same shape.
- Tracking: `docs/BACKLOG.md`, this changelog, `docs/PUBLISHING.md` (marketplace research).

## [0.1.0] - 2026-10-30 (first working version, not yet published)

### Added
- Animated goops that live on windows: the first window gets one; drag a goop onto another window to peel off a copy with its own
  color, eyes (spacing, size, tilt), blink rhythm and voice. Works across workspaces.
- Eyes that blink and follow the cursor; moods (idle, startled, thinking, happy, error).
- Click a goop to ask it about its window. Agent runs through a provider interface; Claude Code first, then any
  OpenAI-compatible endpoint (OpenAI, Grok, Gemini, Ollama, ...), with per-goop conversation memory.
- Window understanding: terminal (shell, project, git), file manager (folder and listing), screenshots for anything else.
- Tools behind one MCP server: screenshot, window_info, read_context, read_file (text, PDF, images), list_files,
  type_in_terminal, move_files, undo_last_move. All safety rules live in `goop/actions.py` and are unit-tested.
- Approval cards for every action that changes something; a strict allowlist of read-only terminal commands runs without one.
- On-device voice (Piper `en_US-libritts_r-medium`): first audio in about 70 ms, a different speaker per goop, a small wave-bar
  mouth on the goop that is talking.
- Speech bubble that grows to fit; replies kept short and spoken; quick-reply buttons (Keep going / Enough, Yes / No thanks).
- Shrink-wrapping ask box with click-away close.
- Omarchy plugin packaging (`manifest.json`, overlay, keepLoaded), `setup.sh` for the voice runtime, `bin/goopctl`.
- Privacy deny list, audit log, 87 tests.

### Fixed
- The overlay re-assigned its goop list on every window poll even when nothing changed, causing needless recomputation (and starving a debounce timer).

### Fixed during development
- Workspace switches mid-drag no longer cancel the peel.
- Window focus uses Hyprland 0.56's Lua dispatch, with a fallback for older versions.
- Terminals sharing one process (Ghostty) are matched to their shell by title.
- Ask box flicker (fixed-size surface) and click-away (full-screen modal surface).
