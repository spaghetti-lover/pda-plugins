#!/usr/bin/env python3
"""Read, update and attach files to a GitLab merge request or GitHub pull request.

    mr.py get <mr>              print title, branches, head sha and description
    mr.py put <mr> <file.md>    replace the description, then read it back
    mr.py upload <mr> <file>    upload a file to the project, print its markdown (GitLab only)

<mr> is a URL, group/project!iid, owner/repo#number, or "." for the current branch.
Needs a signed-in `glab` (GitLab) or `gh` (GitHub). The short forms use the host of the
current repository's origin, else GITLAB_HOST or GH_HOST, else gitlab.com or github.com.
"""
import json
import os
import re
import subprocess
import sys
from urllib.parse import quote


def run(cmd, stdin=None):
    try:
        res = subprocess.run(cmd, input=stdin, capture_output=True, text=True, encoding="utf-8")
    except FileNotFoundError:
        sys.exit(f"{cmd[0]} is not installed")
    if res.returncode:
        sys.exit(f"{' '.join(cmd[:2])} failed: {(res.stderr or res.stdout).strip()}")
    return res.stdout


def origin_host():
    res = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True)
    match = re.match(r"(?:\w+://)?(?:[^@/]+@)?([^:/]+)", res.stdout.strip())
    return match.group(1) if res.returncode == 0 and match else None


def is_github(host):
    return host == os.environ.get("GH_HOST") or "github" in host


def parse(ref):
    """Return (kind, host, project, number)."""
    if ref == ".":
        host = origin_host() or sys.exit("no origin remote here; pass the MR URL")
        if is_github(host):
            ref = json.loads(run(["gh", "pr", "view", "--json", "url"]))["url"]
        else:
            ref = json.loads(run(["glab", "mr", "view", "--output", "json"]))["web_url"]
    if m := re.match(r"https?://([^/]+)/(.+?)/-/merge_requests/(\d+)", ref):
        return "gitlab", *m.groups()
    if m := re.match(r"https?://([^/]+)/([^/]+/[^/]+)/pull/(\d+)", ref):
        return "github", *m.groups()
    if m := re.fullmatch(r"([^!#\s:]+/[^!#\s:]+)([!#])(\d+)", ref):
        kind = "gitlab" if m[2] == "!" else "github"
        host = origin_host()
        if not host or is_github(host) != (kind == "github"):
            host = os.environ.get("GITLAB_HOST" if kind == "gitlab" else "GH_HOST") or f"{kind}.com"
        return kind, host, m[1], m[3]
    sys.exit(f"cannot read {ref!r} as an MR\n{__doc__}")


def api(kind, host, path, *args, stdin=None):
    tool = "glab" if kind == "gitlab" else "gh"
    return json.loads(run([tool, "api", "--hostname", host, path, *args], stdin))


def mr_path(kind, project, number):
    if kind == "gitlab":
        return f"projects/{quote(project, safe='')}/merge_requests/{number}"
    return f"repos/{project}/pulls/{number}"


def get(kind, host, project, number):
    data = api(kind, host, mr_path(kind, project, number))
    if kind == "gitlab":
        keys = ("title", "state", "source_branch", "target_branch", "sha", "web_url", "description")
        info = {key: data.get(key) for key in keys}
        info["author"] = (data.get("author") or {}).get("username")
    else:
        info = {
            "title": data["title"],
            "state": data["state"],
            "source_branch": data["head"]["ref"],
            "target_branch": data["base"]["ref"],
            "sha": data["head"]["sha"],
            "web_url": data["html_url"],
            "description": data["body"],
            "author": data["user"]["login"],
        }
    info["description"] = (info["description"] or "").replace("\r\n", "\n")
    return info


def main():
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    if (cmd, len(args)) not in (("get", 1), ("put", 2), ("upload", 2)):
        sys.exit(__doc__)
    if cmd != "get" and not os.path.isfile(args[1]):
        sys.exit(f"no such file: {args[1]}")
    mr = kind, host, project, number = parse(args[0])

    if cmd == "get":
        info = get(*mr)
        description = info.pop("description")
        for key, value in info.items():
            print(f"{key}: {value}")
        print("--- description")
        print(description)
    elif cmd == "put":
        with open(args[1], encoding="utf-8") as f:
            text = f.read()
        if not text.strip():
            sys.exit(f"{args[1]} is empty; the description was not changed")
        method, field = ("PUT", "description") if kind == "gitlab" else ("PATCH", "body")
        api(kind, host, mr_path(kind, project, number), "--method", method, "--input", "-",
            stdin=json.dumps({field: text}))
        back = get(*mr)
        if back["description"].strip() != text.strip():
            sys.exit("the description was sent, but the read-back differs")
        print(f"updated {back['web_url']}: {len(text)} characters")
    else:
        if kind == "github":
            sys.exit("GitHub has no API for attachments: drag the file into the PR description in the browser")
        res = api(kind, host, f"projects/{quote(project, safe='')}/uploads",
                  "--method", "POST", "--form", f"file=@{args[1]}")
        print(res["markdown"])


if __name__ == "__main__":
    main()
