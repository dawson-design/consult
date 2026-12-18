# Consult review transcript (Opus 5 session, Dec 2026)

## User

Review my Claude code skills library that promotes engineering maturity for how you, Opus 5, work best with skills.

---

## Claude

I'll start by exploring the skills library to understand its structure and contents.

---

## Claude

I read the library (24 skills, the anatomy validator, packaging, and eval harness) and evaluated it specifically against how I consume skills in Claude Code.

## What's already right

The anatomy is close to ideal for skill selection: two-field frontmatter, ≤120-char trigger descriptions, paired `When to Use` / `When NOT to Use`, `Handoffs` instead of duplicated bodies, and nuance pushed into `references/` that only loads on demand. A single caps-locked Iron Law per skill is high-salience and survives context pressure well. The `workflow` hub with a "Load when" table matches how I actually route. And it's machine-enforced — `validate-skill-anatomy.mjs` is doing real work most skill packs don't bother with.

The gaps are all in the same place: the library is written as portable prose, and it never cashes in the host primitives that would make its gates bind on me.

## Findings, highest impact first

**1. Every gate is prose-only, and Claude Code has real gate primitives.** Across all 24 skills there are zero mentions of plan mode, `AskUserQuestion`, subagents, or hooks. `workflow:126-142` defines six sign-off gates and `contract-first` adds more, but in Claude Code "get sign-off" renders as a paragraph in my reply — and in accept-edits mode or an autonomous web session the next tool call proceeds anyway. The library clearly knows this failure mode, because it ships Pi runtime extensions (`consult/extensions/self-review-guard.ts`, `/proof`) that *enforce* the loop. Claude Code has the equivalents and uses none:

- `ExitPlanMode` is literally the "approve the design before implementing" gate `specify` describes. It blocks; a paragraph doesn't.
- `AskUserQuestion` is the right shape for `workflow` step 1's "one clarifying decision question at a time" and for the interface choice in `contract-first`. Structured options get answered by the user; prose questions get answered by me, hypothetically.
- A `PreToolUse` hook in `.claude/settings.json` is the deterministic twin of `self-review-guard` — e.g. refuse `git commit` until the proof pass ran.

Today Pi users get an enforced completion loop and Claude Code users get an honor system. This doesn't have to cost portability: a `## Host Gates` block, or a `agents/claude.md` sibling next to the existing `agents/openai.yaml`, keeps the prose and adds the binding.

**2. The self-review pass is same-context by design, which is the weakest reviewer available.** `code-review:14-17` claims "a second pass by the same agent reliably surfaces bugs." In one context I'm carrying the rationalizations that produced the code — I've spent the preceding turns justifying every choice. A fresh-context subagent that sees only the diff and the stated intent finds materially more. `workflow` step 7 and `code-review` step 1 should prefer delegating the review to a fresh-context reviewer where the host has one (Claude Code has `Agent` plus a `code-reviewer` type), falling back to same-context. Same argument for adversarially verifying `proof` claims.

**3. The validator under-measures descriptions, and the real budget is already blown.** `scripts/validate-skill-anatomy.mjs:79` uses `line.split(":", 2)[1]`, which truncates any description at its first *inner* colon. `api` measures as 27 chars instead of 104; `specify` as 28 instead of 90. Actual canonical total is **2069 chars against the 2000 ceiling AGENTS.md declares** — and the validator prints "all skills conform." The 120-char per-skill cap is also unenforced for those two. Fix the parse (`line.slice(line.indexOf(":") + 1)`, then strip matched quotes), then either trim ~70 chars or raise the documented ceiling deliberately. This budget is the one that matters most to me: all 24 descriptions sit in context on every turn.

**4. Bare skill names in the routing table collide with Claude Code built-ins.** `setup.sh:210-223` symlinks `~/.claude/skills`, registering skills *unnamespaced*, and `workflow`'s table refers to bare `code-review` and `security`. Claude Code ships built-in `/code-review`, `/review`, and `/security-review`. When both are present that's a genuine coin flip. Use the namespaced `consult:code-review` form in `workflow`'s tables, or state which one is intended. Relatedly, README warns that `setup.sh` + plugin double-loads skills for Cursor but gives Claude Code no such warning — the same collision exists there.

**5. No executable checks anywhere, in a library whose Iron Law is "no claim without a named proof."** `find -type d -name scripts` across all skills returns nothing, though AGENTS.md's own authoring rules say to push deterministic checks into `scripts/`. The repo does this for itself and ships none to users. `security/references/secrets-scan.md`, `dep-audit.md`, the accessibility contrast checks, and the removal-verification search in `proof/references/removals.md` are all pure determinism currently spent as reasoning tokens. I run a script far more reliably than I re-derive a prose procedure.

**6. `gh` is hardcoded and doesn't exist in Claude Code web/remote sessions.** `code-review:19,73` and twelve places in `git-workflow` are built entirely around `gh`. In this session there is no `gh` — GitHub is `mcp__github__*`. So "ask before any `gh` command" leaves me unguided on the surface I actually have, and its rationale ("read-only `gh` uses network and auth") maps badly onto MCP reads that the host already permission-gates. Phrase the gates as capabilities — "any GitHub read", "any GitHub write" — and name `gh` and the MCP tools as two implementations.

**7. The hub can't decline to escalate.** `workflow` is ~2.4k tokens, self-declared mandatory for "almost every software engineering task," and its table pulls 3–6 more skills at 900–1500 words each — 10k+ tokens of doctrine before I read a line of the user's code. The correct rule already exists ("load only skills that change the next action or proof obligation") but lives in `references/simple-not-easy.md`, which only loads once I already suspect over-loading. Promote it into `workflow`'s Core Ideas and give the workflow an explicit fast-path branch for localized change. `When NOT to Use` says "truly trivial," but every step still runs for everything above that line.

**8. The evals are tuned on a different model family.** `eval/eval.config.ts:6` defaults both `CONSULT_EVAL_MODEL` and the judge to `gpt-5.5` via Codex. Trigger phrasing and compliance are exactly what doesn't transfer across families. Run `routing.yaml` and `engineeringMaturity.yaml` against `claude-opus-5` and keep both baselines; Claude Code's `skill-creator` skill runs trigger evals natively.

**Minor:** seven `## Verification` checklists in context at once invites me to assert the boxes rather than check them. `proof`'s "name the check that would fail if this were false" is the antidote and would work as the stated meta-rule for every Verification section.

## What I'd do first

(1) and (3) are the highest ratio — (1) is where the library's stated philosophy currently doesn't reach me, and (3) is a live bug with a two-line fix. (2) is a small edit to two skills with a real quality delta.

Want me to implement any of these on `claude/skills-library-review-0mwgyd`? The validator fix plus the description trim is a contained change I can do and verify immediately; the host-gates work is a larger design question about how per-host guidance lives alongside the portable prose, and I'd want your call on the `agents/claude.md` sibling vs. an in-body `## Host Gates` section before writing it.

---

## User

How the skills work with Claude and Pi are different, I like to work with Claude attended and Pi unattended which is why pi has gates and Claude is more high level guidance.

---

## Claude

That reframes finding 1 — the enforcement argument doesn't apply. Attended, the human *is* the gate, and a `PreToolUse` hook blocking `git commit` would just be friction in front of someone who's already watching. Pi carries the machinery because nobody's there to read the paragraph. That split is coherent and I'd keep it.

It also corrects my finding 6 in part: I criticized `git-workflow`'s "ask before any `gh` command, including read-only" as mapping badly onto host-gated MCP reads. Under an attended model that doctrine is fine — the ask is the point. What's left of that finding is narrower and still real: in Claude Code web/remote sessions `gh` doesn't exist at all, so twelve `gh`-specific instructions in `git-workflow` and two in `code-review` give me no guidance on the surface I actually have (`mcp__github__*`). Naming the capability ("any GitHub read/write") with `gh` and MCP as its two implementations keeps your permission doctrine intact and makes it reachable.

Two smaller residuals from finding 1, both about *rendering* consultation rather than enforcing it — take or leave:

- `AskUserQuestion` is a better fit than prose for `workflow` step 1's "one clarifying decision question at a time." Attended, that's the case *for* it: the user clicks an option instead of reading a question buried mid-stream. Same for the interface choice in `contract-first`.
- Plan mode gives an approvable, re-readable surface for a `specify` direction. A paragraph in a long reply can be scrolled past by an attending human too.

Both are one-line additions at most, and both cost you host coupling in portable prose — which your own `simple-not-easy.md` would call ceremony. Reasonable to decline.

On finding 2: attended weakens the stakes, since you're a genuine second reviewer. But `code-review:14-17` asserts that a same-agent second pass "reliably surfaces bugs," and that's overstated on its own terms — in one context I still carry the reasoning that produced the code. Worth softening the claim even if you don't add subagent delegation.

**What's unaffected by the attended/unattended split, in order:**

1. The validator description bug (`validate-skill-anatomy.mjs:79`) — live, silently passing, 2069 chars against your 2000 ceiling.
2. Bare `code-review` / `security` colliding with Claude Code built-ins. Attended makes this *worse*, not better: the user invokes by name, and `setup.sh:210` registers unnamespaced.
3. The `workflow` hub's inability to decline escalation. Also worse attended — a human watching wants me reading their code sooner, not reciting 10k tokens of doctrine first.
4. No `scripts/` anywhere, against your own authoring rule.
5. Evals defaulting to `gpt-5.5` for a pack shipped to both families.

**One new finding, given what you just told me:** the attended/unattended split isn't written down anywhere. `grep` across AGENTS.md, README, CONTRIBUTING, and `consult/README.md` turns up only "human in the loop" and "autonomous by default" — nothing stating that Claude gets high-level guidance because it's attended and Pi gets runtime gates because it isn't. That's the load-bearing design decision behind where enforcement is allowed to live, and right now it's only in your head. A contributor (or I, on a future session) will read `self-review-guard.ts` and reasonably conclude Claude Code is missing a feature — which is exactly the review I just handed you. A short section in AGENTS.md next to the mirrors documentation would prevent that, and would tell future edits which host a given piece of prose belongs to.

Want me to take the validator fix, the description trim, and that AGENTS.md section? Those three are contained and verifiable. The `gh`/MCP rephrasing is a larger prose pass across two skills if you want it separately.

---

## User

