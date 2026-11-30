# Onboarding wizard: page drafts (2026-11-29)

Goal: someone who is 11 and does not program gets Goop working by clicking. Backlog: K1-K4 (safety, first), W1-W4.
Page 2 is built; the other pages are drafts. Today's wizard is `shell/Wizard.qml`.

| Page | Status |
|---|---|
| 1. Meet Goop | agreed and built |
| 2. Choose the AI | agreed and built; clicked through by the owner |
| 3. Voice | agreed and built |
| 4. How careful | agreed and built |
| 5. Try it | agreed and built |

Owner's choices: one "Ask a grown-up" page for password, account and key; models are Claude sign-in, an online service with a key,
Ollama, LM Studio or another local server; safety fixes before the wizard.

Throughout: large text, plain words, and (owner, 2026-11-30) **one button that moves on, bottom right on every page**:
"Let's set me up", then "Next", then "Finish". Back is bottom left, the dots in the middle. Buttons inside a page only do things
(install, sign in, download, test, hear, microphone), with the result directly under them. On page 2 "Next" is greyed out until
the person can go on; an AI that is already connected needs no new test; "Finish later" is a small link while Next is greyed.
This replaces the "Next", "Done" and "Skip, I'll type instead" buttons drawn inside the pages below.

## 1. Meet Goop (agreed, built 2026-11-30)

> **Hi! I'm Goop.**
> I'm a little helper that sits on your windows.
>
> 👆 **Click me** and ask about what you see.
> ✋ **I ask first** before I change anything.
> 🤖 **I'm an AI**, not a person. I can be wrong, so check with a grown-up about anything important.
>
> **[ Let's set me up ]**

- "Skip setup" moves to page 2 (on the grown-up's choosing screen), so a child cannot skip the AI connection by accident.
- The "your voice stays on your computer" line moves to page 3.
- Open: read the page aloud? Only possible once the voice is installed.

## 2. Choose the AI (agreed, built and clicked through 2026-11-30)

**2b. Choose**
> **Which AI should Goop use?**
>
> ○ **Claude:** Sign in with your account. Paid. Can build 3D lessons. For adults (18+). Accounts can't be shared.
> ○ **On this computer** · *Experimental:* Free, and nothing leaves the computer. Big download (about 2 GB).
> Slow, can get things wrong, no 3D lessons.
> ○ **Another online service or LM Studio** · *Coming soon* (greyed out)
>
> **[ Next ]**  ·  *Finish later*

**2c. Connect**, one button at a time, each step ticked when done

| Claude | On this computer |
|---|---|
| 1. Install (password) | 1. Install Ollama (password) |
| 2. Sign in | 2. Start it (password) |
| 3. Test it | 3. Download the model (about 2 GB) |
| | 4. Test it |

> ✅ "It works!" → **[ Next ]** (to the extras)
> ❌ A plain reason → **[ Try again ]** or *Finish later*

Agreed with the owner:
1. No choice is marked "Recommended".
2. After a failed test there is only "Try again" or "Finish later".
3. LM Studio and online services show as "coming soon" until tried for real.
4. The page states Claude's 18+ rule and leaves the choice to the grown-up. It cannot enforce it: a child using an adult's account is
   still against Claude's terms, and the only other working choice is experimental.

How it is built: steps and commands in `daemon/goop/connect.py`, screen in `shell/Wizard.qml`. A password or sign-in happens in a
terminal window; meanwhile the card is a strip at the bottom. "Finish later" does not mark setup as done. The local model is
`qwen3.5:2b-q4_K_M`, the only one tried (unreliable; see CHANGELOG).

**2d. Extras** (after a test that worked, added 2026-11-30): the page reader, the 3D packages (Claude only) and any needed item
that is missing, then **[ Done ]**. This replaces the old "Check your setup" page, which is removed; the full checklist stays in
the bar popup. The choosing screen also says what is sent where.

**Audience (owner, 2026-11-30):** parents do the setup; the wording only has to be understandable to an 11-year-old. So the
hand-over screen ("Time to get a grown-up!") was removed, page 2 was renamed from "Ask a grown-up", and "Skip setup" is in
the header of every page again. This replaces the page 1 note below about moving it, and adds a third way out after a failed test.

## 3. Voice (agreed and built 2026-11-30)

> **Give Goop a voice** 🔊
> Goop can talk to you and listen to you. This all stays on your computer.
>
> **[ Get the voice ]**: a download of about 450 MB, which can take a few minutes
> ▓▓▓▓▓▓░░░░ *Getting the voice...*
>
> Then:
> **[ ▶ Hear Goop ]**
> **[ 🎤 Try your microphone ]**: say "Hello Goop" → *I heard: "Hello Goop"* ✅
>
> **[ Next ]**  ·  *Skip, I'll type instead*

- Progress in plain steps, not installer output; failures in plain words with **Try again**.
- No download size on the page until it has been measured. Voice input is English only and untested with a child's voice.
- What the microphone test hears is shown on the card only, never sent to the AI. Leaving the page closes the microphone.
- The on/off switches for speaking and talking are in the bar popup, not on this page.

## 4. How careful (agreed and built 2026-11-30)

> **You're in charge**
> How careful should Goop be?
>
> ● **Ask first** (recommended): Goop asks before it changes anything.
> ○ **Ask for everything:** Goop also asks before it looks.
> ○ **Look only:** Goop can't change anything.
>
> **A child will use Goop** (switch, off unless turned on): Kid-friendly answers. This guides the AI; it isn't a filter or a lock.
>
> **3D lessons** (switch, Claude only): Goop asks before it builds one. Each uses your Claude plan.
>
> **[ Next ]**

- Do not title it "Goop always asks first": simple commands that only look run without asking.
- "Build automatically" is only in the bar popup, because it spends the plan without asking. If it is already on, the page says so.
- With another AI the 3D switch is replaced by a line saying lessons need Claude.

## 5. Try it (agreed and built 2026-11-30)

> **Let's try Goop!** 🎉
>
> **1. Ask something** 💬
> **[ Ask Goop "What can you do?" ]** → Goop answers here, out loud if the voice is set up.
>
> **2. Practise saying no** ✋
> **[ Show me a practice card ]**
> *This is pretend. Nothing will happen, whatever you press.*
> → **No, don't:** "Great! You're in charge."
> → **Yes, do it:** "On a real card, that lets Goop do it. Read it first!"
>
> **3. Watch a 3D lesson** ✈️
> **[ Show me a jet engine ]**
>
> **Where to find me**
> 👻 Click the ghost at the top of the screen, then **Bring my goop here**.
> Drag me onto another window to make a copy.
>
> **[ Finish ]**

- The practice card is drawn on the setup card to look like the real one (the real one hangs under a goop, which the setup card
  would cover). It has no action behind it.
- "Ask Goop" sends only that question, with no tools and nothing from any window.
- The jet engine lesson is already written (no AI call). Shown with Claude and the 3D package; the card is a strip while it plays.

**Layout (all pages):** one heading, in the header; body text 15, small notes 12; page 2 shows "Step 1 of 3".
