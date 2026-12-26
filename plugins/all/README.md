# All

Installs the three plugins of this marketplace with one command:

| Plugin | What it does |
|---|---|
| [`consult`](../../README.md) | Design choices for the code |
| [`orchestrator`](../orchestrator/README.md) | A lead agent that runs workers and checks their work |
| [`manifest`](../manifest/README.md) | A feature tree with requirements, decisions, and artwork |

Inside Claude Code:

```
/plugin marketplace add dawson-design/consult
/plugin install all@consult
```

This plugin has no skills, agents, or hooks. Its `plugin.json` lists the other
three as dependencies, and Claude Code installs and enables them.

To remove one plugin and keep the others, uninstall `all` first, then the one
that you don't want. To remove all of them, uninstall `all` and then remove the
dependencies that nothing else needs:

```sh
claude plugin uninstall all@consult
claude plugin prune
```
