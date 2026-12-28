# All

Installs the four plugins of this marketplace with one command:

| Plugin | What it does |
|---|---|
| [`consult`](../../README.md) | Design choices for the code |
| [`orchestrator`](../orchestrator/README.md) | A lead agent that runs workers and checks their work |
| [`manifest`](../manifest/README.md) | A feature tree with requirements, decisions, and artwork |
| [`correct`](../correct/README.md) | A command that fixes the cause of an agent's mistake |

Inside Claude Code:

```
/plugin marketplace add dawson-design/consult
/plugin install all@consult
```

This plugin has no skills, agents, or hooks. Its `plugin.json` lists the other
four as dependencies, and Claude Code installs and enables them.

## Remove

To remove all of them:

```sh
claude plugin uninstall all@consult
claude plugin prune
```

`prune` removes every plugin that was installed only as a dependency. To keep
one, run `claude plugin install <name>@consult` for it after you uninstall `all`
and before you run `prune`. Claude Code then marks it as installed by hand. For
example, to keep only Consult:

```sh
claude plugin uninstall all@consult
claude plugin install consult@consult
claude plugin prune
```
