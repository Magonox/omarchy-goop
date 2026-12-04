# Backlog

The single list of what is planned, in progress and decided. Completed work moves to [`../CHANGELOG.md`](../CHANGELOG.md).
The repo is public; moving these to GitHub Issues (one issue per item, same IDs in the title) has not been done.

**How we work:** pick an item, mark it `doing`, build it with tests, add a line under *Unreleased* in the changelog, commit with the
item ID in the message (`V1: wobbly outline`), then delete it from here. New ideas go under *Ideas* first.
Status: `todo` · `doing` · `blocked` · `decision` (needs the owner).

Tracks: **K** child safety · **W** click-only setup · **L** launch · **V** visual · **A** agent · **P** other apps · **T** voice · **Q** quality · **F** 3D physics foundation

## Now

| ID | Item | Status | Notes |
|---|---|---|---|
| L13 | Release the click-only setup work: merge PR #8, then file a marketplace verification request | decision | `fda1cc9` was published 2026-12-03, so `main` may move again. A merge needs a new request, and the new install buttons will likely be reviewed. Before it: try those buttons (W2), L14, and decide the version number. |
| L14 | README pictures of the new setup card | todo | The text is updated and the old Install stills are removed from the README. Left: new stills (a live capture on workspace 9), then replace the old card in the gallery (`setup-4.png`) and check whether `approve.gif` still shows the old button names. |
| L6 | Self-check against the security baseline | todo | `setup.sh` is an installer (pip, model download) so it will be flagged `review-required`, not rejected. Keep: no `curl | sh`, no unpinned remote code. |
| V1 | Gooey outline: edges that wobble like liquid instead of a plain circle | doing | First pass in (2026-10-30): `shell/goo.js` + `GooBody.qml`, jelly squash-and-stretch breathing, livelier when speaking/thinking/startled, the peel blobs use the same shape. CPU unchanged (5-6% of a core for the whole shell). **Waiting on owner feedback**: more or less wobble? Knobs: amplitudes in `goo.js` (`a2/a3/a4/ab`, sag), breathing 0.05 in `Goop.qml`. |
| V2 | Drips: a small drop forms at the bottom, falls a few pixels, fades | doing | In (2026-10-30): `shell/Drip.qml`, every 7-16 s per goop (rarer while speaking, more often while thinking), `goopctl drip` to see one now. **Waiting on owner feedback** (frequency, size). |
| S1 | **Goop settings in the top bar** | doing | In (2026-10-30): a ghost button in the bar opens a popup (animations Full/Reduced/Off, voice toggle, agent picker, setup checklist that collapses to one line when healthy, Open config / Docs). Built on Omarchy's `Panel` + `KeyboardPanel`. Live state comes from `~/.cache/goop/status.json`. **Waiting on owner feedback** (look, contents). Ideas: speed slider, per-goop provider (A2), show recent audit entries, a Test voice button. |
| V6 | `animations: auto`: drop to reduced on battery or high load | todo | Idea from the performance work; needs a reliable power signal. |

## Click-only setup for a young, non-programming user (owner request 2026-11-29)

Goal: someone who is 11 and does not program gets Goop working by clicking. Safety (K) comes first. A grown-up handles the password,
account and key on one wizard page. Models: Claude sign-in, an online service with a key, Ollama, LM Studio or another local server.
Claude consumer accounts require age 18+ and cannot be shared; the grown-up page must say so.

| ID | Item | Status | Notes |
|---|---|---|---|
| K1 | Approval card shows everything and explains it | doing | Built and tested, in PR #8. Left: check the card on screen. |
| K3 | Automatic context follows the access level and the URL deny list | doing | Built and tested, in PR #8 (see changelog). Left: not recorded as checked on screen. |
| K4 | "Young user" setting | doing | Built, in PR #8 (see changelog). Left: not recorded as tried with a real model. |
| W1 | Never stuck | doing | Built, in PR #8; Stop, Talk and the error buttons seen by the owner. Left: see a failed install on screen. |
| W2 | Connect a model | doing | Claude and experimental Ollama built, in PR #8; page 2 seen by the owner. Left: try the Start and Download buttons and Claude Install and Sign in; memory check; online services (W6). |
| W3 | New setup pages | doing | All five built, in PR #8, designs in [`design/onboarding-wizard.md`](design/onboarding-wizard.md). Left: page 5 "Ask Goop" and the practice card; animation level advice if not on a page yet. |
| W4 | Click install route and proof | todo | Picture guide through the Omarchy menu; clean-machine run; supervised try by a child (T4, Q2). |
| W5 | 3D lessons with models other than Claude | idea | Later. |
| W6 | More providers: ChatGPT (OpenAI) and Grok (xAI), owner request 2026-11-30 | todo | Both are already named in `presets.py` as "coming soon" and the connection code takes a key. To do: a screen to paste the key and choose a model; try each for real with tools, approval cards and pictures (needs a key for each); read their cost and age terms and show them; experimental until tried. A key is billed by use and is separate from a ChatGPT or Grok chat subscription (check before wording it). 3D lessons stay Claude only (W5). Then Gemini, OpenRouter and LM Studio the same way. Related: A1, A2. |