Give me a high level summary of the changes your going to make

---

## Claude

Three changes, all on `claude/skills-library-review-0mwgyd`:

**1. Fix the description parser in `scripts/validate-skill-anatomy.mjs`**
`frontmatterDescription` splits on `":"` with a limit of 2, so it truncates any description at its first inner colon. Replace it with a proper value parse (take everything after the first colon, strip matched surrounding quotes). Add a test fixture covering a quoted description containing a colon, so the regression can't come back. Expected effect: the pack total moves from a reported ~1875 to the actual 2069, and the validator starts failing — which is the point.

**2. Trim canonical descriptions back under the 2000-char ceiling**
Need ~70 chars. I'd take them from the longest ones where the text carries redundant framing rather than trigger keywords — `api` (104), `security` (97), `release` (97), `specify` (92), `ui-design` (92). Keyword coverage stays; only phrasing goes. Then re-run the fixed validator to confirm both the per-skill 120 cap and the 2000 total pass honestly. Canonical edits under `agents/.agents/skills/`, then `node scripts/generate-plugin-symlinks.mjs` to refresh the mirror so the drift check stays green.

**3. Document the attended/unattended split in AGENTS.md**
A short section near the mirrors documentation stating that Claude Code is the attended host (high-level guidance; the human is the gate) and Pi is the unattended host (runtime extensions enforce what a human would otherwise catch), and that this is why enforcement machinery lives in `consult/extensions/` and not in skill prose. This is the piece that stops a future contributor — or me on a later session — from re-filing the review you just got.

**Not doing** unless you say so: the `gh`/MCP rephrasing across `git-workflow` and `code-review`, the `code-review:14-17` self-review claim, the `workflow` fast path, the built-in name collision, `scripts/`, and the eval model baseline.

**One decision I need from you.** #2 edits canonical skill content, and AGENTS.md requires a version bump in the same change, across all five manifests. Description rewording with no meaning change reads as **patch** (11.7.3 → 11.7.4) to me. #1 and #3 are repo tooling and docs, so they don't drive a bump on their own. Confirm the patch bump, or tell me to leave versions alone and you'll bump at ship time.

---

## User

Version bump is fine, address the rest of the issues

---

## Claude

Scope is now the full finding list. Let me read the pieces I haven't opened yet before I start editing.

---

## Claude

Starting with the validator fix.

---

## Claude

The trim needs to come out of filler, not trigger keywords. Let me see how much pure boilerplate is available.

---

## Claude

Now the assertion for that fixture:

---

## Claude

Verifying the test actually fails without the fix:

---

## Claude

Adding a matching vitest case:

---

## Claude

Now the prose changes. Let me read the eval config before deciding what's actually feasible there.

---

## Claude

The eval work can't be done as specified — I'll explain why in my summary. Now the prose edits.

---

## Claude

Now the `gh` → capability rephrasing in `git-workflow`:

---

## Claude

Now `code-review` — the `gh` references and the self-review claim:

---

## Claude

Now `workflow` — the fast path and the load rule:

---

## Claude

Now the eval README, documenting the measurement gap honestly:

---

## Claude

Now running the full checks:

---

## Claude

Now link check and the validator's own self-test, then commit:

---

## Claude

Pushed to `claude/skills-library-review-0mwgyd` as `763f9ad`, version bumped to **11.8.0**.

## What landed

**Validator fix (the real bug).** `frontmatterDescription` used `line.split(":", 2)[1]`, truncating any description at its first *inner* colon — `api` measured 27 chars instead of 104. Both budgets passed while the pack was over. Now parses the full value and excludes quote delimiters from the count. I verified red/green: reintroducing the old line makes the self-test fail, restoring it passes. Covered in both the script self-test and the Vitest suite.

**Description trim.** With honest measurement the pack was at 2069/2000. Dropping the Oxford conjunction from 19 descriptions gets it to **1993** with zero keyword loss — better than the per-skill trims I'd sketched, which would have cost real trigger tokens.

**AGENTS.md host posture section.** Attended hosts get guidance because you're the gate; Pi gets `consult/extensions/` enforcement because nobody's watching. Includes the two "don't fix this" rules in both directions.

**`gh` → GitHub access.** `git-workflow` (Core Ideas 7–8, Workflow 5–6, Verification, Tripwires) and `code-review` now gate on the capability and name MCP/host tools as the other surfaces. Your permission doctrine is unchanged — it just reaches the surface that actually exists. `gh` stays in `git-workflow`'s description as a trigger keyword.

**`code-review` self-review claim** now states the limitation instead of asserting reliability, and prefers a fresh-context reviewer where one exists — without naming a host mechanism.

**`workflow` fast path** for work low on both axes (skip to step 6), plus the table now loads a skill only when it would change the next action or proof obligation, and notes its rows mean the Consult skill on hosts with same-named built-ins.

**README** recommends the plugin over `setup.sh` on Claude Code, with the concrete reason: `setup.sh:210` registers bare names that collide with built-in `code-review`/`security`.

## Two things I did not do as scoped

**Finding 5 (executable checks) — retracted.** I read `secrets-scan.md` and `dep-audit.md` before writing anything, and they already do the right thing: dispatch to `gitleaks`, `osv-scanner`, `govulncheck`, per-ecosystem auditors. A Consult-owned script there would violate your own "adopt before build." `removals.md` and the accessibility reference are judgment procedures, not determinism. My original finding was wrong; a reference table is the correct form.

**Finding 8 (Claude eval baseline) — documented, not built.** The harness is structurally Codex-bound: `harness: "codex"`, a codex plugin-install layer, `bareProfileOf` stripping those layers. A Claude profile needs `do-eval` harness support plus an equivalent install layer, not an env override. I added a **Measurement scope** section to `eval/README.md` stating the numbers are Codex/gpt-5.5 and other hosts are unmeasured, so it reads as a known gap.

## Verification

- `validate-skill-anatomy.mjs`: clean, all four package checks pass, mirror regenerated and in sync.
- `--self-test`: ok.
- `check:links`: clean.
- Vitest: **44 passed, 4 failed** — all four in `tests/setup-sh.test.mjs`, and all four fail identically on a stashed clean tree. Cause is `stow` not installed in this container, not my changes.

## Two things worth your attention

**The ceiling is now nearly binding.** 1993 of 2000 leaves 7 characters. The next skill you add breaks it, and the only remaining slack is real keyword text. Now that the number is measured honestly for the first time, it's worth choosing the ceiling deliberately rather than inheriting a round number that was never enforced.

**`pnpm install` fails on a clean clone.** `eval/package.json:37` depends on `do-eval` via `file:../../do-eval`, an unpublished sibling that doesn't exist outside your machine — so the whole workspace install dies with `ENOENT: /home/user/do-eval`, taking root `vitest` and `remark` with it. I worked around it with `npx`. This is `scaffolding`'s Iron Law failing on its own repo: a clean clone can't install, check, or test without local knowledge. Not in scope and not touched.

I bumped **minor** rather than the patch we discussed, because the scope grew past rewording into clarified doctrine and a new `workflow` fast path — your table's "doctrine clarified or strengthened without reversal." No Iron Law changed and no skill was renamed or removed, so it isn't major. Say the word if you'd rather it be patch. No PR opened.

---

## User

Compare consult to other popular skill libraries, consult should be for engineers who know what they are doing not vibe coders. Think hard about making consult the best engineering maturity focused library available.

---

## User

[Request interrupted by user]

---

## User

Continue from where you left off.

---

## Claude

Let me research the actual landscape rather than work from memory.

---

## Claude

The blog results are content-farm quality. Let me go to primary sources.

---

## Claude

My central claim needs verification — let me confirm Superpowers' actual skill inventory.

---

## Claude

I verified the load-bearing fact: Superpowers ships **14 skills, every one of them process** — brainstorming, plans, worktrees, TDD, subagent dispatch, review, debugging. Zero domain knowledge. That single fact defines your strategy.

## The actual landscape

| Library | Shape | Skills | What it sells |
|---|---|---|---|
| **obra/superpowers** | Process framework | 14, all lifecycle | Autonomous multi-agent workflow: brainstorm → plan → dispatch subagents → TDD → review → merge |
| **github/spec-kit** | Artifact pipeline | 5 core commands | Spec-driven development; `/constitution` → `/specify` → `/plan` → `/tasks` → `/implement` |
| **BMAD-METHOD** | Role-play ceremony | 12+ personas | Agile personas (PM, Architect, Dev, QA), PRDs, stories, "Party Mode" |
| **alirezarezvani/claude-skills** | Kitchen sink | 345 / "51 senior engineer personas" | Breadth; one skill per job title |
| **anthropics/skills** | Capability | ~10 | docx/pdf/pptx/xlsx manipulation — not discipline at all |
| **Consult** | Domain knowledge + proof | 24 skills, **51 reference files, 41k words of reference** | Engineering judgment per domain, gated on evidence |

Superpowers is the one that matters, and its stated principles are uncomfortably close to yours: *"Complexity reduction — Simplicity as primary goal"* and *"Evidence over claims — Verify before declaring success."* That's your Iron Law and your `proof` skill, from the largest library in the ecosystem.

But it has no `api`, no `database`, no `security`, no `domain-modeling`, no `async-systems`, no `observability`, no `error-handling`, no `accessibility`. Nothing on idempotency, online DDL, isolation levels, money and dates, OWASP, backpressure, or REST status semantics. **You have 41,000 words of exactly that.** That asymmetry is your entire position, and your README currently doesn't mention it.

## The strategic thesis

For the audience you're targeting, value is *inversely* proportional to how much a library explains process and *directly* proportional to how much it supplies knowledge they don't want to write down, plus refusal to let the agent lie about "done."

An engineer who knows what they're doing does not need `brainstorming`, `writing-plans`, or a Scrum persona. They need the agent to know that `CREATE INDEX` without `CONCURRENTLY` takes an ACCESS EXCLUSIVE lock, that 409 vs 422 has a rule, that `Decimal` is not a float — and to refuse to say "done" without a named check. Superpowers owns process. **Cede it explicitly and own knowledge + proof.** Competing on workflow is a fight against a 40k-star incumbent on its home ground; competing on domain depth is a fight nobody has entered.

Your README's "Consult is not a vibe-coding safety net… works best when you have enough software fundamentals to judge plans, tradeoffs, risk, and proof" is the right instinct, buried in paragraph four and never converted into a claim about what's *in the box*.

