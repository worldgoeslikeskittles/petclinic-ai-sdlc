#!/usr/bin/env python3
"""Kaiten CLI for the AI SDLC demo (board "PetClinic AI SDLC").

Environment: KAITEN_DOMAIN (e.g. openide.kaiten.ru), KAITEN_TOKEN, optional KAITEN_BOARD_ID.
Columns and roles are addressed by name, not by id.

  python tools/kaiten.py card get <id>
  python tools/kaiten.py card new <title> [--description <text|@file>]
  python tools/kaiten.py card move <id> <column>
  python tools/kaiten.py card role <id> <role>
  python tools/kaiten.py comment <id> <text|@file>
  python tools/kaiten.py block <id> <text>
  python tools/kaiten.py unblock <id>
  python tools/kaiten.py checklist init <id>
  python tools/kaiten.py checklist tick <id> <item>
  python tools/kaiten.py link <id> <url> <title>
  python tools/kaiten.py archive-demo
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

import requests

BOARD_TITLE = "PetClinic AI SDLC"
ROLE_PROPERTY = "Роль"
ROLES = ["Бизнес", "Аналитик", "Архитектор", "Разработчик", "QA", "Релиз-менеджер"]
ROLE_TAG_PREFIX = "Роль: "  # used when the «Роль» custom field does not exist
APPROVALS_CHECKLIST = "Согласования"
APPROVAL_ITEMS = [
    "Бизнес — требования",
    "Архитектор — ADR",
    "Код-ревью",
    "QA sign-off",
    "Релиз",
]


class KaitenError(Exception):
    pass


def _norm(text: str) -> str:
    """Case-insensitive, emoji/punctuation-insensitive form used for name matching."""
    text = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    return re.sub(r"[^\w]+", " ", text).strip()


def match_one(query: str, names: list[str], what: str) -> str:
    q = _norm(query)
    exact = [n for n in names if _norm(n) == q]
    if exact:
        return exact[0]
    partial = [n for n in names if q and q in _norm(n)]
    if len(partial) == 1:
        return partial[0]
    if partial:
        raise KaitenError(f"{what} '{query}' is ambiguous: {', '.join(partial)}")
    raise KaitenError(f"{what} '{query}' not found. Available: {', '.join(names)}")


def read_text(value: str) -> str:
    """'@path' -> file content, otherwise the value itself."""
    if value.startswith("@"):
        path = Path(value[1:])
        if not path.is_file():
            raise KaitenError(f"file not found: {path}")
        return path.read_text(encoding="utf-8")
    return value


class Kaiten:
    def __init__(self, domain: str | None = None, token: str | None = None) -> None:
        domain = domain or os.environ.get("KAITEN_DOMAIN")
        token = token or os.environ.get("KAITEN_TOKEN")
        if not domain or not token:
            raise KaitenError("set KAITEN_DOMAIN and KAITEN_TOKEN environment variables")
        domain = domain.removeprefix("https://").removeprefix("http://").strip("/")
        self.base = f"https://{domain}/api/latest"
        self.web = f"https://{domain}"
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/json"})
        self._board: dict | None = None
        self._columns: list[dict] | None = None
        self._role_prop: dict | None = None

    # ---------- HTTP ----------
    def req(self, method: str, path: str, **kw):
        for attempt in range(5):
            r = self.s.request(method, self.base + path, timeout=30, **kw)
            if r.status_code == 429:
                time.sleep(1 + attempt)
                continue
            if r.status_code >= 400:
                try:
                    detail = r.json().get("message") or r.text
                except ValueError:
                    detail = r.text
                raise KaitenError(f"{method} {path} -> HTTP {r.status_code}: {str(detail)[:300]}")
            return r.json() if r.content else None
        raise KaitenError(f"{method} {path}: rate limited")

    def get(self, path, **params):
        return self.req("GET", path, params=params or None)

    def post(self, path, body):
        return self.req("POST", path, json=body)

    def patch(self, path, body):
        return self.req("PATCH", path, json=body)

    # ---------- board / columns / roles ----------
    def board(self) -> dict:
        if self._board is None:
            board_id = os.environ.get("KAITEN_BOARD_ID")
            if not board_id:
                for space in self.get("/spaces"):
                    for b in space.get("boards") or []:
                        if b.get("title") == BOARD_TITLE:
                            board_id = b["id"]
                            break
                    if board_id:
                        break
            if not board_id:
                raise KaitenError(f"board '{BOARD_TITLE}' not found (run infra/setup_kaiten.py)")
            self._board = {"id": int(board_id)}
            lanes = self.get(f"/boards/{board_id}/lanes", condition=1)
            self._board["lane_id"] = lanes[0]["id"] if lanes else None
        return self._board

    def columns(self) -> list[dict]:
        if self._columns is None:
            cols = self.get(f"/boards/{self.board()['id']}/columns")
            self._columns = sorted(cols, key=lambda c: c["sort_order"])
        return self._columns

    def column_by_name(self, name: str) -> dict:
        names = [c["title"] for c in self.columns()]
        title = match_one(name, names, "column")
        return next(c for c in self.columns() if c["title"] == title)

    def column_title(self, column_id: int) -> str:
        return next((c["title"] for c in self.columns() if c["id"] == column_id), str(column_id))

    def role_property(self) -> dict | None:
        """The «Роль» select field, or None if it does not exist (then roles are card tags «Роль: X»)."""
        if self._role_prop is None:
            props = self.get("/company/custom-properties")
            prop = next((p for p in props if p["name"] == ROLE_PROPERTY and p.get("condition", "active") != "deleted"), None)
            if prop:
                prop["values"] = self.get(f"/company/custom-properties/{prop['id']}/select-values")
            self._role_prop = prop or {}
        return self._role_prop or None

    # ---------- cards ----------
    def card(self, card_id: int) -> dict:
        return self.get(f"/cards/{card_id}")

    def card_url(self, card_id: int) -> str:
        return f"{self.web}/{card_id}"

    def create_card(self, title: str, description: str = "", column: str | None = None) -> dict:
        b = self.board()
        col = self.column_by_name(column) if column else self.columns()[0]
        body = {"board_id": b["id"], "column_id": col["id"], "title": title, "description": description}
        if b.get("lane_id"):
            body["lane_id"] = b["lane_id"]
        return self.post("/cards", body)

    def move(self, card_id: int, column: str) -> dict:
        col = self.column_by_name(column)
        self.patch(f"/cards/{card_id}", {"column_id": col["id"]})
        return col

    def set_role(self, card_id: int, role: str) -> str:
        prop = self.role_property()
        if prop:
            names = [v["value"] for v in prop["values"]]
            value = match_one(role, names, "role")
            value_id = next(v["id"] for v in prop["values"] if v["value"] == value)
            self.patch(f"/cards/{card_id}", {"properties": {f"id_{prop['id']}": [value_id]}})
            return value
        # Fallback without the custom field: exactly one tag «Роль: <role>» on the card.
        value = match_one(role, ROLES, "role")
        for tag in self.card(card_id).get("tags") or []:
            if tag["name"].startswith(ROLE_TAG_PREFIX) and tag["name"] != ROLE_TAG_PREFIX + value:
                self.req("DELETE", f"/cards/{card_id}/tags/{tag['id']}")
        if not any(t["name"] == ROLE_TAG_PREFIX + value for t in self.card(card_id).get("tags") or []):
            self.post(f"/cards/{card_id}/tags", {"name": ROLE_TAG_PREFIX + value})
        return value

    def role_of(self, card: dict) -> str | None:
        prop = self.role_property()
        if prop:
            ids = (card.get("properties") or {}).get(f"id_{prop['id']}") or []
            names = [v["value"] for v in prop["values"] if v["id"] in ids]
        else:
            names = [t["name"].removeprefix(ROLE_TAG_PREFIX) for t in card.get("tags") or []
                     if t["name"].startswith(ROLE_TAG_PREFIX)]
        return ", ".join(names) or None

    def comments(self, card_id: int) -> list[dict]:
        return self.get(f"/cards/{card_id}/comments")

    def comment(self, card_id: int, text: str) -> dict:
        return self.post(f"/cards/{card_id}/comments", {"text": text})

    def blockers(self, card_id: int) -> list[dict]:
        return self.get(f"/cards/{card_id}/blockers")

    def block(self, card_id: int, reason: str) -> str:
        reason = reason.strip()
        if not reason.startswith("⛔"):
            reason = f"⛔ {reason}"
        self.post(f"/cards/{card_id}/blockers", {"reason": reason})
        return reason

    def unblock(self, card_id: int) -> int:
        active = [b for b in self.blockers(card_id) if not b.get("released")]
        if active:
            self.patch(f"/cards/{card_id}", {"blocked": False})
        return len(active)

    def checklist(self, card: dict, name: str) -> dict | None:
        return next((c for c in card.get("checklists") or [] if c.get("name") == name and not c.get("deleted")), None)

    def checklist_init(self, card_id: int) -> tuple[dict, bool]:
        existing = self.checklist(self.card(card_id), APPROVALS_CHECKLIST)
        if existing:
            return existing, False
        cl = self.post(f"/cards/{card_id}/checklists", {"name": APPROVALS_CHECKLIST})
        for i, text in enumerate(APPROVAL_ITEMS, start=1):
            self.post(f"/cards/{card_id}/checklists/{cl['id']}/items", {"text": text, "sort_order": i})
        return cl, True

    def checklist_tick(self, card_id: int, item: str) -> str:
        cl = self.checklist(self.card(card_id), APPROVALS_CHECKLIST)
        if not cl:
            raise KaitenError(f"checklist '{APPROVALS_CHECKLIST}' not found: run 'checklist init {card_id}'")
        items = sorted((i for i in cl.get("items") or [] if not i.get("deleted")), key=lambda x: x.get("sort_order", 0))
        text = match_one(item, [i["text"] for i in items], "checklist item")
        target = next(i for i in items if i["text"] == text)
        self.patch(f"/cards/{card_id}/checklists/{cl['id']}/items/{target['id']}", {"checked": True})
        return text

    def link(self, card_id: int, url: str, title: str) -> dict:
        return self.post(f"/cards/{card_id}/external-links", {"url": url, "description": title})

    def live_cards(self) -> list[dict]:
        cards, offset = [], 0
        while True:
            page = self.get("/cards", board_id=self.board()["id"], condition=1, limit=100, offset=offset)
            cards += page
            if len(page) < 100:
                return cards
            offset += 100

    def archive(self, card_id: int) -> None:
        self.patch(f"/cards/{card_id}", {"condition": 2})


# ---------------- CLI ----------------
def print_card(k: Kaiten, card_id: int) -> None:
    c = k.card(card_id)
    print(f"K-{c['id']}  {c['title']}")
    print(f"  column : {k.column_title(c.get('column_id'))}")
    print(f"  role   : {k.role_of(c) or '-'}")
    print(f"  url    : {k.card_url(c['id'])}")
    if c.get("description"):
        print("  description:")
        for line in str(c["description"]).splitlines():
            print(f"    {line}")
    active = [b for b in c.get("blockers") or [] if not b.get("released")]
    print(f"  blocked: {'yes' if active else 'no'}")
    for b in active:
        print(f"    {b.get('reason')}")
    for cl in c.get("checklists") or []:
        if cl.get("deleted"):
            continue
        print(f"  checklist «{cl['name']}»:")
        for i in sorted(cl.get("items") or [], key=lambda x: x.get("sort_order", 0)):
            if not i.get("deleted"):
                print(f"    [{'x' if i.get('checked') else ' '}] {i['text']}")
    for link in c.get("external_links") or []:
        print(f"  link   : {link.get('description') or ''} {link['url']}")
    comments = k.comments(card_id)
    print(f"  comments ({len(comments)}):")
    for cm in comments:
        when = (cm.get("created") or "")[:16].replace("T", " ")
        author = (cm.get("author") or {}).get("full_name") or cm.get("author_id")
        print(f"    --- #{cm['id']} {when} {author}")
        for line in (cm.get("text") or "").splitlines():
            print(f"    {line}")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="kaiten", description="Kaiten CLI for the AI SDLC demo")
    sub = p.add_subparsers(dest="cmd", required=True)

    card = sub.add_parser("card").add_subparsers(dest="action", required=True)
    g = card.add_parser("get"); g.add_argument("id", type=int)
    n = card.add_parser("new"); n.add_argument("title"); n.add_argument("--description", default="")
    n.add_argument("--column")
    m = card.add_parser("move"); m.add_argument("id", type=int); m.add_argument("column")
    r = card.add_parser("role"); r.add_argument("id", type=int); r.add_argument("role")

    c = sub.add_parser("comment"); c.add_argument("id", type=int); c.add_argument("text")
    b = sub.add_parser("block"); b.add_argument("id", type=int); b.add_argument("text")
    u = sub.add_parser("unblock"); u.add_argument("id", type=int)

    cl = sub.add_parser("checklist").add_subparsers(dest="action", required=True)
    ci = cl.add_parser("init"); ci.add_argument("id", type=int)
    ct = cl.add_parser("tick"); ct.add_argument("id", type=int); ct.add_argument("item")

    ln = sub.add_parser("link"); ln.add_argument("id", type=int); ln.add_argument("url"); ln.add_argument("title")
    sub.add_parser("archive-demo")

    a = p.parse_args(argv)
    try:
        k = Kaiten()
        if a.cmd == "card" and a.action == "get":
            print_card(k, a.id)
        elif a.cmd == "card" and a.action == "new":
            created = k.create_card(a.title, read_text(a.description), a.column)
            print(f"created K-{created['id']} in «{k.column_title(created['column_id'])}»: {k.card_url(created['id'])}")
        elif a.cmd == "card" and a.action == "move":
            col = k.move(a.id, a.column)
            print(f"K-{a.id} -> «{col['title']}»")
        elif a.cmd == "card" and a.action == "role":
            print(f"K-{a.id} role: {k.set_role(a.id, a.role)}")
        elif a.cmd == "comment":
            k.comment(a.id, read_text(a.text))
            print(f"K-{a.id}: comment added")
        elif a.cmd == "block":
            print(f"K-{a.id}: blocked {k.block(a.id, a.text)}")
        elif a.cmd == "unblock":
            print(f"K-{a.id}: released {k.unblock(a.id)} blocker(s)")
        elif a.cmd == "checklist" and a.action == "init":
            cl_obj, created = k.checklist_init(a.id)
            print(f"K-{a.id}: checklist «{APPROVALS_CHECKLIST}» {'created' if created else 'already exists'}")
        elif a.cmd == "checklist" and a.action == "tick":
            print(f"K-{a.id}: [x] {k.checklist_tick(a.id, a.item)}")
        elif a.cmd == "link":
            k.link(a.id, a.url, a.title)
            print(f"K-{a.id}: link «{a.title}» added")
        elif a.cmd == "archive-demo":
            cards = k.live_cards()
            for cd in cards:
                k.archive(cd["id"])
                print(f"archived K-{cd['id']} {cd['title']}")
            print(f"{len(cards)} card(s) archived")
        return 0
    except KaitenError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except requests.RequestException as e:
        print(f"error: network: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