## First-run experience (owner request 2026-10-30: "think as the user would")

Goal: install, see goop, and be talking to it within two minutes, with nothing hidden. The setup card covers most of this (see above); what is left:

| ID | Item | Status | Notes |
|---|---|---|---|
| Q3 | Multi-monitor: test on a real second display | todo | Tested only on a Hyprland headless output. A goop on a window of the other monitor is hidden until you are there; peeling across monitors is untested. |
| Q6 | Offer (never force) a Hyprland keybinding to summon the ask box on the focused window | todo | A snippet to copy; goop does not edit the user's bindings. |
| Q7 | Languages: voice and agent language (today English voice only) | todo | Needs a voice per language and a prompt language hint. |

## Next

| ID | Item | Status | Notes |
|---|---|---|---|
| V3 | Squash and stretch on pick-up and landing; jelly settle | todo | |
| A1 | Test the OpenAI-compatible provider against a real online model | blocked | Needs an API key. A local Ollama model was tried 2026-11-30 (unreliable). |
| A2 | Per-goop provider: peel a copy and make it a different LLM, color-coded | todo | `agent.py --provider` exists; the shell must remember one per goop. |
| P1 | Page reader: what is left | todo | Check in the real browser after a restart; Firefox; PDFs and YouTube transcripts; visible text only; clicking and form-filling (acting, needs cards). |

## 3D lessons built on physics (track F; design in `docs/design/3d-physics-foundation.md`, proposed 2026-11-21)

Owner feedback 2026-11-21: placement, size ratios, physics and effects (bubbles too big, outside their container) are wrong in many lessons; lessons show the machine alone, no people. Plan: real units, physical
primitives, placement by relations, motion from laws, checks by numbers. Prove it on a bicycle without a rider, the balloon and the submarine, then compare blind against the old lessons.

| ID | Item | Status | Notes |
|---|---|---|---|
| F1 | Units: the model gives real sizes in metres; one display scale; plausible-range tables per primitive and material | todo | Fixes size ratios by construction. |
| F2 | Physical primitives (box, cylinder, tube, sphere, cone, torus, wheel, gear, pulley, spring, tank) with derived quantities | todo | Formulas in the design doc; unit tests check them. Partly reverses E5c (ready-made shapes), now parametric and physical. |
| F3 | Relations and a solver (tangent, concentric, coincident anchors, mesh, inside, above or hang, hinge, slider) | partly | Done 2026-11-21 for tube structures: named joints and `member` parts (`members.py`, `blueprint.resolve`), a part can sit at a joint. Still to do: round parts (a hull or envelope with named stations and rings that other parts attach to), tangent, mesh, hinge, slider. Version 1 lessons keep playing. |
| F4 | Laws that drive motion (rolling, gears, crank-slider, lever, pulley, buoyancy, hot air, hydrostatic, flow, ideal gas, Ohm, waves, refraction, stability) | todo | Pure functions with unit tests; the renderer reads the value. |
| F5 | Effects in physical units and clipped to a container (bubbles, flow drops, smoke, sparks) | todo | Causes found in `shell/explainer3d/lesson.js`: absolute sizes, no bounds. Needs a visual check, on workspace 9 with a warning first. |
| F6 | Validator in the repair loop: ratios against real sizes, anchor reach, law consistency, effect bounds | todo | Builds on `goop/explainer/validate.py`, which today runs only from `plan_lesson.py`, not in the app. |
| F7 | Prompt and schema for storyboard v2 (primitives, anchors, relations, laws) | todo | After F1 to F4. |
| F8 | Proof lessons: bicycle without a rider, balloon, submarine; blind side-by-side against the old ones | todo | Success: validator clean, owner prefers the new one, build time near a minute, no more model calls. |
| F9 | Optional render-and-review pass with a vision model | idea | Only if F6 leaves visible faults. |
| F10 | Model sheet: what is left | partly | In the app with a router and gear, chain, belt and shaft links. To do: hinges, sliders and cranks; section views for internals; curved wing-like shapes; camera framing for very tall take-aparts; early start while the sheet is checked; a vision check. |

