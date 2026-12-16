---
name: commit-push-mr
description: Commit the current changes, push the branch, and open or update its GitLab MR / GitHub PR with a terse overview (What changed / Flow / How to test / Useful code paths / Proof) whose proof is a recording of the real flow
disable-model-invocation: true
argument-hint: "[commit message notes | MR/PR URL]"
---

# Commit, push, MR

Take the current branch from local changes to a merge request a reviewer can understand, try, and see working without reading the whole diff.

The user's invocation text is the arguments (in Claude Code, `$ARGUMENTS`). An MR/PR reference in it names the MR to update; any other text steers the commit message.

`scripts/` is inside this skill's folder. `mr.py` uses the signed-in `glab` (any GitLab host) or `gh` (GitHub). In its commands, `<mr>` is a URL, `group/project!iid`, `owner/repo#number`, or `.` for the current branch. Prefer the URL: the short forms take their host from the current repository. If `glab` or `gh` is not signed in, tell the user to run `glab auth login` / `gh auth login` rather than falling back to another tool.

If the branch is `main`/`master`, stop and ask the user how to proceed.

The **ticket** is the issue key in the branch name or the arguments (for example `QUIRRELL-571`). Every commit subject and the MR title start with it in brackets: `[QUIRRELL-571] Support min_events on log alert rules`. With no ticket, the subject and title start straight with the summary.

## Steps

1. **Commit.** Read `git status` and `git diff` (staged and unstaged). With nothing to commit, go to step 3. Stage specific files; after any broad add, check `git status` and the staged contents for secrets. The subject is `[<ticket>] <summary>`; otherwise follow the style in `git log`, with a body of 1–2 sentences on why. The commit carries the user's name alone, with no `Co-Authored-By` trailer or mention of the assistant.
2. **Push.** `git push`, or `git push -u origin <branch>` when there is no upstream. Never force-push.
3. **Read the change.** Fetch the target branch, then read `git log <target>..HEAD` and `git diff <target>...HEAD`. Write from the diff, not from commit messages or an old description: those may describe code that has since been reverted.
4. **Draft the overview** in a file outside the repository, in the Format below. If the project has its own MR template, keep its required sections and fit these into it.
5. **Open the MR** when the branch has none: `glab mr create --title "[<ticket>] <summary>" --description-file <file.md> --assignee <username> --yes`, with the signed-in user's username from `glab api user` (GitHub: `gh pr create --title ... --body-file <file.md> --assignee @me`). `python3 scripts/mr.py get .` shows whether one exists. An existing MR keeps its title unless the user asks.
6. **Record the proof** (see Proof) and upload it: `python3 scripts/mr.py upload <mr> <file>` prints the markdown to paste. GitHub has no upload API: ask the user to drag the file into the PR description, or use a link they give.
7. **Publish**: `python3 scripts/mr.py put <mr> <file.md>` replaces the whole description and reads it back. If the MR belongs to someone else and the user did not ask for it to be updated, show the draft first.
8. **Report** the MR URL, what the overview claims, and what was not verified.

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
2. Run the real program, built from the target branch and from this branch. Where the real environment is out of reach, say in the recording and in the description what stands in for it.
3. Record: `uv run scripts/terminal_gif.py "bash demo.sh" proof.gif`. Without `uv`, use `python3` with Pillow installed.
4. Look at the last frame, `proof-last.png`, before uploading: nothing is cut off, no secrets or private hosts are visible, and the output says what the description claims.
5. If a run contradicts the claim, fix the claim or the code. Do not re-record until it looks right.

When the change reaches a UI, the proof is the real flow recorded in the browser (Playwright with `record_video_dir`, converted to mp4 with `ffmpeg`), running against the real backend; add a terminal recording for the parts the UI cannot show. If the UI cannot be opened, tell the user. If there is nothing to run (docs, comments), say so under Proof instead of staging a recording.

The closing "Not verified" line is required whenever something was not checked on the real system. State it plainly, for example "Not verified: behaviour under production load."
