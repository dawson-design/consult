# Security Policy

## Reporting a vulnerability

Please report security issues privately rather than in public issues
or pull requests.

**Preferred channel:** open a private vulnerability report on GitHub at
<https://github.com/dawson-design/consult/security/advisories/new>.

Include:

- The skill, hook, or manifest affected.
- Steps to reproduce the issue, including agent runtime and version.
- The observed impact, and what an attacker could do with it.
- Any suggested mitigation, if you have one.

Reports are acknowledged within seven days. A fix or mitigation
timeline is shared once the report is triaged.

## Scope

Consult ships text for agents to read, two hook commands, plugin
manifests, and a website. Security-relevant surfaces include:

- `hooks/hooks.json`. Its two commands run `cat` and `jq` on `core.md` when
  a session or a subagent starts.
- Plugin manifests in `.claude-plugin/`.
- The text of `core.md` and the skills, where it tells an agent to run a
  command, install a dependency, or delete something.
- The website in `site/` and the workflow that publishes it,
  `.github/workflows/pages.yml`.

Out of scope: behavior of third-party agent runtimes (Claude Code,
Codex, and other hosts that load the skills), and
downstream projects that consume Consult.

## Supported versions

The most recent published version on `main` is supported. Older
versions and branches receive fixes only when the fix is trivial and
the report is high-impact.
