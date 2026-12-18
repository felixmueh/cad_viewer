---
name: cad-discuss
description: Discussing a CAD design with the user. Use when a design decision is open, when proposing options or a change to a model, when the user sends a screenshot or sketch of a model, or when reporting a finished CAD change to them.
---

# CAD discuss

Settle design decisions with the user so that both mean the same part, the same direction and the same change.
They review visually in CAD; misunderstandings about which part or edge was meant have cost whole agent runs.

Call the Skill tool for **grilling** (rounds of numbered questions, each with your recommended answer, "yes" accepts
it) and **domain-modeling** (`GLOSSARY.md`, ADRs). This skill adds the CAD parts below. If the user's own
instructions name personal CAD notes, read them too; they override this skill where they conflict.

## Shared language: glossary, atlas, directions
- Before the first geometry discussion in a project, set up a short `GLOSSARY.md` at the project's root (format:
  domain-modeling) with:
  - **Directions**, as seen from where the user of the object stands or sits: left/right, front/back, top/bottom,
    mapped to the model's x/y/z.
  - **Part and feature names**, one per thing; synonyms the user uses go under `_Avoid_` or as accepted aliases.
- An **atlas** in `glossary/`: numbered pictures, each part big with a small inset showing where it sits.
- Add a term only when something was misunderstood. Don't keep the glossary or atlas in step with design changes; an
  outdated atlas picture is fine (2026-12-09).
- Once the directions are agreed, use them without restating them.

## Reading the user
- If they dictate, interpret transcription errors sensibly and say how you read anything ambiguous.
- When an instruction has **two plausible readings in the geometry**, state your reading in one sentence and ask in
  plain text before starting a CAD run (a run costs 10-20 minutes). With one plausible reading, act and state it.
- **Screenshots and sketches**: first say which part and which view you take it to show, in glossary names; if unsure
  of either, ask before acting.
- Named hardware: restate it as a standard part (DIN number, German name, shape in one line, e.g. "DIN 557 square
  nut, a plain 7 × 7 × 3.2 prism") and get a yes before building it in.

## Pictures
- **Every geometry reply carries pictures**: questions, options and reports of a finished change. Take them with the
  `cad` skill's `scripts/ocpview.py` (one line) and Read each PNG before sending it: the feature must be inside the frame.
- Per spot, two pictures:
  - a **close-up section** through the feature (`--cut` through its axis, `--focus` on its part or `--width` about
    30-40 mm), with `--dim`s for the numbers that matter (modelled → printed);
  - an **overview** at 2-3 times the width, showing where it sits.
  - A caption that says what and where in words.
- Options side by side in one picture.
- A finished change: the refreshed **assembly** (GLB + STEP) plus these pictures of the changed spots, no before/after
  files. Revertibility comes from one git commit per change.
- Review files go **flat** in the project's `discussion/` folder (or its equivalent), named by topic
  (`topic-sub_kind.ext`), holding only what the user must look at now; delete them once the topic is settled.

## Decisions
- No design change without the user's go. Fixing a wall or clearance that breaks a rule is allowed; report it.
- Don't re-litigate settled decisions. Record each with its date: an ADR in `docs/adr/` (domain-modeling's format and
  bar), plus the project's own plan file if it has one. Durable facts that matter beyond the project (printer
  tolerances, a general rule) also go wherever the user keeps such notes, if they have a place for them.

## Replies
- Short. Lead with the outcome; give the numbers that matter (clearances, walls, lengths to cut, volumes).
- File references as Markdown links whose target is the absolute path.
- End with the decisions still open for the user, each with your recommendation.
