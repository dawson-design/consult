---
name: second-check
description: "Rules for a second agent's check of a finished change: the offer, the brief, and the findings. Use before asking the user whether a second agent should check a change, and when starting that agent."
---

# Second check

## The question

- **One question, with the report.** Ask at the end of the message that reports
  the finished change. Don't ask again after you fix the findings.
- **The offer depends on changed lines.** Count added and removed lines, without
  lockfiles or generated files. Up to 50, don't ask. Up to 1,000, offer one
  agent. Above 1,000, offer a group.
- **A group divides the change by part.** Give each agent one pull request or
  one business domain. Use four agents at most.
- **The user's answer, not your judgment.** Don't start a check before the user
  says yes. Don't leave the question out because the change looks safe.

## The brief

- **An agent without this conversation.** Start a new agent, not a copy of this
  session. If the coding tool can't start one, give the user the brief to paste
  into a new session.
- **The request and the diff, not your account of them.** Give the agent the
  user's request and later corrections, in the user's words, and the command
  that prints the diff. `git diff` leaves out new files that git doesn't track
  yet, so list those too. Leave out your summary, your reasons, and the checks
  you ran.
- **Faults only.** Ask for bugs, parts of the request the change doesn't meet,
  and written project instructions the change breaks. For each one, ask for the
  file, the line, and what goes wrong and when. Ask for no praise or summary.
- **Read-only.** The agent edits no files and posts nothing.
- **In a group, the whole request and one part of the diff.** Each agent can
  read the other parts and reports only on its own.

## The findings

- **Confirm each finding in the code.** Open the file and line before you act on
  it. A finding can be wrong.
- **Fix each confirmed fault that belongs to the request.** Report a confirmed
  problem in code the change doesn't touch; don't fix it.
- **Tell the user about every finding.** List what you fixed, what you left and
  why, and what you couldn't confirm.
