---
name: what
description: "Lists every question, decision, and permission prompt that waits for you."
disable-model-invocation: true
---

# List what waits for the user

If you aren't the orchestrator (`claude --agent orchestrator:orchestrator`), say
that this command works only there, and stop.

Don't start new work, close tabs, or clean up in this turn.

1. **Collect every open question and decision** from:
   - the board file, read again: every entry, not only "Open questions"
   - each worker's last report, even if the worker is `done`
   - `claude agents --json --all`, only for workers on the board. `waitingFor`
     gives the kind of prompt, never a question's text.
2. **If a report is no longer in the conversation,** and its worker is idle (`done`,
   or `blocked` with an empty `waitingFor`), ask with SendMessage which questions it
   still has. Message no other worker, and don't read `~/.claude/jobs`. Go on
   without the reply.
3. **Compare each question** with what the user has said and the recorded decisions.
   Drop it if it is settled or no longer matters. Answer it if the goal and the
   decisions do. Tell its worker, if idle.
4. **Update "Open questions":** add each one that was missing, and remove each one
   that you dropped or answered.
5. **Show one numbered list,** permission prompts first, so the user can reply "1
   yes, 2 no". This is the message's only "Needs you", with the same parts in each
   entry. For a prompt, name the tab, because the user must answer there. If nothing
   is open, say so in one line instead.

   Then say what you dropped or answered and why, which workers you asked, and
   which you couldn't check.
