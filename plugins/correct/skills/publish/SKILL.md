---
name: publish
description: "Publishes one approved correction as an issue on the Consult repository."
argument-hint: "<draft folder>"
disable-model-invocation: true
---

# Publish a correction

Drafts are in `~/.consult/corrections/`. Publish the one that the user named. If
they named none, list the folders that have an `approved` file and no `published`
file, and let the user pick.

Run `${CLAUDE_PLUGIN_ROOT}/scripts/publish.sh <folder>`, and give the user the
issue's URL.

If it stops, tell the user why. Use only these scripts to approve and publish. The
user picks the GitHub account and confirms a new source folder. After any change to
the draft's text, its `source`, or its `allowed-terms`, run `check-draft.sh <folder>`
again. Show the user the full title and body, and each term in `allowed-terms`. After
a yes, run `approve.sh <folder> <fingerprint>`.

- **No approval, or an edit after it:** get a new check and yes, as above.
- **No account, or another one:** give the user the command that the script printed.
- **A private name:** tell the user each name that the check found, and reword it. Add
  a term to `allowed-terms` only when the user allows that term by name. Then get a
  new check and yes.
- **No source repository,** such as a removed worktree: find another folder of the
  same repository. After the user confirms it, put its path in the draft's `source`
  file. Then get a new check and yes.
- **This or an earlier run may have posted it:** look for the issue, as below.

## Look for an issue that may be posted

The draft's `publishing` file has the title that was sent. Don't rely on GitHub's
search, which can miss a new issue. List recent issues, open and closed:

```sh
gh issue list --repo github.com/dawson-design/consult --state all --limit 100 \
  --json title,body,url,author,createdAt
```

The user's issue has that title, the draft's body, and a `createdAt` at about the time
that `date -u -r <folder>/publishing` prints, or later. A much older one is another
correction.

- **It's there:** save its URL in the draft's `published` file, and give it to the
  user.
- **It isn't there:** tell the user, and ask whether another session is still
  publishing it, and whether to delete `publishing` and publish again. Delete it only
  after a yes.
- **You can't tell,** such as when `gh` fails or only the body differs: stop, and say
  so. Leave `publishing` in place.
