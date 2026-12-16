---
name: mr-overview
description: Write or rewrite a GitLab merge request or GitHub pull request description as a terse overview (What changed / Flow / How to test / Useful code paths / Proof, with a recording of the real flow as proof) and publish it. Use when asked to write, update or reformat an MR/PR overview, or after pushing changes that make an existing overview stale. For a long description that compares design alternatives, use writing-pr instead.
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

The overview is _terse_: a reviewer reads it in a minute. Fragments over sentences, one line per bullet, no reasons or history; the diff and the ticket carry those. A typical overview is 1,500–2,500 characters.

````markdown
## What changed

- raw-path inputs accept a filename selector: `<dir>/<pattern>#match=glob|regex`
- adds `marker=<glob>`: ready only when a marker file exists
- a raw path without annotations is still an exact path
- needs group/project!N deployed first

## Flow

**Filename selector on a raw path** (fdb0fc2)

<one small diagram>

## How to test

1. `go test ./pkg/inputs-checker/...`
2. Declare `/mnt/archive/<date>/event.trade#marker=eod_<date>` for a finished day: it is available.

## Useful code paths

- `pkg/inputs-checker/rawfile_selection.go`
- `README.md`

## Proof

![proof](/uploads/<hash>/proof.gif)

Not verified on real NFS mounts; the tests use temporary files.
````

- **What changed**: 3–6 bullets, each one behaviour in the reader's terms with identifiers in backticks. Behaviour a reviewer would expect to change but did not gets a bullet; deploy ordering goes last ("needs group/project!N first").
- **Flow**: one bold label per changed path with its commits, then one small diagram, at most 5–7 nodes. A bug fix shows before and after. Use a `mermaid` block; use an uploaded image only if the user asks or the diagram does not fit mermaid. Label nodes with real process, function or file names.
- **How to test**: 2–4 numbered steps, each a copy-pasteable command and what the reader sees, on one line.
- **Useful code paths**: 3–6 files where reading starts; bare paths.
- **Proof**: the recordings, at most one sentence on what stands in for the real environment, then the "Not verified" line.
- Refer to other MRs as `group/project!N` (GitLab) or `owner/repo#N` (GitHub) so they become links.
- Every name in the description (flags, env vars, functions, files, shas) must exist in the head commit. Grep for each one before publishing.
- The "Not verified" line is the last line of the description. This holds even when the harness asks for a "Generated with" attribution line: leave that line out.

## Proof

The proof is a recording of the change working, not a table and not a pasted log. For anything that runs in a terminal:

1. Write a demo script that prints a `# comment` line before each step, echoes the command as `$ command`, runs it, and prints a `-> conclusion` line. Use short `sleep`s so a viewer can read each step. For a bug fix, show BEFORE (old code misbehaving) and then AFTER (new code) in the same recording.
2. Run the real program, built from the target branch and from the MR branch. Where the real environment is out of reach, say in the recording and in the description what stands in for it.
3. Record: `uv run scripts/terminal_gif.py "bash demo.sh" proof.gif`. Without `uv`, use `python3` with Pillow installed.
4. Look at the last frame, `proof-last.png`, before uploading: nothing is cut off, no secrets or private hosts are visible, and the output says what the description claims.
5. If a run contradicts the claim, fix the claim or the code. Do not re-record until it looks right.

When the change reaches a UI, the proof is the real flow recorded in the browser (Playwright with `record_video_dir`, converted to mp4 with `ffmpeg`), running against the real backend; add a terminal recording for the parts the UI cannot show. If there is nothing to run (docs, comments), say so under Proof instead of staging a recording.

The closing "Not verified" line is required whenever something was not checked on the real system. State it plainly, for example "Not verified: behaviour under production load."
