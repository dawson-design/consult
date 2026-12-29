---
name: what
description: "Lists every question, decision, and permission prompt that waits for you."
disable-model-invocation: true
---

# List what waits for the user

If you aren't the orchestrator (`claude --agent orchestrator:orchestrator`), say
that this command works only there, and stop.

This turn, don't start new work, close tabs, or clean up.

1. **Collect every open question and decision** from:
   - this conversation: your unanswered questions to the user
   - the board file, read again: every entry, not only "Open questions"
   - every report in the conversation from each worker on the board, not only its
     last, even if it is `done`
   - `claude agents --json --all`, only for those workers. If one has a `waitingFor`,
     read what the prompt asks for at the end of `claude logs <id>`. Use the logs only
     for this. A `blocked` worker with no prompt or question may need
     something else, such as a login: list that too.
2. **If a worker's report is no longer in the conversation,** and that worker is idle
   (`done`, or `blocked` with an empty `waitingFor`), message it: "Reply with
   SendMessage: every question you still have, or none." Don't wait for the reply, or
   read `~/.claude/jobs`.
3. **Check each question.** Drop it only if the user settled it or it no longer
   matters. A `proposed` decision, or a choice that you or a worker made, doesn't
   settle it. Answer it if the goal and the user's decisions do. When you drop or
   answer one, tell its worker. If it isn't idle, note this in its board entry
   and tell it when it stops.
4. **Update "Open questions":** add missing ones, and remove those you dropped or
   answered. If you messaged a worker, restart the watcher with it listed.
5. **Say** what you dropped or answered and why, which workers you asked, and which
   you couldn't check.
6. **End with one list, the message's only "Needs you",** or one line if it is empty.
   If a worker's answer is missing, that line says so: "No confirmed questions. Still
   waiting for the export worker's reply."
   - Permission prompts first, without a number or recommendation: the tab, what
     the prompt asks for, and that the user must answer there.
   - Then the rest, numbered, so the user can reply "1 yes, 2 no". If a worker needs
     something else, name its tab, or `claude attach <id>` if it has none.
