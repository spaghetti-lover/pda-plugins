---
name: mr-overview
description: Write or rewrite a GitLab merge request or GitHub pull request description as a short overview (What changed / Flow / How to test / Useful code paths / Proof, with a terminal recording as proof) and publish it. Use when asked to write, update or reformat an MR/PR overview, or after pushing changes that make an existing overview stale. For a long description that compares design alternatives, use writing-pr instead.
argument-hint: "[MR/PR URL | group/project!iid | owner/repo#number]"
---

# MR overview

Write the description so a reviewer can understand the change, try it, and see it working without reading the whole diff.

The user's invocation text names the MR (in Claude Code, `$ARGUMENTS`). If it is empty, use the MR of the current branch; if there are several candidates, ask.

`scripts/` is inside this skill's folder. `mr.py` uses the signed-in `glab` (any GitLab host) or `gh` (GitHub). In its commands, `<mr>` is a URL, `group/project!iid`, `owner/repo#number`, or `.` for the current branch. Prefer the URL: the short forms take their host from the current repository.

## Steps

1. **Read the MR and its diff.** `python3 scripts/mr.py get <mr>` prints the title, branches, head sha and current description. Fetch both branches, then read `git log <target>..<source>` and `git diff <target>...<source>`. Write from the diff, not from the old description or commit messages: those may describe code that has since been reverted.
2. **Draft the description** in a file outside the repository, with the five sections below. If the project has its own MR template, keep its required sections and fit these into it.
3. **Record the proof** (see Proof) and upload it: `python3 scripts/mr.py upload <mr> <file.gif>` prints the markdown to paste. GitHub has no upload API, so ask the user to drag the file into the PR description, or use a link they provide.
4. **Publish**: `python3 scripts/mr.py put <mr> <file.md>` replaces the whole description and reads it back. Do not change the title unless asked. If the MR belongs to someone else and the user has not asked for it to be updated, show the draft first.
5. **Report** what the overview claims and what was not verified.

When the code changes after the overview is published, update the overview in the same turn: commit hashes, flag and function names, and the recording if the behaviour it shows changed.

## Format

````markdown
## What changed
- one bullet per behaviour change, in the reader's terms, with identifiers in backticks
- say what was deliberately left alone, when a reviewer would expect it to change
- dependencies and ordering last: "needs group/project!N released first", and what breaks otherwise

## Flow
One or two sentences on the problem, then one diagram per path that changed, each under a bold
label with the commits that implement it: **`path name`** (<sha>, <sha>)

## How to test
1. numbered, copy-pasteable commands
2. each step says what the reader should see

## Useful code paths
- `path/to/file` (`functionA`, `functionB`)

## Proof
One sentence on where and how it was recorded, then the recording.

Not verified: what was not checked.
````

- **What changed** is bullets, not a narrative. No "Why" essay: the reason goes at the top of Flow.
- **Flow** shows before and after when the MR fixes a bug, and only the new flow when it adds a feature. Use a `mermaid` code block; use an uploaded image only if the user asks or the diagram does not fit mermaid. Label nodes with real process, function or file names, and put the important state in the node (for example `job (retries=3)`).
- **How to test** must be runnable by the reviewer. Separate what runs locally from what needs a deployed environment.
- **Useful code paths** lists where to start reading, not every changed file.
- Refer to other MRs as `group/project!N` (GitLab) or `owner/repo#N` (GitHub) so they become links. Keep a trailing attribution line if the description already has one.
- Every name in the description (flags, env vars, functions, files, shas) must exist in the head commit. Grep for each one before publishing.

## Proof

The proof is a recording of the change working, not a table and not a pasted log. For anything that runs in a terminal:

1. Write a demo script that prints a `# comment` line before each step, echoes the command as `$ command`, runs it, and prints a `-> conclusion` line. Use short `sleep`s so a viewer can read each step. For a bug fix, show BEFORE (old code misbehaving) and then AFTER (new code) in the same recording.
2. Run the real program, built from the target branch and from the MR branch. Where the real environment is out of reach, say in the recording and in the description what stands in for it.
3. Record: `uv run scripts/terminal_gif.py "bash demo.sh" proof.gif`. Without `uv`, use `python3` with Pillow installed.
4. Look at the last frame, `proof-last.png`, before uploading: nothing is cut off, no secrets or private hosts are visible, and the output says what the description claims.
5. If a run contradicts the claim, fix the claim or the code. Do not re-record until it looks right.

For a UI change, record the browser instead and upload that file the same way. If there is nothing to run (docs, comments), say so under Proof instead of staging a recording.

The closing "Not verified" line is required whenever something was not checked on the real system. State it plainly, for example "Not verified: behaviour under production load."
