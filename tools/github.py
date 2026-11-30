#!/usr/bin/env python3
"""GitHub helper for the AI SDLC demo (single GitHub account; roles are prefixes and labels).

Token: `gh auth token` (GitHub CLI login) or GH_TOKEN. Repository: origin remote or GITHUB_REPOSITORY.

  python tools/github.py pr create --title <t> --body <text|@file> [--base main] [--card <K-ID>]
  python tools/github.py pr status <number>
  python tools/github.py pr diff <number>
  python tools/github.py pr review <number> --comments @review.json [--body <text|@file>]
        review.json: [{"path": "src/...java", "line": 42, "body": "..."}]   (lines of the new file version)
  python tools/github.py pr comments <number>
  python tools/github.py stage-tag
  python tools/github.py release create --notes @notes.md [--card <K-ID>] [--tag <image-tag>]

Approvals and merges are human decisions: this tool never approves or merges.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import requests

AGENT_LABEL = "🤖 ai-agent"
REVIEW_PREFIX = "[🤖 ИИ-ревьюер]"
STAGE_OVERLAY = "deploy/overlays/stage/kustomization.yaml"
PROD_OVERLAY = "deploy/overlays/prod/kustomization.yaml"


class GhError(Exception):
    pass


def read_text(value: str) -> str:
    if value.startswith("@"):
        path = Path(value[1:])
        if not path.is_file():
            raise GhError(f"file not found: {path}")
        return path.read_text(encoding="utf-8")
    return value


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise GhError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


def detect_repo() -> str:
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    url = git("remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", url)
    if not m:
        raise GhError(f"origin is not a GitHub repository: {url}")
    return m.group(1)


def detect_token() -> str:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    try:
        r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    except FileNotFoundError as e:
        raise GhError("GitHub CLI (gh) not found; install it or set GH_TOKEN") from e
    if r.returncode != 0 or not r.stdout.strip():
        raise GhError("not logged in: run 'gh auth login' or set GH_TOKEN")
    return r.stdout.strip()


class GitHub:
    def __init__(self) -> None:
        self.repo = detect_repo()
        self.s = requests.Session()
        self.s.headers.update({
            "Authorization": f"Bearer {detect_token()}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })

    def req(self, method: str, path: str, **kw):
        url = path if path.startswith("https://") else f"https://api.github.com{path}"
        r = self.s.request(method, url, timeout=30, **kw)
        if r.status_code >= 400:
            try:
                body = r.json()
                msg = body.get("message", "")
                errors = body.get("errors")
                if errors:
                    msg += f" {json.dumps(errors, ensure_ascii=False)[:400]}"
            except ValueError:
                msg = r.text[:400]
            raise GhError(f"{method} {path} -> HTTP {r.status_code}: {msg}")
        if r.headers.get("Content-Type", "").startswith("application/json") and r.content:
            return r.json()
        return r.text

    def r(self, path: str) -> str:
        return f"/repos/{self.repo}{path}"

    # ---------- PRs ----------
    def create_pr(self, title: str, body: str, base: str, head: str, labels: list[str]) -> dict:
        existing = self.req("GET", self.r("/pulls"), params={"head": f"{self.repo.split('/')[0]}:{head}", "state": "open"})
        if existing:
            pr = existing[0]
        else:
            pr = self.req("POST", self.r("/pulls"), json={"title": title, "body": body, "base": base, "head": head})
        if labels:
            self.req("POST", self.r(f"/issues/{pr['number']}/labels"), json={"labels": labels})
        return pr

    def checks(self, sha: str) -> dict[str, str]:
        result: dict[str, str] = {}
        runs = self.req("GET", self.r(f"/commits/{sha}/check-runs"), params={"per_page": 100})["check_runs"]
        for run in sorted(runs, key=lambda x: x.get("started_at") or ""):
            result[run["name"]] = run["conclusion"] or run["status"]
        return result

    def status(self, number: int) -> dict:
        pr = self.req("GET", self.r(f"/pulls/{number}"))
        return {
            "number": pr["number"], "title": pr["title"], "url": pr["html_url"],
            "state": "merged" if pr.get("merged") else pr["state"],
            "base": pr["base"]["ref"], "head": pr["head"]["ref"],
            "mergeable_state": pr.get("mergeable_state"),
            "labels": [l["name"] for l in pr.get("labels", [])],
            "checks": self.checks(pr["head"]["sha"]),
            "review_comments": pr.get("review_comments", 0),
        }

    def diff(self, number: int) -> str:
        return self.req("GET", self.r(f"/pulls/{number}"), headers={"Accept": "application/vnd.github.diff"})

    def review(self, number: int, comments: list[dict], body: str) -> dict:
        pr = self.req("GET", self.r(f"/pulls/{number}"))
        payload_comments = []
        for c in comments:
            if not {"path", "line", "body"} <= c.keys():
                raise GhError(f"review comment needs path, line, body: {c}")
            text = c["body"] if c["body"].startswith(REVIEW_PREFIX) else f"{REVIEW_PREFIX} {c['body']}"
            payload_comments.append({"path": c["path"], "line": int(c["line"]), "side": "RIGHT", "body": text})
        body = body if body.startswith(REVIEW_PREFIX) else f"{REVIEW_PREFIX} {body}"
        # Always a COMMENT review: approving is a human (architect) decision.
        return self.req("POST", self.r(f"/pulls/{number}/reviews"), json={
            "commit_id": pr["head"]["sha"], "event": "COMMENT", "body": body, "comments": payload_comments})

    def comments(self, number: int) -> list[str]:
        out = []
        for c in self.req("GET", self.r(f"/pulls/{number}/comments"), params={"per_page": 100}):
            out.append(f"{c['path']}:{c.get('line') or c.get('original_line')}  {c['body']}")
        for c in self.req("GET", self.r(f"/issues/{number}/comments"), params={"per_page": 100}):
            out.append(f"(conversation)  {c['body']}")
        return out

    # ---------- environments ----------
    def file_at(self, path: str, ref: str) -> tuple[str, str]:
        f = self.req("GET", self.r(f"/contents/{path}"), params={"ref": ref})
        return base64.b64decode(f["content"]).decode("utf-8"), f["sha"]

    @staticmethod
    def tag_of(overlay: str) -> str:
        m = re.search(r"^\s*newTag:\s*(\S+)", overlay, re.M)
        if not m:
            raise GhError("newTag not found in overlay")
        return m.group(1)

    def stage_tag(self) -> str:
        return self.tag_of(self.file_at(STAGE_OVERLAY, "main")[0])

    def create_release(self, notes: str, tag: str | None, card: str | None) -> dict:
        tag = tag or self.stage_tag()
        content, file_sha = self.file_at(PROD_OVERLAY, "prod")
        current = self.tag_of(content)
        if current == tag:
            raise GhError(f"prod already runs petclinic:{tag}")
        version = tag.split("-")[0]
        branch = f"release/{version}-{tag.split('-')[-1]}"
        prod_sha = self.req("GET", self.r("/git/ref/heads/prod"))["object"]["sha"]
        try:
            self.req("POST", self.r("/git/refs"), json={"ref": f"refs/heads/{branch}", "sha": prod_sha})
        except GhError as e:
            if "422" not in str(e):
                raise
            self.req("PATCH", self.r(f"/git/refs/heads/{branch}"), json={"sha": prod_sha, "force": True})
            content, file_sha = self.file_at(PROD_OVERLAY, branch)
        new_content = re.sub(r"^(\s*newTag:\s*)\S+", rf"\g<1>{tag}", content, count=1, flags=re.M)
        prefix = f"{card} " if card else ""
        self.req("PUT", self.r(f"/contents/{PROD_OVERLAY}"), json={
            "message": f"{prefix}release: prod petclinic:{current} -> petclinic:{tag}",
            "content": base64.b64encode(new_content.encode("utf-8")).decode(),
            "sha": file_sha, "branch": branch})
        title = f"{prefix}Release {version}: petclinic:{tag} -> prod".strip()
        return self.create_pr(title, notes, "prod", branch, [AGENT_LABEL, "release"])


def print_status(st: dict) -> None:
    print(f"PR #{st['number']} [{st['state']}] {st['title']}")
    print(f"  {st['head']} -> {st['base']}   {st['url']}")
    print(f"  labels : {', '.join(st['labels']) or '-'}")
    checks = ", ".join(f"{k}={v}" for k, v in st["checks"].items()) or "-"
    print(f"  checks : {checks}")
    print(f"  merge  : {st['mergeable_state']}   review comments: {st['review_comments']}")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="github", description="GitHub helper for the AI SDLC demo")
    sub = p.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("pr").add_subparsers(dest="action", required=True)
    c = pr.add_parser("create"); c.add_argument("--title", required=True); c.add_argument("--body", required=True)
    c.add_argument("--base", default="main"); c.add_argument("--card")
    s = pr.add_parser("status"); s.add_argument("number", type=int)
    d = pr.add_parser("diff"); d.add_argument("number", type=int)
    rv = pr.add_parser("review"); rv.add_argument("number", type=int); rv.add_argument("--comments", required=True)
    rv.add_argument("--body", default="Ревью изменений: см. комментарии к строкам.")
    cm = pr.add_parser("comments"); cm.add_argument("number", type=int)
    sub.add_parser("stage-tag")
    rel = sub.add_parser("release").add_subparsers(dest="action", required=True)
    rc = rel.add_parser("create"); rc.add_argument("--notes", required=True); rc.add_argument("--card")
    rc.add_argument("--tag")

    a = p.parse_args(argv)
    try:
        gh = GitHub()
        if a.cmd == "pr" and a.action == "create":
            head = git("rev-parse", "--abbrev-ref", "HEAD")
            if head in ("main", "prod"):
                raise GhError(f"create a feature branch first (current: {head})")
            title = a.title if not a.card or a.card in a.title else f"{a.card} {a.title}"
            pr_obj = gh.create_pr(title, read_text(a.body), a.base, head, [AGENT_LABEL])
            print(f"PR #{pr_obj['number']}: {pr_obj['html_url']}")
        elif a.cmd == "pr" and a.action == "status":
            print_status(gh.status(a.number))
        elif a.cmd == "pr" and a.action == "diff":
            print(gh.diff(a.number))
        elif a.cmd == "pr" and a.action == "review":
            comments = json.loads(read_text(a.comments))
            res = gh.review(a.number, comments, read_text(a.body))
            print(f"PR #{a.number}: review with {len(comments)} comment(s) posted: {res['html_url']}")
        elif a.cmd == "pr" and a.action == "comments":
            for line in gh.comments(a.number):
                print(line)
        elif a.cmd == "stage-tag":
            print(gh.stage_tag())
        elif a.cmd == "release" and a.action == "create":
            pr_obj = gh.create_release(read_text(a.notes), a.tag, a.card)
            print(f"Release PR #{pr_obj['number']}: {pr_obj['html_url']}")
        return 0
    except GhError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except requests.RequestException as e:
        print(f"error: network: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