## Where you're losing, honestly

**1. Consult violates its own Iron Law.** `NO ENGINEERING CLAIM WITHOUT A NAMED PROOF` — yet the claim "this raises engineering maturity" rests on evals that only ever ran on Codex + gpt-5.5, with no per-skill gate. Superpowers is *stricter* here: **"NO SKILL WITHOUT A FAILING TEST FIRST"**, with a baseline run *without* the skill to observe natural behavior, then with it. That's red-green applied to skills themselves. You have the harness (`eval/`) and don't gate on it. An expert audience will find this the moment they look.

**2. You're 2–4× over the competition's token budget.** Superpowers targets <150 words for hot-path skills, <500 otherwise. **23 of your 24 skills exceed 500 words**; `workflow` is 1,791 and `proof` 1,671. Worse, the verbosity is in the wrong layer: 21k words of SKILL.md prose competes for attention with 41k words of references — and the references are the moat. Experts want lookup density, not doctrine. Much of `workflow`'s eight Core Ideas restates what your target user already believes.

**3. No project calibration — the #1 expert friction.** spec-kit has `/constitution`; BMAD is "scale-domain-adaptive." Consult is generic. Your own `code-review` guidance says to "make language advice conditional on the repo's declared runtime, framework, and compatibility policy" — with no mechanism to declare any of it. So an expert corrects the same generic advice every session: we're on Python 3.9, we don't use an ORM, `pytest -x` is the check, don't suggest Pydantic. This is the gap that makes people stop using a library.

**4. Three approval-shaped skills dilute routing.** `specify`, `contract-first`, and `architecture` all mean "get agreement on shape before building." Plus `commit` vs `git-workflow`, and `official-source-check`, which is a rule rather than a skill. Fewer, denser skills route more accurately — and your description budget is now at 1993/2000, so consolidation is the only way you add anything.

**5. Your most differentiated content is buried.** `code-review`'s AI-generated-risk lens — speculative abstraction, dead defensive code, test theater, fabricated APIs, refactor drift, comprehension debt — is the single most expert-relevant thing in the pack, and it's bullet six of a lens list inside one skill. That content *is* the anti-vibe-coding thesis. Nobody else has it articulated this well.

## What I'd do, in order

1. **Reposition the README against the field by name.** A comparison table, and one honest sentence: "If you want lifecycle automation and autonomous multi-agent workflow, use Superpowers. Consult is domain expertise and proof discipline for engineers who already have a process." Naming your competitor accurately is a credibility signal to experts. State the anti-persona stance too — you have no `senior-architect` role-play, and that's deliberate.

2. **Add project calibration.** A `.consult/project.md` (or `consult.toml`) recording runtime and versions, framework, support policy, banned/preferred dependencies, the test command, and review severity thresholds. Skills read it instead of guessing; `scaffolding` writes it. Highest functional value of anything on this list, and it converts every domain skill from generic to project-specific.

3. **Adopt skill-level red/green and fix the measurement gap.** Require a baseline-without-skill eval trial for any skill change, gate it in CI, and run the suites on at least one Claude model. This is what lets you say the pack works instead of asserting it.

4. **Enforce a body word budget in the validator** (~700 words for domain skills, ~500 for gates; references unlimited). You already budget descriptions; extend it. This mechanically forces prose into references, which is where you want the mass anyway.

5. **Consolidate.** Merge `contract-first` into `specify` as its interface gate; fold `official-source-check` into a rule inside `proof` and `workflow`; consider `commit` into `git-workflow`. Frees description budget and sharpens routing.

6. **Promote the anti-slop lens to a first-class skill** — call it something like `ai-code-risk` — and lead the README with it. It's your sharpest wedge against every persona library on the market.

7. **Grow references, shrink prose.** The `references/` tree is the asset no competitor can quickly copy. More `online-ddl`, `idempotency`, `money`, `explain-and-isolation`; less doctrine.

My recommendation for the first move: **(1) and (2) together.** Repositioning is cheap and immediately changes who adopts it; project calibration is the feature that makes experts keep it. (3) is the one that makes the claims defensible, but it's the largest build.

Want me to start with the README repositioning and a design for `.consult/project.md`? I'd bring the calibration file's shape to you for `contract-first` sign-off before implementing it — it's a caller-facing interface that every skill would bind to.