## 3D explainers (owner idea 2026-10-30; research in `docs/design/3d-explainer.md`)

Goop explains something from an article ("how a water dam works") by voice **and** a windowless 3D animation floating in the middle
of the screen: the model is built up, exploded into components and the flow followed, narrated step by step. Recommended renderer:
**Qt Quick 3D** (optional system package `qt6-quick3d`, 7 MiB). The model writes a storyboard as data, never code.

| ID | Item | Status | Notes |
|---|---|---|---|
| E4 | Playback and experience: pause, skip, replay, captions, saved explainers in `~/.local/share/goop/explainers/` | partly | Narrated playback and Close lesson exist. |
| E6 | Flat animated-diagram fallback (Qt Quick Shapes) when Quick 3D is not installed | later | Plus a doctor/wizard hint with the pacman command. |
| E8 | Lesson building: what is left | todo | Cache generated parts by topic, trim scene size, a vision check of first frames, speak a short intro while waiting. |
| E9 | Finale: what is left | partly | Vision check of the assembled machine; `fly` and `sink` untested with planned lessons; drive direction assumes the machine faces +x; sound effects. |
| E10 | Ground lessons in the page text | todo | The page reader exists; check how much of the page reaches the lesson builder, which today gets the agent's notes. |
| E11 | Vision critic: render a frame, have a vision model review framing, overlaps and labels, repair | later | |
| E12 | Streaming: start playing as soon as the first steps are planned | later | Hides the planner's latency. |
| E13 | **Teacher mode**: the model stays on screen, paused; the user asks, goop answers by voice and drives the model (highlight, zoom, explode, label) over a control channel; a check question at the end | todo | The point of the feature: understanding, then more questions. |
| E14 | Soft edges so close-ups never show a window boundary | todo | `MultiEffect` mask and built-in vignette both failed (see design doc). Other ideas: shader fade, smaller frame. |
| T4 | Talk to goops: what is left | todo | A real-voice test, ideally a child's; push-to-talk key; wake word (no: mic stays closed by default); Parakeet as an optional engine; a spoken "did you mean"; multiple microphones. |
| T5 | Voice speed slider in the panel, per-goop speed | todo | Even pace itself is done. |

## Later

| ID | Item | Notes |
|---|---|---|
| V4 | Metaball split when peeling (a true liquid bridge instead of the current neck) | Refines the existing tether. |
| V5 | Mood-specific deformation (sad droops, happy bounces, thinking ripples) | Builds on V1. |
| P2 | Control other apps, e.g. Kdenlive: project files + `melt`/`ffmpeg` first, then AT-SPI, pixel clicking last | Approval cards, confined to the window, screenshot check after each step. AT-SPI bindings are installed; no virtual-pointer tool yet. |
| A3 | Write actions for project windows (Claude Code edit tools through the approval card, `--permission-prompt-tool`) | |
| A4 | Remember goops across shell restarts | Today only the first window gets one again. |
| T2 | `goopctl speed` live control | |
| Q2 | Manual click-through of the approval card and quick replies on a clean install | Backend verified; mouse path is owner-tested only. |

## Ideas (not yet judged)

- **File-manager folders are found by name.** The adapter picks the shallowest folder matching the window title, so a window titled "Downloads" resolves to `~/Downloads` even when it shows a different Downloads. Cards now show the full folder path (K2); `move_files` could still refuse when `alternatives` is non-empty (found while filming the launch video, 2026-11-04).
- Goop sounds (soft squelch on peel, plop on landing).
- A goop that sleeps when its window is idle.
- Goops react to what is on screen (wave when a build finishes, worry on an error).
- Sharing a goop's personality seed so a favorite goop can be restored.
