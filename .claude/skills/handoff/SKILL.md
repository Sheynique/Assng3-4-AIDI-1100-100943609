---
name: handoff
description: Use when the conversation is long, before ending a session mid-stage, or when the human says "handoff": write HANDOFF.md so a fresh session can continue.
---

# Handoff

Adapted from mattpocock/skills `handoff` (MIT). Changed: the file goes in the
repo root as `HANDOFF.md` (not the temp folder), so the next session finds it from `AGENTS.md`.

Write `HANDOFF.md` with:

1. Stage and assignment in progress, and the next concrete step.
2. Decisions made this session that are not yet in an assignment file (then put them there).
3. Commands run and where their outputs are.
4. Open questions for the human.
5. Skills the next session should start with.

Link to files instead of copying them. No secrets, no personal data. Delete
`HANDOFF.md` once the next session has picked it up.
