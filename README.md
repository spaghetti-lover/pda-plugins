# pda-plugins

A plugin marketplace for Claude Code and Codex, by Phung Duc Anh. Install the
plugins you want; both hosts use the same skill files.

## Install in Claude Code

Run these commands inside Claude Code:

```text
/plugin marketplace add spaghetti-lover/pda-plugins
/plugin install pda-code@pda-plugins
/plugin install pda-learn@pda-plugins
/plugin install pda-teamwork@pda-plugins
/plugin install pda-health@pda-plugins
```

Start a new session after installation. Invoke a skill with its plugin namespace,
for example `/pda-code:commit-push-mr` or `/pda-code:resolve-conflict`.

## Install in Codex

Use a Codex CLI version with `codex plugin` support. Run these commands in your
terminal:

```sh
codex plugin marketplace add spaghetti-lover/pda-plugins
codex plugin add pda-code@pda-plugins
codex plugin add pda-learn@pda-plugins
codex plugin add pda-teamwork@pda-plugins
codex plugin add pda-health@pda-plugins
```

Start a new session after installation. Select a skill from Codex's skills picker,
or mention its name with `$`, for example `$pda-code:commit-push-mr` or
`$pda-code:resolve-conflict`. You can also ask for a workflow by name in your prompt.

To test a local checkout, run `codex plugin marketplace add /absolute/path/to/pda-plugins`
instead of adding the GitHub source, then install the plugins with the same
`codex plugin add` commands. After editing the checkout, refresh and reinstall the
affected plugin:

```sh
codex plugin marketplace upgrade pda-plugins
codex plugin remove pda-code@pda-plugins
codex plugin add pda-code@pda-plugins
```

Restart your session so it loads the updated installed copy. See the
[OpenAI plugin packaging guide](https://developers.openai.com/plugins/build/plugins)
for marketplace discovery and installation details.

## Plugins

| Plugin | Skills |
| --- | --- |
| `pda-code` | `coding-guidelines`, `commit-push-mr`, `polya`, `resolve-conflict`, `rex-dev`, `technical-writing` |
| `pda-learn` | `fast-reading-coach`, `learning-misconceptions` |
| `pda-teamwork` | `counter-argument`, `feedback-session` (folder: `feedback`) |
| `pda-health` | `hair-care`, `skin-care` |
| `pda-social` | Reserved for future social interaction skills. No workflows yet; unavailable for installation in the Codex catalog. |

`commit-push-mr` commits changes, pushes the branch, and opens or updates its MR/PR
with a terse overview whose proof is a recording of the real flow. It requires Git, an
authenticated `glab` (any GitLab host) or `gh`, and `uv` or Pillow for the recording.
GitHub has no upload API, so there you attach the recording by hand.

`resolve-conflict` fast-forwards the local main/master to origin, rebases the current
branch onto it, resolves conflicts, runs project checks, and pushes with
`--force-with-lease`. Invoke these workflows explicitly when you want those actions.

`polya` works out a solution with you before any code, through the four steps of Pólya's
*How to Solve It*, one question at a time, and keeps the agreed problem and plan in
`task.md`.

`rex-dev` runs dev servers and watchers in a minimized floating pane labelled
`dev:<role>` in the Rex tab the agent works in, instead of a background shell. It
requires Rex, `jq`, and a Rex key binding that toggles those panes.

## Host compatibility

Skills live in `skills/<name>/SKILL.md` and work in both hosts.
The Git workflows previously stored in Claude's `commands/` directory are now
skills, preserving `/pda-code:commit-push-mr` and `/pda-code:resolve-conflict` in
Claude Code while making them available in Codex.

Skills marked `disable-model-invocation: true` in Claude also include a Codex
`agents/openai.yaml` policy with `allow_implicit_invocation: false`, so both hosts
require explicit invocation for those workflows. See the
[OpenAI skill metadata reference](https://developers.openai.com/plugins/deploy/submission-errors)
for the supported Codex metadata fields.

The root `.lsp.json` is a Claude-specific editor integration; Codex uses its own
editor and language tooling.

## Structure

```text
.claude-plugin/marketplace.json   # Claude marketplace
.claude-plugin/plugin.json        # Claude umbrella metadata
.agents/plugins/marketplace.json  # Codex marketplace
<plugin>-plugin/
  .claude-plugin/plugin.json      # Claude manifest
  .codex-plugin/plugin.json       # Codex manifest; skills resolves from plugin root
  skills/<skill>/SKILL.md         # Shared workflows
  skills/<skill>/agents/openai.yaml # Codex invocation policy, where needed
```

Keep each plugin's name, version, description, author, repository, and keywords in
sync across its two manifests. Keep the Claude marketplace entry's version in sync
with the plugin manifests. Codex marketplace paths resolve from the repository
root, so both catalogs point to the same plugin folders.
