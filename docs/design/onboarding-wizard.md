# Onboarding wizard: page drafts (2026-11-29)

Goal: someone who is 11 and does not program gets Goop working by clicking. Backlog: K1-K4 (safety, first), W1-W4.
These are drafts, not built. Today's wizard is `shell/Wizard.qml`.

| Page | Status |
|---|---|
| 1. Meet Goop | agreed |
| 2. Ask a grown-up | parked by the owner; suggestions provisional |
| 3. Voice | draft, not signed off |
| 4. How careful | draft, not signed off |
| 5. Try it | draft, not signed off |

Owner's choices: one "Ask a grown-up" page for password, account and key; models are Claude sign-in, an online service with a key,
Ollama, LM Studio or another local server; safety fixes before the wizard.

Throughout: large text, plain words, one main button per screen.

## 1. Meet Goop (agreed)

> **Hi! I'm Goop.**
> I'm a little helper that sits on your windows.
>
> 👆 **Click me** and ask about what you see.
> ✋ **I ask first** before I change anything.
> 🤖 **I'm an AI**, not a person. I can be wrong, so check with a grown-up about anything important.
>
> **[ Let's set me up ]**

- "Skip setup" moves to page 2, so a child cannot skip the AI connection by accident.
- The "your voice stays on your computer" line moves to page 3.
- Open: read the page aloud? Only possible once the voice is installed.

## 2. Ask a grown-up (parked)

**2a. Hand over**
> **Time to get a grown-up!** 🙋
> They'll choose Goop's brain and type any passwords.
>
> **[ I'm the grown-up ]**

**2b. Choose Goop's brain**
> **Which AI should Goop use?**
>
> ○ **Claude:** sign in with your account. Paid. Can build 3D lessons.
> ○ **Another online service** (OpenAI, Gemini, Grok, OpenRouter): paste a key. May cost money.
> ○ **On this computer** (Ollama, LM Studio): no account, nothing leaves the computer. Big download, may be slow.
>
> *Online services have their own age rules. Claude accounts are for adults (18+) and can't be shared.*
>
> **[ Next ]**

**2c. Connect and install**
> The button depends on the choice: **Sign in**, **Paste key** or **Download**.
> ☑ Add 3D lessons (asks for the computer password)
>
> **[ Test it ]** → ✅ "It works!" or a plain reason and **Try again**
>
> **[ Done, give it back ]**

Provisional suggestions, not agreed:
1. Mark no choice "Recommended" until each route is tested with a real model.
2. No carrying on after a failed test: "Try again" or "Finish later".
3. "Add 3D lessons" ticked for Claude, hidden for the others (they cannot build lessons yet).

Open problem: a child using an adult's Claude account is against Claude's terms; the note states the rule but does not solve it.
A local model avoids the account but is likely weak on a laptop without a strong graphics card (not measured). Age rules of the
other online services have not been checked.

## 3. Voice (draft)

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
- Talk stays hidden until voice input works.
- To check: the 450 MB size (from earlier notes, not a fresh install). Voice input is English only and untested with a child's voice.

## 4. How careful (draft)

> **You're in charge** 🛡️
>
> ● **Ask first** (recommended): Goop asks before it changes anything.
> ○ **Ask for everything**: Goop asks before it looks, too.
> ○ **Look only**: Goop can't change anything.
>
> ☑ I'm a young user: use kid-friendly answers
>
> **[ Next ]**

- Do not title it "Goop always asks first": simple commands that only look run without asking.
- "Ask for everything" is only true after K3 (window text is sent without asking today).
- The young-user switch needs K4.
- Today's page also has the 3D lessons choice (ask first, automatic, off); where it goes is not decided.

## 5. Try it (draft)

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

- The practice card is the real K1 card with a pretend action.
- The jet engine lesson is already written (`goopctl explain3d jet_engine`): no AI call. Shown only if the 3D packages were installed.
- "Bring my goop here" does not exist yet (W1).
- If the question fails: plain reason and **Get a grown-up**, back to page 2.
