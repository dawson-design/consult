# Correct

Proposes a fix for the repository after an agent's mistake, or drafts a Consult issue
for you to approve. You type what was wrong. The agent finds the cause, and then does
one of two things:

- **In your repository:** it shows you a fix, such as a type, a lint rule, or a test.
  After your yes, it commits the fix on a branch.
- **For Consult and the other plugins here:** it drafts a public issue. A script
  checks the draft for private names, and nothing is sent until you approve the text.

A place for skills that several of your repositories share isn't there yet.

## Install

You need Claude Code, `git`, and `perl`. To publish, you also need the GitHub CLI, `gh`.

```
/plugin marketplace add dawson-design/consult
/plugin install correct@consult
```

It works alone. `/plugin install all@consult` installs it with the other plugins.

## Commands

| Command | What it does |
|---|---|
| `/correct:correct <what was wrong>` | Handles one mistake |
| `/correct:correct scan` | Lists mistakes that happened at least twice in this repository. It reads the saved sessions of this repository only |
| `/correct:publish <draft folder>` | Publishes a draft that you approved, as an issue on `dawson-design/consult` |

They run only when you type them.

## Before you publish

Name the GitHub account to publish with. The script stops if `gh` uses another one.

```sh
mkdir -p ~/.consult
echo YOUR-LOGIN > ~/.consult/github-account
```

Put names that must never be published in `~/.consult/private-terms`, one on each
line: clients, products, people.

```sh
mkdir -p ~/.consult
echo "Client Name" >> ~/.consult/private-terms
```

## What the check finds

It reads the issue's title and body, and stops at:

- the organization, repository, and host names in your Git remotes, and the name of
  the repository's folder, in any case and with any separator. Each word of them that
  has five letters or more also counts alone
- paths, file names, and names of several words, such as `camelCase`, `snake_case`,
  `with-hyphens`, `with.dots`, and `@scope/package`, that are in your repository or in
  `evidence.md`
- URLs outside the Consult repository, email addresses, IP addresses, ticket numbers,
  and paths in a home folder
- your private terms
- a missing or empty section

A word that is also in Consult's own files passes, except a whole name from a remote
or a private term. The check also stops when your repository, the Consult checkout, or
a tool is missing, and for a sparse checkout. If a match is harmless, such as
`package.json`, you can allow it for that draft.

**It can't find:**

- a description of a private system that doesn't name it
- people's names, unless they are in `private-terms`
- a single word from your code, such as a folder called `billing`, or one word of a
  longer name there
- a word of fewer than five letters from a remote's name
- a lowercase name joined to other letters, such as `getzorblet`
- a lowercase ticket number, an IPv6 address, or a host without `https://` that has an
  unusual ending
- a name that is only in files that git ignores, such as `.env`, in a submodule, in
  another branch, or in deleted code that isn't in `evidence.md`

So read the whole text before you say yes. If you work under a client's rules, they
apply to the text even when it names nothing.

A scan misses sessions that started in a subfolder of the repository, or in a worktree
that was removed.

## Files

| File | Job |
|---|---|
| `skills/` | The two skills, each at most 400 words |
| `scripts/checkout.sh` | Clones or updates `~/.consult/consult`, a copy of the Consult repository that is only for reading |
| `scripts/sessions.sh` | Lists the saved sessions of this repository |
| `scripts/new-draft.sh` | Starts a draft in `~/.consult/corrections/` |
| `scripts/check-draft.sh` | Prints what blocks a draft, or its fingerprint |
| `scripts/approve.sh` | Records your yes for the text with that fingerprint |
| `scripts/publish.sh` | Checks the approval, the text, and the account, and then opens the issue |
| `scripts/lib.sh`, `scripts/find-private.pl` | The steps that those scripts share, and the rules of the check |
| `scripts/test.sh` | Tests the scripts with local repositories and a fake `gh`. Run it by hand |

A draft's folder has `draft.md`, which is what gets published, and `evidence.md`, the
real example, which never is. It also has `source`, `allowed-terms`, `approved`,
`publishing`, and `published`, which the scripts read.

`publish.sh` creates `publishing` just before it opens the issue, and never removes it.
If there is no URL in `published`, an earlier run may still have posted the issue. Look
for it on GitHub before you delete `publishing`.
