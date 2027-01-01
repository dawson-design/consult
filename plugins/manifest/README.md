# Manifest

Keeps a tree of your project's features in its repository, as plain Markdown.
Each feature's folder has:

- what the software must do, as requirements and scenarios
- the decisions behind it, with the reasons and the rejected options
- its artwork, mocks, and other files, each marked approved, in review,
  rejected, or replaced

Agents read a feature before they change its code, and update it in the same
branch. A new session reads what you decided from the repository, so you don't
explain it again. An agent can also see which artwork has been replaced
or rejected.

## Install

Inside Claude Code:

```
/plugin marketplace add dawson-design/consult
/plugin install manifest@consult
```

It works alone. With the [orchestrator](../orchestrator/README.md), the workers
read and update the tree. `/plugin install all@consult` installs every plugin
in this marketplace.

## Start a tree

Ask for one: "Start a feature tree for this project." The agent writes a few
features that link the docs you already have, and leaves those docs where they
are. It never starts a tree unless you ask.

```text
docs/
  rules.md                       a doc that you already had
  features/
    manifestdocs.yaml            name: card-game
    card-game.md                 the root feature; it links ../rules.md
    decisions/                   decisions for the whole game
    assets/                      files that several features use, with an index.md
    cards/
      cards.md                   a feature
      decisions/
        2026-12-26-card-size.md
      card-art/
        card-art.md              a feature inside "cards"
        assets/
          index.md               what each file shows, its status, and its source
          dragon-v2.png
          theme.wav.ref.json     where a file outside the repository is, and its hash
```

A new tree goes in its own folder, `docs/features/` unless you name another one.
`mfd check` reads every Markdown file in the tree's folder, so your other docs
stay outside it.

The tree must be in the project's repository. A tree in another repository isn't
supported.

## Skills

They load when the work needs them. You can also name one.

| Skill | What it does |
|---|---|
| `manifest:context` | Loads a feature, the features above it, and their decisions, docs, and approved files. After the change, compares the work with the requirements |
| `manifest:feature` | Starts a tree. Adds, changes, moves, or retires a feature |
| `manifest:decision` | Records, accepts, rejects, or replaces a decision |
| `manifest:assets` | Files artwork and other files, and marks which are approved |
| `manifest:links` | Uses, adds, or replaces a file in outside storage, and links a feature to its tickets |

An agent marks a decision `accepted` only when a person made or confirmed it. A
choice that the agent made itself is `proposed`. A feature is `approved` only when
a person agreed to its requirements.

Old decisions and replaced files stay in the tree, with one exception: removing a
feature that nothing replaces deletes its folder, and the decisions and files in
it. The agent names them and asks you first, and git history keeps them.

For artwork, the tree also records:

| What | Where |
|---|---|
| Which approved file is the reference for a style, a character, or a place | The "Shows" column of the `index.md` in `assets/` |
| A rule about the look, with your reason | An accepted decision. What you turned down goes under "Rejected" in it |
| A look that later work must avoid, with nothing chosen instead | A rejected decision |
| A file that you rejected or didn't pick | Its status, `rejected`. The file stays, and code stops using it |

## Files and tickets outside the repository

The tree is always in git. Its files can be in S3, Google Drive, or any other
storage. Each one has a small reference file in `assets/`, such as
`dragon-v2.png.ref.json`, with its address, its type, and its hash or revision ID.
The `index.md` links the reference file and gives its status.

Before an agent uses a remote file, it compares the file with that hash or revision
ID. If they differ, it stops and tells you, because you approved the old version. An
agent never overwrites a remote file. A replacement gets a new name.

A feature's file can also have a `## Tickets` section, with links only. The
tracker keeps each ticket's status.

To tell agents how to reach your storage and your tracker, commit a
`.consult/project.json` at the repository's root:

```json
{
  "version": 1,
  "storage": {
    "default": "s3://acme-design/game",
    "get": "aws s3 cp <uri> <path>",
    "put": "aws s3 cp <path> <uri>"
  },
  "tracker": {
    "kind": "jira",
    "use": "REST API at https://acme.atlassian.net. The token is in JIRA_TOKEN",
    "create": "A Story under the epic, labelled with the feature's path",
    "done": "Move it to Review. Never close it"
  }
}
```

Both sections are optional. An agent reads them as instructions, and no script runs
them. Name the environment variable that has a secret, and never write its value.
Without them, the agent asks you.

## The hook

When a session starts, and after the conversation is cleared or compacted, a hook
prints an outline of the tree: each feature's title, ID, status, and path. In a
project with no tree, it prints nothing.

It uses the nearest `manifestdocs.yaml` in the session's folder or a folder above
it. Next it reads the repository's pointer file, `.manifestdocs/config.yaml`, with
a line such as `tree: docs/features`. If that line names no tree in the repository,
the hook prints nothing, and `manifest:context` tells you the path. If there is no
pointer file, the hook searches the rest of the repository, but not its submodules.
In a folder without git, it searches four levels deep. It leaves out folders that
are repositories of their own, and doesn't search your home folder.

The outline stays under Claude Code's limit of 10,000 characters for a hook. For a
larger tree, it shows the upper levels and says that it is cut. A tree inside
another tree isn't in the outer tree's outline.

## The `mfd` command (optional)

The files use the format of
[Manifest Docs](https://github.com/dawson-design/manifestdocs), whose `mfd` command
checks a tree. The skills run `mfd check --strict --offline` after a change when it
is installed. Without it, they check the files themselves, and report that
`mfd check` didn't run. They always load a feature by reading its files, because
`mfd context` leaves out rejected decisions and prints one line for each accepted
one.

`mfd` has no release yet. To build it, you need Rust:

```sh
cargo install --git https://github.com/dawson-design/manifestdocs manifestdocs
```

The Manifest Docs repository has a plugin of its own. Use that one or this one,
not both, because each loads skills for the same tree. To turn one off, run
`/plugin` and disable it.

## Files

| File | Job |
|---|---|
| `skills/` | The five skills, each at most 400 words |
| `hooks/hooks.json` | Runs `outline.sh` when a session starts, or is cleared or compacted |
| `scripts/outline.sh` | Finds the tree and prints the outline |
| `scripts/own-files.awk` | Without git, leaves out the repositories inside the folder |
| `scripts/candidates.awk` | Picks the files that can be features |
| `scripts/outline.awk` | Reads each feature's title, ID, and status, and cuts a long outline |
| `scripts/test.sh` | Tests the hook on small trees in a temporary folder. Run it by hand |
