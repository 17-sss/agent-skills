# Skill classification and installation

[English catalog](../README.md#at-a-glance) | [한국어 카탈로그](../README.ko.md#한눈에-보기) | [Installation](#codex-installation-paths) | [Maintenance](#maintenance-rule)

Choose a skill by the job you need done. Then check whether your agent provides the tools to finish it. These are the **17 skills in eight groups** reviewed on 2026-12-16.

## Audited inventory

The first seven groups below contain 14 cross-agent skills. Each can run in Codex or another agent with the listed capabilities. The three skills in the `Codex` group require Codex features. Both `Experimental` skills are still being validated and their interfaces may change.

**Explicit** means the package sets `allow_implicit_invocation: false` in `agents/openai.yaml`. In Codex, invoke those skills by name with `$skill-name`. **Default** leaves invocation to the host's policy. Either way, a skill can run on its own. Select a name to read its instructions.

| Group | Skill | Invocation | Tools and limits |
| --- | --- | --- | --- |
| Planning | [`spec-interview`](../skills/spec-interview/SKILL.md) | Explicit | Read-only repository access and a way to ask the user a question. Plain text works. |
| Execution | [`completion-loop`](../skills/completion-loop/SKILL.md) | Explicit | Editing and tests. Higher-risk changes can require a fresh reviewer with enforced read-only access. Goal tracking is optional. |
| Design | [`design-loop`](../skills/design-loop/SKILL.md) | Default | A runnable UI, rendered captures and interaction checks. Product Design is optional. |
| Design | [`visual-match`](../skills/visual-match/SKILL.md) | Explicit | Comparable renders, image inspection and the bundled Python scoring tools. |
| Git Workflow | [`commit-helper`](../skills/commit-helper/SKILL.md) | Default | Local Git, a staged diff and the Python message helper. |
| Git Workflow | [`commit-history-cleanup`](../skills/commit-history-cleanup/SKILL.md) | Explicit | Local Git, a known base and Python 3.9+. Rewriting history requires authorization. |
| Git Workflow | [`github-pr-review`](../skills/github-pr-review/SKILL.md) | Default | GitHub integration or API access. Bundled CLI helpers use Bash, `gh` and Python 3. Posting needs approval and GitHub permissions. |
| Git Workflow | [`github-pr-publish`](../skills/github-pr-publish/SKILL.md) | Default | Git and `gh`. [Local media uploads](../skills/github-pr-publish/README.md#optional-visual-comparison) also need attachment support, push access and approval. |
| Project Memory | [`handoff-memory`](../skills/handoff-memory/SKILL.md) | Default | Project files and Python. Git provides freshness and prerequisite evidence when resuming. |
| Project Memory | [`project-chronicle`](../skills/project-chronicle/SKILL.md) | Default | Git history, project documents and bundled Python helpers for collecting and checking evidence. |
| Project Memory | [`project-docs`](../skills/project-docs/SKILL.md) | Default | Project files and examples. The optional local link checker uses Python 3.9+. Reviewing screenshots requires an image viewer. |
| Experimental | [`audio-asset-generator`](../skills/audio-asset-generator/SKILL.md) | Explicit | Python can synthesize short WAV effects locally. Actual playback and richer audio need appropriate tools. |
| Experimental | [`godot-dev-loop`](../skills/godot-dev-loop/SKILL.md) | Explicit | Git, Python, Bash, Godot 4, a graphical session, image inspection and a fresh process per iteration. |
| Legacy | [`minimal`](../skills/minimal/SKILL.md) | Explicit | Existing prompts can still request a small, verified change. Maintenance covers compatibility and critical fixes only. |
| Codex | [`reviewed-plan`](../skills/reviewed-plan/SKILL.md) | Explicit | Independent Codex Architect and Critic reviews with enforced read-only access. |
| Codex | [`milestone-runner`](../skills/milestone-runner/SKILL.md) | Explicit | Codex Persistent mode or separate Goal tools, Python for local records and a read-only reviewer for implementation changes. |
| Codex | [`review-gate`](../skills/review-gate/SKILL.md) | Explicit | Two independent Codex reviews with enforced read-only access, one for correctness and one for architecture. |

[Marketplace metadata](../.claude-plugin/marketplace.json) controls how the CLI groups the catalog. The group label has no effect on install paths. No package requires Claude Code to interpret that metadata.

## Codex installation paths

Run the [skills CLI](https://github.com/vercel-labs/skills/blob/v1.11.0/docs/commands.md#skills-add) from your target project. Use `--skill` to select the package, `--agent` to choose the agent and `--global` to make it available across projects. The following [Codex paths](https://github.com/vercel-labs/skills/blob/v1.11.0/docs/agents.md#supported-agents) were verified with CLI 1.11.0.

| Scope | Installed directory | Check the installation |
| --- | --- | --- |
| Project (default) | `.agents/skills/<skill-name>` | `npx skills list` |
| User (`--global`) | `~/.agents/skills/<skill-name>` | `npx skills list --global` |

For example, install the shared documentation skill in one project and the Codex planning skill for your user account.

```bash
npx skills add 17-sss/agent-skills --skill project-docs --agent codex
npx skills add 17-sss/agent-skills --skill reviewed-plan --agent codex --global
```

A project install can change `skills-lock.json`. Review that file and the installed package together before committing them. In the verified CLI 1.11.0 copy installation, `metadata.json` stays in the source catalog. Runtime instructions, references, helpers and `agents/openai.yaml` travel with the skill.

- To browse without installing skills, run `npx skills add 17-sss/agent-skills --list`.
- To choose skills and agents in an interactive terminal, run `npx skills add 17-sss/agent-skills`.
- To install a shared skill for another agent, replace `codex` in the first example with its [CLI identifier](https://github.com/vercel-labs/skills/blob/v1.11.0/docs/agents.md#supported-agents).

### If a skill is missing

1. Check the list for the scope you chose. Open the installed directory and confirm that `SKILL.md` and its referenced helpers are present. A project skill needs to be visible from the directory where you opened Codex.
2. Older instructions may point to `~/.codex/skills/<skill-name>`. Check the path printed by your installer before moving anything or adding a second copy. If the [Codex skill list](https://developers.openai.com/codex/skills/) has not refreshed, restart Codex.
3. If a global skill has an old group name, compare the remote catalog with `npx skills list --global`. The global lock records the group at installation time. After checking for local edits, re-add that skill with the same scope and agent to refresh its label.

## Maintenance rule

Classify a skill by the minimum runtime surface required to finish its work. Revisit that decision when the required tools, isolation or review steps change. Keep the published package name stable.

- For a new or regrouped skill, align the [marketplace](../.claude-plugin/marketplace.json), [English](../README.md) and [Korean](../README.ko.md) catalogs, this table and the [grouping tests](../tests/test_native_workflow_contracts.py).
- In the [checker](../scripts/check-native-workflow-skills.py), align `INSTALLABLE_SKILL_NAMES`, `CODEX_SKILL_NAMES`, `CROSS_AGENT_SKILL_NAMES`, `TUI_SKILL_GROUPS` and the [applicable validation inventories](native-workflow-skills-maintenance.md#checker-cli-contract).
- When a contract changes, update `SKILL.md`, `metadata.json`, existing package READMEs and tests together. For experimental status, also check the description and status note, metadata abstract, UI display name and short description in `agents/openai.yaml`.

Run the [local catalog checks](../README.md#maintenance-and-validation) from the checkout root. List the checkout's own skills with the command below. The source is local, but `npx` may need network access to fetch the CLI.

```bash
npx --yes skills add . --list
```

The Python suite does not run the Git packages' standalone fixture tests. Run the relevant commands when changing those packages. They use temporary repositories or simulated GitHub commands.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 skills/commit-helper/scripts/run_behavior_evals.py
bash skills/github-pr-review/tests/test_redaction.sh
bash skills/github-pr-publish/tests/test_command_construction.sh
```

For a change to a managed workflow, follow the [source review and behavioral tests](native-workflow-skills-maintenance.md#periodic-update-procedure). A successful install confirms discovery. It cannot establish that a graphical session, an independent reviewer or remote write access is available.