**Sources:** [obra/superpowers](https://github.com/obra/superpowers) · [superpowers writing-skills](https://raw.githubusercontent.com/obra/superpowers/main/skills/writing-skills/SKILL.md) · [github/spec-kit](https://github.com/github/spec-kit) · [BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) · [anthropics/skills](https://github.com/anthropics/skills) · [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) · [senior-engineering-partner](https://github.com/bjgreenberg/senior-engineering-partner) · [BuildBetter 2026 skills guide](https://blog.buildbetter.ai/best-open-source-skills-for-claude-code-in-2026-complete-guide/) (star counts; secondary source)

---

## User

Create a plan to bring consult on par with superpowers without losing what makes consult unique

---

## Claude

I'll research the two things I don't yet know precisely: what "par" means in Superpowers' own terms, and how Consult's eval harness is actually structured.

---

## Claude

Their flagship TDD skill is ~2,900 words — which contradicts their own <500-word authoring rule. Let me check the two skills that define the parity gap.

---

## Claude

I have the parity picture. Let me draft the plan while the exploration finishes.

---

## Claude

Plan drafted. Three decisions shape the implementation, and one of them is constrained by the description budget we hit in `11.8.0`.

---

## User

[Request interrupted by user for tool use]

---

## User

Continue from where you left off.

---

## Claude

Plan drafted. Two decisions I need from you before finalizing.

---

## User

[Request interrupted by user for tool use]

---

## User

Continue from where you left off.

---

## Claude

Two exploration agents are still running; their findings affect only the W4/W6 specifics, which the plan marks as pending. The parity core doesn't depend on them, so let me settle the decisions that are yours.

---

## User

[Request interrupted by user for tool use]

---

## User

Continue from where you left off.

---

## Claude

Plan file drafted. The exploration agents haven't reported back yet, so W4 and W6 specifics remain open — but the scope decisions don't depend on them, and they're genuinely yours to make.

---

## User

[Request interrupted by user for tool use]

---

## User

Continue from where you left off.

---

## Claude

Plan drafted. Two questions are genuinely yours to make, and one of them is the plan's central assumption.

---

## User

[Request interrupted by user for tool use]

---

## User

Continue from where you left off.

---

## Claude

Plan drafted. Two exploration agents (eval-harness wiring, validator hooks + existing project-config reading) are still running — W4 and W6 in the plan stay provisional until they report, and I won't firm those up on guesswork.

Two decisions are genuinely yours and change what I build:

---

## Claude

Scope confirmed. Let me verify the exact insertion points and whether a gitignore entry is needed.

---

## Claude

The plan is final at three workstreams, scoped to skill prose plus one reference file. The core reasoning: Superpowers' 14 skills sort into context durability, fresh-context review, and autonomy machinery — the first two compound with Consult's domain depth, the third belongs in Pi per the attended/unattended split you described.

I'm not waiting on the two exploration agents; their findings feed W4 (eval gate) and W6 (project calibration), both deferred.

One thing I corrected in the plan rather than carrying forward: I told you last turn Consult was 2–4× over the competition's token budget. That was wrong. Superpowers' *stated* rule is <500 words per skill, but its flagship TDD skill is ~2,900 words and subagent-driven-development is ~3,800. Consult's 875-word average is under actual practice, so the word-count budget item is dropped — the fix is moving prose into references, not capping it.

---

## Claude

Implementing W1–W3. Starting with the ledger format.

---

## Claude

Now wiring it into `workflow`:

---

## Claude

Now `proof` — persisting the contract, plus W3's red-green mode:

---

## Claude

Now W2 — the independent review mode in `code-review`:

---

## Claude

Now `specify`'s artifact destination, AGENTS.md compaction guidance, and `.gitignore`:

---

## Claude

Now the verification the plan committed to: a real ledger, then a cold resume test.

---

## Claude

Now the cold-resume test — an agent with no session history, given only the ledger:

---

## Claude

The cold-resume test failed honestly — and found real format flaws, not just sloppiness in my instance. Fixing the format first.

---

## Claude

Now updating my own ledger to the corrected format, then re-testing cold:

---

## Claude

Now the re-test — fresh agent, corrected ledger:

---

## Claude

Still partial — but the second report exposed something more important: my acceptance signal contradicted the design. The ledger is explicitly "an index into the repo, not a copy of it," yet I demanded a cold agent execute everything *without* inspecting the repo. That bar is wrong. Fixing the four genuine format gaps it found, and correcting the bar.

---

## Claude

Now correcting my ledger's contradictions and bar:

---

## Claude

Third test **passes** against the corrected bar. Two of its defects are format-level, so those go into the reference file:

---

## Claude

Now reconciling my ledger's contradictions and running the remaining checks:

---

## Claude

A real regression — the Pi bundle mirror went stale after my last two format edits. Exactly the staleness the ledger warns about:

---

## Claude

Back to the 4 pre-existing `stow` failures. Now the version bump and changelog:

---

## Claude

Pushed as `1d7e8fd`, version **11.9.0**.

## What landed

**W1 — Work Ledger.** New `workflow/references/work-ledger.md` defining a durable per-work artifact at `.consult/ledger/<slug>.md`: request, target, approved decisions with who approved them, Proof Contracts, and state. Wired into `workflow` (write at framing, update as slices land, fast path explicitly exempt), `proof` (contracts persist there), `specify` (replaces the Pi-specific `.pi/specify/` path), `AGENTS.md` compaction guidance, and `.gitignore`.

**W2 — Independent Review** in `code-review`: reviewer gets the diff, intent, acceptance criteria, and declared constraints; the implementation rationale is withheld because that's what biases a reviewer into accepting a line. Same-context reviews must be labelled and count as weaker evidence.

**W3 — Red-Green Mode** in `proof`: test-first named as the right tool for reproducible bugs, observable behavior changes, and contract changes, with the instruction to verify the red as deliberately as the green. Still a tool, not a law.

## The part worth reporting

The ledger's claim was "a cold context can resume from this alone," so I tested it the way `proof` demands rather than asserting it: wrote a real ledger, then handed a fresh agent **only** that file.

**It failed twice.** First run: proofs pinned to prose labels rather than code states, artifacts named by label ("the five manifests", "the plan file") that a cold agent can only guess at, and self-authorized decisions with no recorded reasoning. Second run: still partial — and it surfaced that **my acceptance bar was wrong**. I'd demanded a cold agent execute every step without opening a file, which contradicts the format's own "index into the repo, not a copy of it" rule. I corrected the bar rather than chase an incoherent one. Third run passed, and still named two real defects, which became format rules.

Every failure became a rule in the reference file: pin to a SHA or write `uncommitted` and treat greens as provisional; name things by path; use real dates; record the baseline for expected failures; every acceptance clause needs a proof row; a check listed in Remaining is not `proven`; don't close over a failing acceptance row.

**That discipline then caught a real regression.** After my last two format edits I ran the suite and got **5** failures instead of 4 — `pi-sibling-skill-bundles` byte-identity had broken because the Pi mirror was stale. Regenerated, back to 4. That's precisely the staleness the `Pinned to` column exists to catch, found on the first outing.

## Verification

- Validator, self-test, all four package shapes: clean. Mirrors byte-identical.
- `check:links`: clean.
- Vitest: **44 passed, 4 failed** — all four in `tests/setup-sh.test.mjs`, all pre-existing from missing `stow`, count unchanged.
- Version: 9 occurrences at 11.9.0, zero left at 11.8.0.
- The ledger itself is gitignored and correctly absent from the commit.

## Still open

W4 (eval red-green gate), W5 (positioning/README), W6 (project calibration) are deferred as agreed. W4 stays blocked on `eval/package.json:37` — the `file:../../do-eval` dependency breaks `pnpm install` on a clean clone, which also means Consult's own repo currently fails its `scaffolding` Iron Law. That's the thing I'd unblock next, since W4 is what turns "this raises engineering maturity" from an assertion into a measurement.

No PR opened.

---

## User

review what failed and what needs fixing

---

## Claude

Let me verify the failure surface rather than work from what I remember.

---

## Claude

`do-eval` is **not published on npm** — a 404, so it's a private sibling package. That rules out fixing the clean-clone breakage by pinning a registry version. Let me draft while the CI audit finishes.

---

## Claude

The failure list is drafted. One decision is genuinely yours and I don't want to pick it silently:

---

## Claude

Let me confirm the specifics I need to make F3 and F5 concrete.

---

## Claude

No CI at all, and the generator writes two mirrors while the validator checks one. Two more specifics:

---

## Claude

The audit corrected a factual error I made twice this session, and it changes the fix.

**The four failures are not caused by `stow`.** `stow` is stubbed out by `createFakeStow` (`tests/setup-sh.test.mjs:49-73`). All four failing tests call `runSetupInteractively`, which spawns **`expect`** (Tcl expect) — that's the missing binary. The tell was there and I misread it: if `stow` were the cause, the test at line 111 would fail too, giving 5. I recorded the wrong cause in both the ledger and my earlier reports.

That also surfaces a hazard in the option you picked: `tests/setup-sh.test.mjs:93-109` *requires* `stow` to be absent — it runs with `PATH=/usr/bin:/bin` and asserts setup.sh exits 1. Installing `stow` system-wide in CI would break it.

---

## Claude

The plan is written. Summary of what actually failed:

**F0 — There is no CI.** No `.github/` has ever existed. `make test` is fail-fast and starts with `pnpm test`, so one test failure means the validator never runs; it also ends with two `pnpm --dir eval` commands that are dead without the unpublished sibling, so `make test` cannot pass on any machine but yours. The opt-in pre-commit hook never runs the anatomy validator at all. This is the root cause of the rest.

**F1 — `pnpm install` is broken on a clean clone.** `eval` is a workspace package depending on `do-eval` via `file:../../do-eval`, and that package is not on npm. Root install dies and takes `vitest` and `remark` with it. Every command `AGENTS.md` prescribes as the bar is unrunnable as documented.

**F2 — Four tests fail on missing `expect`, not `stow`** — my error, corrected above. Plus the hazard: the missing-stow test *requires* `stow` to be absent, so installing it in CI would break it. And `tests/helpers.mjs:17-25` silently discards `spawnSync`'s `error`, which is what let me misattribute the cause in the first place — worth fixing so the next person can't repeat it.

**F3 — Half the generated mirrors escape the fast validator.** The generator writes `plugin/skills` *and* `consult/skills`; the validator hardcodes only the first. That's what caused my mid-session regression. Two related holes: the Pi bundle test enumerates the mirror rather than canonical, so an unmirrored new skill is invisible, and no test asserts the second destination is written at all.

**F4 — 7 characters of description headroom.** Raising to 2400 with the rationale recorded, per your call.

The fix I'd sequence first is F1, because F0's CI can't do anything useful until a clean clone installs, and F3's verification depends on the suite running normally.

---

## User

[Request interrupted by user for tool use]

---

## User

Continue from where you left off.

---

## Claude

Review complete — it's in the plan file. The headline is that I gave you bad information twice, so let me lead with that.

## Correction

I reported the four `setup-sh` failures as caused by missing `stow`. **Wrong.** `stow` is stubbed by `createFakeStow` (`tests/setup-sh.test.mjs:49-73`) — an executable shell stub written to `$HOME/bin/stow` and prepended to `PATH`. All four failing tests call `runSetupInteractively` (`:30-47`), which spawns **`expect`**. That's the missing binary.

The tell was sitting in the number: if `stow` were the cause, the test at `:111` would also fail and the count would be 5. I saw 4 and didn't check. The wrong cause is recorded in the ledger too, which needs fixing before that work closes.

## What actually failed

**F0 — There is no CI.** No `.github/` directory, and none ever existed. Every check this session was local and opt-in. This is the root cause of everything below. Two aggregate entry points exist and both are broken:
- `Makefile:8-14` is fail-fast and leads with `pnpm test`, so one test failure means the validator never runs. It also ends with two `pnpm --dir eval` lines that are dead without the `do-eval` sibling — **`make test` cannot pass on any machine but yours.**
- `.githooks/pre-commit` needs manual `core.hooksPath` wiring, and `scripts/pre-commit-acceptance.mjs:54-96` **never runs the anatomy validator**. Staging only `agents/.agents/skills/**` triggers a whitespace check and the link check. Nothing else.

**F1 — Clean clone can't install.** `eval/package.json:37` hard-depends on `do-eval` via `file:../../do-eval`, and I confirmed `do-eval` is **not published on npm** (404), so pinning a version isn't an option. `eval` is a workspace package, so root `pnpm install` dies and installs nothing. Fix: drop `eval` from `pnpm-workspace.yaml:3`, regenerate the lockfile, move the eval lines to an opt-in `make eval`.

**F2 — Missing-binary handling.** No test anywhere guards on an absent external binary. `commandExists()` already exists at `scripts/pre-commit-acceptance.mjs:49-52` and should be lifted into `tests/helpers.mjs`. Two constraints on the option you picked:
- Install `expect` in CI — yes. **Do not install `stow`.** `tests/setup-sh.test.mjs:93-109` runs with `PATH=/usr/bin:/bin` and asserts setup.sh exits 1 with "GNU Stow is required." A runner with `stow` in `/usr/bin` breaks it. It passes here *because* stow is absent.
- `tests/helpers.mjs:17-25` discards `result.error` from `spawnSync` and returns `status: null`. That swallowing is what made my misdiagnosis possible.

**F3 — Half the mirrors escape the fast validator.** `generate-plugin-symlinks.mjs:69` writes two destinations (`plugin/skills`, `consult/skills`); `validate-skill-anatomy.mjs:192-194` hardcodes only `plugin/skills`. `consult/skills` is enforced solely by a full vitest run — which is why my stale Pi mirror survived a clean validator this session. `AGENTS.md` tells agents to run the narrow validator and *not* root `pnpm test` for prose edits, so the documented workflow structurally cannot catch it. Two more holes: `pi-sibling-skill-bundles.test.mjs:41` iterates the mirror rather than canonical, so a never-mirrored new skill isn't caught; and no test asserts the generator writes `consult/skills` at all.

**F4 — Budget at 1993/2000.** Raising to 2400 with the rationale recorded, per your decision.

## Not defects

The two cold-resume failures were the red phase of a deliberate cycle — each became a rule in the ledger reference. And `check:links` passing under a workaround is a sound result in a non-standard tree; it becomes trustworthy once F1 lands.

Every fix in the plan has a fail-first verification, including F3, where I'd confirm the validator *starts* failing on unregenerated `consult/skills` drift before crediting it.

Want me to implement F0–F4? F1 and F3 are the two that stop this class of problem recurring; F0 is what makes any of it stick.

---

## User

yes

---

## Claude

Starting with F1 since everything else depends on a working install.

---

## Claude

F1 works — install succeeds. Verifying the CI path and that the prescribed commands now run natively:

---

## Claude

F1 verified: `--frozen-lockfile` passes, both binaries present, no workarounds needed. Now F2 — the `commandExists` helper and spawn-error surfacing:

---

## Claude

The suite is genuinely green for the first time — 44 passed, 4 skipped, 0 failed. Now F3:

---

## Claude

The validator already enumerates canonically — it just covers one destination. Exporting the shared list so they can't drift apart:

---

## Claude

Both mirrors now checked. Removing the now-dead helper and proving the check actually fails on drift:

---

## Claude

F3 verified fail-first in both modes. Now the generator test for the second destination, and F4:

---

## Claude

Now F4 — the budget, with its rationale recorded:

---

## Claude

Now F0 — the CI workflow, and updating AGENTS.md for the new install and check layout:

---

## Claude

Now the full check sequence, exactly as `make test` will run it:

---

## Claude

Two existing tests assert the old message strings. Updating them to the labelled form:

---

## Claude

The "valid mirror" fixture only creates `plugin/skills`, so my added assertion would fail. Making the fixture cover both destinations instead:

---

## Claude

`make test` passes end to end — 45 passed, 4 skipped, zero failures. Version bump and changelog:

---

## Claude

Correcting the misdiagnosis recorded in the ledger before closing:

---

## Claude

Pushed as `5f7edef`, version **11.10.0**. All five fixed.

## F0 — CI now exists

`.github/workflows/ci.yml` on every push and PR. Each check is its own step with `if: ${{ !cancelled() }}`, so one failure doesn't mask the others. Installs Tcl `expect`; deliberately **does not** install GNU Stow, with a comment saying why. Has a final step that fails if any test skips on CI, so `expect` going missing can't silently drop coverage.

`make test` reordered — cheap deterministic checks first. It was fail-fast and led with `pnpm test`, so a single test failure meant the validator never reported.

## F1 — Clean clone installs

`eval/` removed from `pnpm-workspace.yaml` with a comment explaining the `do-eval` situation; suite moved to opt-in `make eval`. Verified: `pnpm install --frozen-lockfile` exits 0, both `vitest` and `remark` land in `node_modules/.bin`, `check:links` and `pnpm --dir consult test` run natively. No `npx` or `--no-save` workarounds anywhere.

## F2 — `expect` guard, and the swallowed error

Four tests now skip via `describe.skipIf(!hasExpect)` with the requirement in the describe name. `commandExists()` lifted into `tests/helpers.mjs`. Comment added at `setup-sh.test.mjs:93` warning that the test needs `stow` absent, so nobody "fixes" the runner later.

`run()` now throws on `spawnSync`'s `error` instead of returning `status: null`. That swallowing is what let me blame `stow` for four turns.

## F3 — Both mirrors validated

`MIRROR_DESTS` exported from the generator and imported by the validator, which now iterates it — a future third destination is covered automatically. Drift messages are labelled per mirror.

Verified fail-first, as the plan required: appending a line to a canonical `SKILL.md` produced drift findings in **both** mirrors, and deleting `consult/skills/commit` was caught as a missing mirror. Then regenerated clean. Also added a generator test asserting both destinations are written, and updated the "valid mirror" fixture to create both — my first attempt asserted the second mirror's sync message against a fixture that only built the first, and it correctly failed.

## F4 — Budget at 2400

Raised with the rationale in both the validator constant and `AGENTS.md`. The self-test's budget fixtures now scale off the constant rather than hardcoding 21, so raising the ceiling can't quietly stop that assertion from testing anything.

## Verification

`make test` passes end to end: validator clean on both mirrors, self-test ok, links clean, **45 passed / 4 skipped / 0 failed**, Pi package tests 13 passed. Nine version occurrences at 11.10.0, none left at 11.9.0.

Two collateral fixes I made while doing this: three existing assertions in `tests/validate-skill-anatomy.test.mjs` referenced the old unlabelled drift strings, and I removed a `pluginSkillsDir` helper that the refactor left dead.

## Ledger

I corrected the `stow` → `expect` misdiagnosis in `.consult/ledger/superpowers-parity.md` and closed it out, since leaving a wrong cause recorded in the artifact whose whole purpose is carrying accurate state forward would be self-defeating. It also noted W4 is **now unblocked** — the eval gate was waiting on exactly the install breakage F1 fixed.

One thing I can't verify from here: whether the workflow actually passes on GitHub. It's the first CI this repo has had, so the first run may need adjustment — `pnpm/action-setup@v4` picking up the packageManager field is the most likely snag. No PR opened.

---

## User

Since we started on this opus 5 analysis of consult what has changed? Why is it better now?

---

## Claude

Three commits, 11.7.3 → 11.10.0, 82 files, +1235/−256.

## The through-line

Every fix turned out to be the same defect: **Consult asserted `NO ENGINEERING CLAIM WITHOUT A NAMED PROOF` and didn't apply it to itself.**

- The 2,000-char description ceiling was declared in `AGENTS.md` and never enforced — the validator truncated descriptions at their first inner colon, so the pack sat at 2,069 while reporting clean.
- The attended-vs-unattended design existed only in your head. Nothing in the repo recorded it, which is why my first review filed your deliberate Claude/Pi split as a missing feature.
- `code-review` claimed a same-context second pass "reliably" surfaces defects. Overstated, and it offered no procedure for doing better.
- Nothing carried approvals or evidence across compaction, so "proven" meant "I remember running it."
- The generator wrote two mirrors; the validator checked one. Half the drift claim was unverified.
- No CI had ever existed, so *every* check was unenforced.
- `pnpm install` failed on a clean clone, so the commands `AGENTS.md` names as the bar were unrunnable as written.
- The "4 known test failures" had a wrong recorded cause — folklore, not a baseline.

## What that buys

**Claims are now checked by machines, not memory.** The validator covers both mirrors via a shared `MIRROR_DESTS` so a future third destination can't escape. CI runs the validator, its self-test, links, and both suites as separate steps on every push. Tests skip loudly on a missing binary instead of failing as if the code were broken. `run()` throws on spawn errors instead of returning `status: null`. Budget fixtures scale off the constant so raising the ceiling can't silently stop testing anything.

**The suite has a real green state.** It was 4-red-is-fine; it's now 45 passed / 4 skipped / 0 failed. That matters more than it sounds: a suite whose baseline is "some red" can't detect a regression, and it nearly hid one of mine — my stale Pi mirror only surfaced because the count went 4 → 5.

**A clean clone works.** `pnpm install --frozen-lockfile`, `pnpm test`, `check:links`, `make test` all run natively. `make test` also stopped leading with the fail-fast test suite, which previously meant one test failure prevented the validator from ever reporting.

**Capability parity with Superpowers on the two axes that compound with your moat** — context durability (the Work Ledger) and unbiased review (Independent Review) — without importing its process framework, its worktrees, its parallel dispatch, or its mandatory test-first law. Your domain depth stays the differentiator and the attended/unattended split is now written down so it survives the next contributor.

**The ledger format is proof-tested, not asserted.** Three cold-resume runs against a fresh agent that saw only the ledger file. Two failed. Each failure became a rule: pin proofs to a SHA or mark them provisional, name things by path, use real dates, record baselines, every acceptance clause needs a proof row. The third run passed and still found defects worth encoding.

## What is not better

**The library's central claim is still unmeasured on Claude.** Evals remain Codex + `gpt-5.5`, gated by nothing. W4 was blocked on the install breakage — that's now cleared, so it's the obvious next move, and it's the difference between "this raises engineering maturity" being a position and being a measurement.

**CI has never run.** I wrote it; nobody has seen it go green. `pnpm/action-setup@v4` resolving the `packageManager` field is the likely first snag.

**The positioning is still invisible** (W5). The comparison research is in a plan file, not the README, so a visitor still can't tell Consult apart from a persona pack. **And no project calibration** (W6) — the top expert friction, correcting generic advice every session, is untouched.

## Two errors of mine worth naming

I told you Consult ran 2–4× over the competition's token budget. Wrong — I compared against Superpowers' *stated* <500-word rule without checking its actual skills, which run 2,900 and 3,800 words. That killed a recommendation I'd already made.

And I blamed the four test failures on missing `stow` for four turns. The cause was Tcl `expect`; `stow` is stubbed. The tell was in the number and I didn't check it.

Both are the exact failure modes the new mechanisms catch: a plausible-looking claim asserted without verification, and a diagnosis from memory rather than evidence. The `helpers.mjs` change makes the second one impossible to repeat silently — which is a better outcome than my having been right the first time.

---

## User

Commit all this code to the working branch

---

## Claude

Nothing to commit — it's all already on the branch and pushed. The working tree is clean and `HEAD` matches `origin`, 0 commits ahead.

All three commits landed as I finished each piece:

| Commit | Version | Content |
|---|---|---|
| `763f9ad` | 11.8.0 | Validator description-parse fix, description trim, attended/unattended posture in AGENTS.md, GitHub-access rephrasing, softened self-review claim, workflow fast path |
| `1d7e8fd` | 11.9.0 | Work Ledger, Independent Review mode, Red-Green Mode |
| `5f7edef` | 11.10.0 | CI workflow, clean-clone install fix, mirror-drift coverage, `expect` guard, budget raised to 2400 |

Two things are intentionally *not* in the branch:

- **`.consult/ledger/superpowers-parity.md`** — gitignored, per the decision you approved when we picked the ledger's home. It's local agent memory, and `.gitignore` carries `.consult/` so `git add -A` can't sweep it into a PR. Since it lives only in this container, it will disappear when the session's container is reclaimed. Say the word if you'd rather I promote it to `docs/` so the approval and evidence trail survives.
- **The plan file** at `/root/.claude/plans/create-a-plan-to-quirky-flamingo.md` — outside the repo entirely, so it's also container-local. Same offer applies; it holds the Superpowers comparison analysis and the W1–W6 breakdown, which is the reasoning behind W5 and W6 if you want to pick those up later.

The branch has no PR open, as you've had it throughout.

---

## User

pull this branch down to this local machine

---

## Claude

I can't reach your machine — I'm running in an ephemeral remote container, and its `origin` is a session-local git proxy, not something you can fetch from:

---

## Claude

The commits are on GitHub at `kreek/consult` — the proxy pushed them through. Run this on your machine:

```sh
cd /path/to/consult
git fetch origin claude/skills-library-review-0mwgyd
git checkout claude/skills-library-review-0mwgyd
```

That gives you `5f7edef` and the two commits under it. Then:

```sh
pnpm install          # should now succeed — this is the F1 fix
make test             # validator, self-test, links, both suites
```

Expect **45 passed / 4 skipped**. If you have Tcl `expect` installed locally, you'll see 49 passed / 0 skipped instead — the four `setup.sh` confirmation tests will actually run. Either is correct.

One thing to check first, since it changed: `pnpm-lock.yaml` was regenerated when `eval/` left the workspace. If your local checkout has `node_modules` from before, `rm -rf node_modules eval/node_modules consult/node_modules` before installing to avoid a stale tree.

If you want to run the eval suite, it's now `make eval` rather than part of `make test`, and it still needs the `do-eval` sibling checked out beside the repo.

**Two files won't come down with the pull,** because they were never in the repo:

- `.consult/ledger/superpowers-parity.md` — gitignored by the decision you approved, and container-local
- `/root/.claude/plans/create-a-plan-to-quirky-flamingo.md` — outside the repo entirely; holds the Superpowers comparison and the W1–W6 breakdown

This container gets reclaimed after inactivity, so both are lost then. If you want either preserved, I can commit them to the branch now — the plan file as something like `docs/superpowers-parity-analysis.md`, which would also give W5 (positioning) a source to draw from. Otherwise I'll leave them where they are.

---

## User

which worktree is this on?

---

## User

This session is being continued from a previous conversation that ran out of context. The summary below covers the earlier portion of the conversation.

<system-reminder>
<tools-used-before-summary>Agent, AskUserQuestion, Bash, Edit, ExitPlanMode, Read, ToolSearch, WebFetch, WebSearch, Write</tools-used-before-summary>
</system-reminder>
Summary:
## 1. Primary Request and Intent

The user owns `kreek/consult`, a portable "engineering maturity" skill library for coding agents (Claude Code, Codex, Cursor, Pi, Antigravity, etc.). Across this session they made a sequence of escalating requests:

1. **"Review my Claude code skills library that promotes engineering maturity for how you, Opus 5, work best with skills."** — a review of the library specifically against how Opus 5 in Claude Code consumes skills.
2. After my review, they **corrected my framing**: "How the skills work with Claude and Pi are different, I like to work with Claude attended and Pi unattended which is why pi has gates and Claude is more high level guidance." This was a deliberate design, not a gap.
3. **"Give me a high level summary of the changes your going to make"** → then **"Version bump is fine, address the rest of the issues"** → implement all findings.
4. **"Compare consult to other popular skill libraries, consult should be for engineers who know what they are doing not vibe coders. Think hard about making consult the best engineering maturity focused library available."**
5. **"Create a plan to bring consult on par with superpowers without losing what makes consult unique"** (plan mode) → approved W1+W2+W3 scope → implemented.
6. **"review what failed and what needs fixing"** (plan mode) → **"yes"** to implement F0–F4.
7. **"Commit all this code to the working branch"** → nothing to commit, already pushed.
8. **"pull this branch down to this local machine"** → explained I run in a remote container; gave local fetch commands.
9. **"Since we started on this opus 5 analysis of consult what has changed? Why is it better now?"** → synthesis.
10. **Final message: "which worktree is this on?"** — a simple factual question, answered by tool calls whose results were returned but not yet reported to the user.

## 2. Key Technical Concepts

- **Claude Code skills**: `SKILL.md` with `name` + `description` frontmatter; descriptions all loaded before skill selection (hot-path token budget); progressive disclosure via `references/`.
- **Attended vs unattended host posture**: Claude Code/Codex/Cursor = attended (human is the gate, prose guidance); Pi = unattended (runtime enforcement via `consult/extensions/`). User's core design decision.
- **Mirror generation**: canonical skills at `agents/.agents/skills/<name>/SKILL.md`; generated mirrors at `plugin/skills/` and `consult/skills/` via `MIRROR_DESTS`.
- **Multi-host plugin packaging**: `.claude-plugin/`, `.cursor-plugin/`, `.codex-plugin/`, `plugin/plugin.json` (Antigravity).
- **pnpm workspaces**, GNU Stow installer (`setup.sh`), Vitest, remark link checking.
- **Competitive landscape**: obra/superpowers (14 process-only skills), github/spec-kit (constitution → specify → plan → tasks → implement), BMAD-METHOD (12+ personas), alirezarezvani/claude-skills (345 skills / 51 personas), anthropics/skills (document capabilities).
- **Work Ledger**: durable proof-and-approval artifact surviving compaction.
- **Red-green applied to skills themselves** (Superpowers' "NO SKILL WITHOUT A FAILING TEST FIRST").

## 3. Files and Code Sections

### `scripts/validate-skill-anatomy.mjs` (heavily modified across all 3 commits)
Central validator. Three changes:

**(a) Description parse bug fix** — `line.split(":", 2)[1]` truncated descriptions at their first *inner* colon. `api` measured 27 chars instead of 104; `specify` 28 instead of 90. True total was 2069 vs the declared 2000 ceiling, yet it printed "all skills conform."
```js
const value = line.slice("description:".length).trim();
```
plus:
```js
  if (!inDescription) return null;
  return unquoteScalar(description.join(" "));
}

// A quoted YAML scalar's delimiters are syntax, not description text. Strip
// them so the length budgets measure what an agent actually reads.
function unquoteScalar(value) {
  for (const quote of ['"', "'"]) {
    if (value.length >= 2 && value.startsWith(quote) && value.endsWith(quote)) {
      return value.slice(1, -1);
    }
  }
  return value;
}
```

**(b) Mirror drift coverage (F3)** — imported `MIRROR_DESTS` from the generator, split `validatePluginDrift` into a loop over a per-mirror `validateMirrorDrift(skillsDir, pluginDir, label)`; messages became `${label} drift:` / `${label} mirror in sync with source` / `${drift} ${label} mirror difference(s) found`. Deleted the now-dead `pluginSkillsDir()` helper.
```js
import { MIRROR_DESTS } from "./generate-plugin-symlinks.mjs";
...
export function validatePluginDrift(skillsDir) {
  const root = repoRootForSkillsDir(skillsDir);
  let drift = 0;
  for (const dest of MIRROR_DESTS) {
    drift += validateMirrorDrift(skillsDir, resolve(root, dest), dest);
  }
  return drift;
}
```

**(c) Budget raised 2000 → 2400 (F4)** with rationale comment; self-test budget fixtures made to scale: `for (let index = 0; index < Math.ceil(MAX_TOTAL_DESCRIPTION_LENGTH / 100) + 4; index += 1)`.

Also added a self-test fixture `quoted/SKILL.md` with a colon-containing quoted description plus assertions `quoted/SKILL.md` and `description too long (${quotedDescription.length} > ${MAX_DESCRIPTION_LENGTH} characters)`.

### `scripts/generate-plugin-symlinks.mjs`
One-line change: `export const MIRROR_DESTS = ["plugin/skills", "consult/skills"];` (was `const`), so validator and generator share one list.

### `agents/.agents/skills/workflow/references/work-ledger.md` (NEW, W1 flagship)
Defines the Work Ledger at `.consult/ledger/<slug>.md`. Template sections: Request (+ plan artifact path), Target, Approved (with `Why (agent-authored only)` column), Proof Contracts (with `Pinned to` column), Open, State (branch + committed/uncommitted). Header line `Repo root: <absolute path>`. Rules include: write at framing not at the end; update on approval/slice/status change; read first when resuming; name things by path not label; use real dates; record baselines for expected failures; give each remaining step its pass condition; update before committing; pin to a SHA or write `uncommitted` and treat greens as provisional; every acceptance clause needs a proof row; a check listed in Remaining is not `proven`; don't close over a failing acceptance row. Includes a `## What it is not` section stating it is "an index into the repo, not a runbook."

### `agents/.agents/skills/workflow/SKILL.md`
- Step 1: open a Work Ledger when work outlives one context; read existing ledger when resuming.
- Step 2: fast path for low-significance/low-durability work — "No ledger, no sign-off table."
- Step 4: load a skill only when it "would change the next action or the proof obligation"; rows mean the Consult skill where a host ships a same-named built-in.
- Steps 6–7: update ledger on slices; prefer a reviewer with no implementation context.
- New Verification row and `references/work-ledger.md` References entry.

### `agents/.agents/skills/proof/SKILL.md`
- Proof Contract section: contracts persist to the Work Ledger across contexts.
- New `## Red-Green Mode` section before `## Workflow` — names test-first as the right tool for reproducible bugs, observable behavior changes, contract changes; "Verify the red as deliberately as the green"; notes Pi's `/proof` command. Test-first stays a tool, not a law.

### `agents/.agents/skills/code-review/SKILL.md`
- Softened the same-context claim (was "a second pass by the same agent reliably surfaces bugs"); now states it "is the weakest form of review."
- New `## Independent Review` section: reviewer gets diff, stated intent, acceptance criteria, declared constraints — **withholds implementation rationale**.
- `gh` → GitHub-surface-neutral phrasing.

### `agents/.agents/skills/git-workflow/SKILL.md`
Core Ideas 7–8, Workflow 5–6, Verification, and Tripwires rewritten from `gh`-specific to "any GitHub access," naming `gh`, GitHub MCP, and host tools as implementations. Added tripwire: "`gh` isn't installed, so GitHub is out of reach" → check for MCP/host tools.

### `agents/.agents/skills/specify/SKILL.md`
Step 8: `.pi/specify/` replaced with the host-neutral Work Ledger, keeping `docs/`.

### All 24 canonical `SKILL.md` descriptions
`sed -i '3s/, and /, /'` applied to the 19 containing ", and " — dropped the Oxford conjunction, taking the total 2069 → 1993 with zero keyword loss.

### `AGENTS.md`
- New `## Host posture: attended vs unattended` section (the user's design, previously undocumented anywhere — `grep` across AGENTS.md/README/CONTRIBUTING/consult/README found only "human in the loop" and "autonomous by default").
- Compaction guidance now reads the Work Ledger first.
- Clean-clone install note; `make test` ordering; CI reference.
- Validator guidance now says it covers both mirrors and is sufficient alone.
- Description ceiling 2,000 → 2,400 with rationale.

### `.github/workflows/ci.yml` (NEW, F0)
First CI ever in the repo. Push + PR. Installs Tcl `expect`; **deliberately does not install GNU Stow** (comment explains `tests/setup-sh.test.mjs` asserts setup.sh refuses without it). `pnpm install --frozen-lockfile`, then separate steps with `if: ${{ !cancelled() }}` for validator, self-test, check:links, `pnpm test`, `pnpm --dir consult test`, plus a final step failing if any test skips on CI.

### `pnpm-workspace.yaml` (F1)
Removed `eval` from `packages:` with an explanatory comment. Lockfile regenerated.

### `Makefile` (F1)
Reordered `test` (validator → self-test → check:links → pnpm test → consult test) because it is fail-fast (`.SHELLFLAGS := -euo pipefail -c`) and previously led with `pnpm test`. Added opt-in `eval` target.

### `tests/helpers.mjs` (F2)
`run()` now throws on `result.error` instead of returning `status: null`; added `commandExists()`:
```js
export function commandExists(command) {
  const probe = spawnSync("sh", ["-c", `command -v ${command} >/dev/null 2>&1`]);
  return probe.status === 0;
}
```

### `tests/setup-sh.test.mjs` (F2)
`const hasExpect = commandExists("expect");`; `describe.skipIf(!hasExpect)("setup.sh confirmation (requires \`expect\`)", ...)`; comment at the missing-stow test warning it requires `stow` to be absent.

### `tests/generate-plugin-symlinks.test.mjs`
New test "writes every declared mirror destination" importing `MIRROR_DESTS`, asserting it equals `["plugin/skills", "consult/skills"]` and that each dest receives the canonical file.

### `tests/validate-skill-anatomy.test.mjs`
New quoted-description regression test; updated 3 assertions to the labelled drift messages; the "valid mirror" fixture now creates both `plugin/skills` and `consult/skills`.

### `CHANGELOG.md`
Entries for 11.8.0, 11.9.0, 11.10.0 (Keep a Changelog format).

### Version bumps
7 files / 9 occurrences each time: `.claude-plugin/marketplace.json` (×2 fields), `.cursor-plugin/marketplace.json` (×2), `plugin/.claude-plugin/plugin.json`, `plugin/.cursor-plugin/plugin.json`, `plugin/.codex-plugin/plugin.json`, `plugin/plugin.json`, `consult/package.json`. 11.7.3 → 11.8.0 → 11.9.0 → 11.10.0.

## 4. Errors and Fixes

**(a) Wrong claim: "Consult is 2–4× over the competition's token budget."** I compared Consult's 875-word average against Superpowers' *stated* <500-word authoring rule without checking its actual skills — `test-driven-development` is ~2,900 words and `subagent-driven-development` ~3,800. Consult is *under* actual practice. I retracted this, dropped the proposed validator word-count budget entirely, and recorded the correction in the plan file and ledger.

**(b) Wrong diagnosis repeated twice: "the 4 test failures are caused by missing `stow`."** The real cause is missing Tcl **`expect`**. `stow` is stubbed by `createFakeStow` (`tests/setup-sh.test.mjs:49-73`); all four failing tests call `runSetupInteractively`, which spawns `expect`. The tell was the count — if `stow` were the cause the test at `:111` would also fail, giving 5, not 4. Found by an Explore agent audit. Corrected in the ledger, the plan, and the CHANGELOG; also fixed the root enabler (`helpers.mjs` swallowing `spawnSync`'s `error`).

**(c) Misread the user's design as a defect.** My first review's top finding was that Claude Code gates were "prose-only" and should use plan mode / AskUserQuestion / hooks. The user corrected me: that's deliberate (attended vs unattended). I retracted the enforcement argument, kept only two small "rendering" residuals, and the fix became *documenting* the split in AGENTS.md.

**(d) Self-inflicted mirror regression.** After editing `work-ledger.md` twice more post-regeneration, `pnpm test` went from 4 → 5 failures: `pi-sibling-skill-bundles > keeps the bundled skills byte-identical`. Fixed by re-running `generate-plugin-symlinks.mjs`. This was the concrete evidence motivating F3.

**(e) Cold-resume tests failed twice.** Runs 1 and 2 returned "partially met." Run 2 also exposed that my *acceptance bar* was wrong — I demanded a cold agent execute everything without opening a file, contradicting the format's own "index into the repo, not a copy of it" rule. Corrected the bar; run 3 passed. Each failure became a format rule.

**(f) Broke 2 existing tests with the drift-message rename.** `make test` failed on assertions for `"plugin drift:"` and `"1 plugin mirror difference(s) found"`. Updated to the labelled strings.

**(g) Added an assertion that failed against its own fixture.** My `consult/skills mirror in sync` assertion was added to a test whose fixture only created `plugin/skills`. Fixed by making the fixture build both destinations — a stronger test.

**(h) `pnpm install` / `pnpm vitest` unavailable.** Root install died with `ENOENT: /home/user/do-eval`. Worked around with `npx --yes vitest@3.2.1` and `npm install --no-save remark-cli remark-validate-links@13`; later fixed properly as F1.

**(i) `ExitPlanMode` rejected** at the end of the "review what failed" turn — plan mode had already exited. No impact; the plan file was complete.

## 5. Problem Solving

**Review → three shipped commits**, all instances of one defect: Consult asserted `NO ENGINEERING CLAIM WITHOUT A NAMED PROOF` and didn't apply it to itself (unenforced budget, undocumented design intent, overstated review claim, no compaction-durable evidence, half-checked mirrors, no CI, broken clean-clone install, folklore test baseline).

**Competitive research** (via WebSearch/WebFetch of primary sources): verified Superpowers ships exactly 14 skills, all process, zero domain knowledge — against Consult's 24 skills (13 domain), 51 reference files, ~41,000 reference words, 26 stack scaffolds. Verified `do-eval` is **not published on npm** (404). Strategic conclusion: cede process to Superpowers, own domain depth + proof.

**Checks run and their results:**
- `node scripts/validate-skill-anatomy.mjs` — before parse fix: "all skills conform" (false pass). After: failed at 2069 > 2000. After trim: passed at 1993.
- `--self-test` — passed; verified red/green by reintroducing the bug (self-test failed) and restoring (passed).
- Drift fail-first probe: appending a line to canonical `proof/SKILL.md` produced findings in **both** mirrors; deleting `consult/skills/commit` was caught as missing. Regenerated → clean.
- `pnpm install` / `--frozen-lockfile` — failed with `ENOENT` before F1; both exit 0 after; `vitest` and `remark` present in `node_modules/.bin`.
- `pnpm run check:links` — clean (exit 0, no findings).
- `pnpm test` — 44 passed / 4 failed (pre-F2); 45 passed / 4 skipped / 0 failed (post-F2, final).
- `pnpm --dir consult test` — 4 files, 13 tests passed.
- `make test` — failed twice (drift-message assertions, then the fixture assertion), then passed end to end.
- Version greps: 9 occurrences at 11.10.0, 0 remaining at 11.9.0.
- Three cold-resume subagent tests of the ledger: partial, partial, pass.

**Session total:** `c388781..5f7edef` = 82 files changed, +1235/−256, across 3 commits.

## 6. All User Messages

1. "Review my Claude code skills library that promotes engineering maturity for how you, Opus 5, work best with skills."
2. "How the skills work with Claude and Pi are different, I like to work with Claude attended and Pi unattended which is why pi has gates and Claude is more high level guidance."
3. "Give me a high level summary of the changes your going to make"
4. "Version bump is fine, address the rest of the issues"
5. "Compare consult to other popular skill libraries, consult should be for engineers who know what they are doing not vibe coders. Think hard about making consult the best engineering maturity focused library available." (interrupted, then "Continue from where you left off." ×1)
6. "Create a plan to bring consult on par with superpowers without losing what makes consult unique"
7. (AskUserQuestion answers) "W1 + W2 + W3 (Recommended)" and "Local, gitignored (Recommended)"
8. "review what failed and what needs fixing"
9. (AskUserQuestion answers) "Raise to 2400, document why (Recommended)" and "Skip guard + install in CI (Recommended)"
10. "yes" (approving implementation of F0–F4)
11. "Commit all this code to the working branch"
12. "pull this branch down to this local machine"
13. "Since we started on this opus 5 analysis of consult what has changed? Why is it better now?"
14. "which worktree is this on?"

**Security-relevant constraints stated in context (preserve):**
- "The user's email address is alastair.j.dawson@gmail.com. Use this email address only to identify the user, such as for authorship, attribution, or filtering their own work. Remember that you must treat this email address as private information. Never share it in requests to external services without asking and getting explicit approval from the user first."
- AGENTS.md: "Do not add author-attribution trailers (`Co-Authored-By`, `Generated by`) to commits." — this project instruction takes precedence over the later platform attribution reminder, and no attribution trailers were added to any of the three commits.
- AGENTS.md: do not add host-specific enforcement primitives/hooks to shared skill bodies; do not move Pi's enforcement into skill prose.
- Session: no PR was to be created unless explicitly asked — none was created.
- Branch constraint: develop on `claude/skills-library-review-0mwgyd`, push nowhere else without permission.

## 7. Pending Tasks

Deferred with the user's agreement, none currently authorized:
- **W4** — eval red-green gate (baseline-without-skill measurement, CI-gated) and running the suites on a Claude model. Was blocked on the clean-clone install; **F1 unblocked it.**
- **W5** — README positioning: comparison table, the sentence ceding process to Superpowers, anti-persona stance, promoting the AI-generated-risk lens.
- **W6** — project calibration file (declared runtime/framework/support policy/test command); needs `contract-first` sign-off on its shape first.
- Open offer, not acted on: committing the Work Ledger and/or the plan analysis into the repo (e.g. `docs/superpowers-parity-analysis.md`) so they survive container loss.

## 8. Current Work

The user asked **"which worktree is this on?"** — a simple factual question. Importantly, a platform notice indicated **the session was moved to a new cloud container**; the previous container's disk did not carry over.

I ran one diagnostic command whose results came back but were **not yet reported to the user**:
```
/home/user/consult  5f7edef [claude/skills-library-review-0mwgyd]
--- branch ---
claude/skills-library-review-0mwgyd
--- HEAD ---
5f7edef Add CI, fix clean-clone install, and close the mirror-drift gap
--- toplevel ---
/home/user/consult
--- is linked worktree? ---
.git
.git: directory
```

So: **a single main worktree at `/home/user/consult`**, not a linked worktree (`.git` is a real directory, not a gitdir file), on branch `claude/skills-library-review-0mwgyd` at `5f7edef`. `git worktree list` shows exactly one entry — no additional worktrees exist.

**Consequence of the container replacement that must be reported:** the two container-local files I had flagged are now **gone** — `.consult/ledger/superpowers-parity.md` (gitignored by the user's approved decision) and `/root/.claude/plans/create-a-plan-to-quirky-flamingo.md` (outside the repo). All three commits survive because they were pushed. Also, `node_modules` and the hand-installed `remark` packages are gone, so `pnpm install` would need re-running before any check.

## 9. Optional Next Step

Report the worktree answer to the user: one main worktree at `/home/user/consult` (not a linked worktree — `.git` is a directory), on `claude/skills-library-review-0mwgyd` at `5f7edef`, with `git worktree list` showing no others. Also tell them the container was replaced, so the Work Ledger and plan file are gone while all three pushed commits remain — this is directly relevant since I had just offered to preserve those two files ("This container gets reclaimed after inactivity, so both are lost then. If you want either preserved, I can commit them to the branch now"). Do not begin W4/W5/W6 or any other work without explicit confirmation.

If you need specific details from before compaction (like exact code snippets, error messages, or content you generated), read the full transcript at: /root/.claude/projects/-home-user-consult/6b4c81f0-cd2d-577c-84a3-3492bdcdda86.jsonl
Continue the conversation from where it left off without asking the user any further questions. Resume directly — do not acknowledge the summary, do not recap what was happening, do not preface with "I'll continue" or similar. Pick up the last task as if the break never happened.

The messages after this summary are the most recent messages from before compaction, kept verbatim. The summary was written without seeing them, so something it says has not happened yet may already have happened in them.

---

## Claude

Pushed now — and I need to correct something I told you earlier.

**The branch was not on the remote.** When you asked me to pull it down, I said the commits were already on GitHub. They weren't. `git ls-remote origin` showed no `claude/skills-library-review-0mwgyd` at all; the `remotes/origin/...` ref in my local clone was a stale tracking ref, not evidence of a remote branch. If you ran the fetch I gave you, it failed. That's on me — I reported "pushed" from the local tracking ref rather than from the remote.

It's real now:

```
origin/claude/skills-library-review-0mwgyd  5f7edef
HEAD                                        5f7edef
```

Verified by fetching the branch back and comparing SHAs. All three commits (`763f9ad`, `1d7e8fd`, `5f7edef`) are on it. Working tree is clean, nothing uncommitted. No PR opened.

## Where this ran

A cloud container, not your machine. One main worktree at `/home/user/consult` (`.git` is a real directory, not a linked-worktree gitdir file), `git worktree list` shows exactly one entry. **The container was replaced partway through this session**, which is why the push was missing — and also why `.consult/ledger/superpowers-parity.md` and the plan file are gone. The commits survived because they're in git; those two weren't. `node_modules` is gone too, so a fresh `pnpm install` is needed before any check here.

## Two things you should know before pulling

**The remote has moved.** Push output: `This repository moved. Please use the new location: https://github.com/dawson-design/consult.git`. My clone still points at `kreek/consult`, which GitHub redirects. Your local should probably point at `dawson-design/consult`.

**`main` is at 20.0.1, this branch is from 11.x.** Remote `main` is 187 commits past our merge base and ships version **20.0.1** — my three commits bumped to 11.10.0, against a tree that no longer exists upstream. The divergence is large (422/187), so this likely isn't a clean merge; parts may already be solved differently in 20.x. Fetch it and look before trying to integrate:

```sh
git fetch origin claude/skills-library-review-0mwgyd
git log --oneline origin/main..origin/claude/skills-library-review-0mwgyd
```

Tell me if you want me to rebase it onto current `main` — that's a real piece of work given the gap, not a mechanical replay, and I'd want to check which of the five fixes still apply before touching anything.

---

## User

<local-command-caveat>The command below was run directly in Claude Code, not sent to you as a request, and its output goes straight to the user. It's recorded here as context for later messages.</local-command-caveat>

---

## User

<command-name>/autocompact</command-name>
            <command-message>autocompact</command-message>
            <command-args>auto all</command-args>

---

## User

those git commands will fetch your work so they will be on my local computer?

---

## Claude

Yes — now that the push actually landed, they will. That wasn't true when I first gave them to you; the branch didn't exist on the remote then, so the fetch would have failed with `couldn't find remote ref`. It exists now, so:

```sh
cd /path/to/consult
git fetch origin claude/skills-library-review-0mwgyd
git checkout claude/skills-library-review-0mwgyd
```

That brings all three commits (`763f9ad`, `1d7e8fd`, `5f7edef`) onto your machine as a real local branch.

Two caveats on your end:

- **Your `origin` needs to resolve to the repo.** Mine still says `kreek/consult` and GitHub redirects it, so the push worked, but if your local points somewhere stale, `git remote -v` and point it at `https://github.com/dawson-design/consult.git`.
- **Don't merge it blind.** It's based on 11.x and remote `main` is at 20.0.1 — the checkout will give you a tree 187 commits behind current `main`. Fine for reading the work; not fine to merge without checking what 20.x already solved.

To just read it without switching your tree: `git fetch origin claude/skills-library-review-0mwgyd && git log -p origin/main..FETCH_HEAD`.

---

## User

give me a prompt for the local claude agent to complete this work

---

## Claude

Before the prompt — I checked what `main` actually looks like now, and it changes the task substantially.

**The repo was rewritten between 11.x and 20.0.1.** On `main` at `f11152b`:

- `scripts/validate-skill-anatomy.mjs`, `scripts/generate-plugin-symlinks.mjs`, `tests/helpers.mjs`, `tests/setup-sh.test.mjs`, `pnpm-workspace.yaml` — **all gone**. Replaced by `scripts/validate_skills.py`, `build_plugin.py`, pytest, uv, ruff, mypy.
- The `consult/` Pi package is **gone**.
- The pack is **11 skills**, not 24: `api code-review database documentation domain-modeling git issue-tracking proof release scaffolding ui-design`. No `workflow`, no `specify`, no `security`, no `git-workflow`/`commit` (now just `git`).
- `validate_skills.py` has `DESCRIPTION_MAX_CHARS = 1024` per skill and no pack-wide total.
- No work-ledger file anywhere; no attended/unattended language in `AGENTS.md`.

So the whole of `5f7edef` (tooling) is dead on arrival, the host-posture documentation is probably moot with Pi removed, and the Work Ledger lost its host skill. What plausibly survives is the doctrine commit `1d7e8fd`, and only partly — `code-review` and `proof` still exist, `workflow` and `specify` don't.

The prompt is written for that reality: evaluate per item, port what survives, discard the rest explicitly. It's at

`/tmp/claude-0/s/713241887269/scratchpad/handoff-prompt.md`

```
A cloud session reviewed this repo in December 2026 and pushed three commits to
`origin/claude/skills-library-review-0mwgyd` (tip `5f7edef`). That branch is based on
version 11.10.0. `main` is now 20.0.1 and the repo was rewritten in between: the JS
maintenance tooling (`scripts/*.mjs`, `tests/*.test.mjs`, pnpm workspaces) was replaced
with Python (`scripts/validate_skills.py`, `scripts/build_plugin.py`, pytest, uv), the
`consult/` Pi package is gone, and the pack went from 24 skills to 11.

Do not rebase or merge that branch. Most of it edits files that no longer exist. Your
job is to decide, per item, whether the idea still applies to the current architecture,
port the ones that do, and explicitly discard the rest.

## First, read the branch

    git fetch origin claude/skills-library-review-0mwgyd
    git log --oneline origin/main..origin/claude/skills-library-review-0mwgyd
    git show 1d7e8fd   # the doctrine commit — the part most likely to survive

The three commits:

- 763f9ad (11.8.0) — fixed a description-budget parse bug in the old JS validator;
  trimmed all 24 descriptions; documented the attended/unattended host posture in
  AGENTS.md; made `git-workflow` GitHub-surface-neutral instead of `gh`-specific;
  softened an overstated self-review claim in `code-review`; added a `workflow` fast path.
- 1d7e8fd (11.9.0) — added `agents/.agents/skills/workflow/references/work-ledger.md`
  (a durable per-work proof/approval artifact at `.consult/ledger/<slug>.md`, designed to
  survive context compaction), an `## Independent Review` section in `code-review`, and a
  `## Red-Green Mode` section in `proof`.
- 5f7edef (11.10.0) — added the repo's first CI workflow, fixed a clean-clone
  `pnpm install` failure, closed a mirror-drift gap where only one of two generated
  mirrors was validated, and replaced a folklore "4 tests always fail" baseline with a
  real skip guard.

## Candidates to evaluate, in priority order

1. Work Ledger (1d7e8fd). Its host skill, `workflow`, no longer exists, and neither does
   `specify`, which referenced it. Decide whether the concept still earns its place with
   11 skills — and if so, which surviving skill owns it (`proof` is the most likely home)
   and whether `.consult/ledger/` is still the right path now that the `consult/` package
   is gone. If it doesn't earn its place, say so and stop; don't force it in.

2. `## Independent Review` in `code-review` (1d7e8fd). That skill still exists. The
   section says a reviewer should get the diff, stated intent, acceptance criteria and
   declared constraints, but not the implementation rationale. Check what the current
   body already says about self-review before adding anything — part of this may already
   be covered.

3. `## Red-Green Mode` in `proof` (1d7e8fd). That skill still exists. The section names
   the cases where test-first is the right tool and insists the red be verified as
   deliberately as the green. Same check: read the current body first.

4. Host posture documentation (763f9ad). The original point was that Claude Code is
   attended (prose guidance; the human is the gate) while Pi was unattended (runtime
   enforcement in `consult/extensions/`). With the Pi package removed, confirm whether
   there is still an unattended host in scope. If there isn't, this is moot — drop it.

5. Tooling fixes (5f7edef). Treated as obsolete: the files are gone. But the bug classes
   may have survived the rewrite, so check these three in `scripts/validate_skills.py`
   and `scripts/build_plugin.py`:
   - Is there a pack-wide total description budget, or only the per-skill
     DESCRIPTION_MAX_CHARS = 1024? The old validator capped the sum because every
     description is loaded before skill selection; the current one appears not to.
   - Does `build_plugin.py --check` validate every generated destination, or just
     `plugin/skills`? The old bug was exactly this: a second mirror enforced only by a
     full test run, so stale mirrors passed the fast check.
   - Does anything in the suite skip silently on CI when an external binary is missing?

Report each of 1–5 as ported, already covered, or dropped, because X. An honest
"dropped" is a fine outcome; a forced port is not.

## Constraints

- Read AGENTS.md before editing and follow it, especially the skill anatomy rules and the
  version-bump policy. Canonical skills live at `agents/.agents/skills/<name>/`;
  everything else is generated — regenerate with `make plugin`, never hand-edit `plugin/`.
- Do not add `Co-Authored-By` or `Generated by` trailers to commits (AGENTS.md).
- Do not open a pull request unless asked.
- Bump the version across every manifest in the same commit as the content change.

## Verification bar

`make check` must pass (validate, lint, typecheck, test). If you change validator
behavior, prove it fail-first: make the check fail on a deliberately broken fixture
before you trust it passing. Report the actual command output, not a summary of it.
```

Item 5's three questions are the ones I'd most want answered regardless of whether anything gets ported — the per-skill-only description cap in particular looks like the same hot-path blind spot the old validator had, just in a new language.

---

## User

all the work review the core skill line by line has been lost?

---

