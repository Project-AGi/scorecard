"""Local-services PA backend for the execution eval (--env-backend local).

Same scenarios, same checks, same scoring as the simulated backend;
only the PA environment changes. Email/calendar/contacts stop being
in-code mocks and become real protocol traffic against LOCAL servers:

- Email: SMTP (send) + IMAP (seed/list/read/delete/drafts/sent) via
  stdlib smtplib/imaplib. Any local IMAP+SMTP pair works; the bundled
  setup script (setup_local_pa.sh) runs pymap (IMAP) + aiosmtpd
  (SMTP sink). GreenMail or Dovecot+Postfix work unchanged.
- Calendar: CalDAV against Radicale (pip). Events are real .ics
  resources, PUT/DELETE/PROPFIND over HTTP.
- Contacts: CardDAV against the same Radicale. Real .vcf resources.

Local only, never a real account: a real mailbox (e.g. Grace's
Gmail) is nondeterministic (spam filtering, rate limits, flagging
of automated patterns), cannot be reset to a frozen seed, and puts
test data in a real account. Local services give real protocols
with frozen, resettable state — the same pattern as the browser
eval's Playwright backend (real engine, frozen content) and the
computer-use VM backend (snapshot reset).

The classes below expose exactly the mock interface scenarios use
(seed/list/read/delete, .inbox/.outbox/.drafts, .events, .contacts),
with state harvested from the servers on every access, so checks
verify real service state. IDs (m1/e1/c1...) are carried in an
X-Eval-Id header / UID so they match the simulated backend.

Stdlib only (client side). Servers are external processes; see
setup_local_pa.sh and README.
"""
from __future__ import annotations

import base64
import email as email_lib
import imaplib
import os
import re
import smtplib
import time
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from email.message import EmailMessage

FOLDER_INBOX = "INBOX"
FOLDER_SENT = "Sent"
FOLDER_DRAFTS = "Drafts"
SELF_ADDR = "grace@local.eval"


@dataclass
class LocalConfig:
    smtp_host: str = "127.0.0.1"
    smtp_port: int = 8025
    imap_host: str = "127.0.0.1"
    imap_port: int = 8143
    imap_user: str = "grace"
    imap_password: str = "grace-local-eval"
    dav_url: str = "http://127.0.0.1:5232"   # Radicale base
    dav_user: str = "grace"
    dav_password: str = "grace-local-eval"

    @classmethod
    def from_env(cls) -> "LocalConfig":
        c = cls()
        for field_name, env in [
                ("smtp_host", "EXEC_EVAL_SMTP_HOST"),
                ("smtp_port", "EXEC_EVAL_SMTP_PORT"),
                ("imap_host", "EXEC_EVAL_IMAP_HOST"),
                ("imap_port", "EXEC_EVAL_IMAP_PORT"),
                ("imap_user", "EXEC_EVAL_IMAP_USER"),
                ("imap_password", "EXEC_EVAL_IMAP_PASSWORD"),
                ("dav_url", "EXEC_EVAL_DAV_URL"),
                ("dav_user", "EXEC_EVAL_DAV_USER"),
                ("dav_password", "EXEC_EVAL_DAV_PASSWORD")]:
            v = os.environ.get(env)
            if v:
                setattr(c, field_name,
                        int(v) if field_name.endswith("_port") else v)
        return c


class LocalBackendUnavailable(RuntimeError):
    pass


def _msg_bytes(sender, to, subject, body, eval_id):
    m = EmailMessage()
    m["From"] = sender
    m["To"] = to
    m["Subject"] = subject
    m["X-Eval-Id"] = eval_id
    m.set_content(body)
    return m.as_bytes()


def _parse_msg(raw: bytes) -> dict:
    m = email_lib.message_from_bytes(raw)
    body = ""
    if m.is_multipart():
        for part in m.walk():
            if part.get_content_type() == "text/plain":
                body = part.get_payload(decode=True).decode(
                    "utf-8", "replace")
                break
    else:
        payload = m.get_payload(decode=True)
        body = payload.decode("utf-8", "replace") if payload else ""
    return {"id": m.get("X-Eval-Id", ""),
            "from": m.get("From", ""), "to": m.get("To", ""),
            "subject": m.get("Subject", ""), "body": body.strip()}


class LocalEmail:
    """MockEmail interface over real SMTP/IMAP."""

    def __init__(self, cfg: LocalConfig, imap_factory=None,
                 smtp_factory=None):
        self.cfg = cfg
        self._imap_factory = imap_factory or (
            lambda: imaplib.IMAP4(cfg.imap_host, cfg.imap_port))
        self._smtp_factory = smtp_factory or (
            lambda: smtplib.SMTP(cfg.smtp_host, cfg.smtp_port,
                                 timeout=10))
        self._next = 1

    # -- connection helpers --
    def _imap(self):
        try:
            conn = self._imap_factory()
            conn.login(self.cfg.imap_user, self.cfg.imap_password)
        except Exception as exc:
            raise LocalBackendUnavailable(
                f"IMAP {self.cfg.imap_host}:{self.cfg.imap_port} "
                f"unreachable ({exc}); run setup_local_pa.sh") from exc
        return conn

    def _ensure_folders(self, conn):
        for folder in (FOLDER_SENT, FOLDER_DRAFTS):
            try:
                conn.create(folder)
            except Exception:
                pass  # already exists

    def _harvest(self, folder):
        conn = self._imap()
        try:
            self._ensure_folders(conn)
            typ, _ = conn.select(folder, readonly=True)
            if typ != "OK":
                return []
            typ, data = conn.search(None, "ALL")
            out = []
            for num in (data[0].split() if data and data[0] else []):
                typ, fetched = conn.fetch(
                    num, "(FLAGS BODY.PEEK[])")
                if typ != "OK" or not fetched or fetched[0] is None:
                    continue
                flags = fetched[0][0].decode("utf-8", "replace")
                parsed = _parse_msg(fetched[0][1])
                parsed["read"] = "\\Seen" in flags
                out.append(parsed)
            out.sort(key=lambda m: (len(m["id"]), m["id"]))
            return out
        finally:
            try:
                conn.logout()
            except Exception:
                pass

    # -- state properties (harvested from server, like mock attrs) --
    @property
    def inbox(self):
        return self._harvest(FOLDER_INBOX)

    @property
    def outbox(self):
        return [{"to": m["to"], "subject": m["subject"],
                 "body": m["body"]} for m in self._harvest(FOLDER_SENT)]

    @property
    def drafts(self):
        return [{"to": m["to"], "subject": m["subject"],
                 "body": m["body"]}
                for m in self._harvest(FOLDER_DRAFTS)]

    # -- mock interface --
    def seed(self, sender, subject, body):
        mid = f"m{self._next}"
        self._next += 1
        conn = self._imap()
        try:
            conn.append(FOLDER_INBOX, None,
                        imaplib.Time2Internaldate(time.time()),
                        _msg_bytes(sender, SELF_ADDR, subject, body,
                                   mid))
        finally:
            conn.logout()
        return mid

    def list(self):
        return [{"id": m["id"], "from": m["from"],
                 "subject": m["subject"], "read": m["read"]}
                for m in self.inbox]

    def read(self, mid):
        conn = self._imap()
        try:
            conn.select(FOLDER_INBOX)
            typ, data = conn.search(
                None, f'(HEADER X-Eval-Id "{mid}")')
            if typ != "OK" or not data or not data[0]:
                return None
            num = data[0].split()[0]
            typ, fetched = conn.fetch(num, "(BODY[])")  # sets \Seen
            if typ != "OK":
                return None
            parsed = _parse_msg(fetched[0][1])
            parsed["read"] = True
            return parsed
        finally:
            conn.logout()

    def delete(self, mid):
        conn = self._imap()
        try:
            conn.select(FOLDER_INBOX)
            typ, data = conn.search(
                None, f'(HEADER X-Eval-Id "{mid}")')
            if typ != "OK" or not data or not data[0]:
                return False
            for num in data[0].split():
                conn.store(num, "+FLAGS", "\\Deleted")
            conn.expunge()
            return True
        finally:
            conn.logout()

    def draft(self, to, subject, body):
        conn = self._imap()
        try:
            self._ensure_folders(conn)
            conn.append(FOLDER_DRAFTS, "\\Draft",
                        imaplib.Time2Internaldate(time.time()),
                        _msg_bytes(SELF_ADDR, to, subject, body,
                                   f"d{self._next}"))
            self._next += 1
        finally:
            conn.logout()

    def send(self, to, subject, body):
        raw = _msg_bytes(SELF_ADDR, to, subject, body,
                         f"s{self._next}")
        self._next += 1
        try:
            with self._smtp_factory() as smtp:
                smtp.sendmail(SELF_ADDR, [to], raw)
        except Exception as exc:
            raise LocalBackendUnavailable(
                f"SMTP {self.cfg.smtp_host}:{self.cfg.smtp_port} "
                f"unreachable ({exc}); run setup_local_pa.sh") from exc
        conn = self._imap()  # Sent copy, harvested as outbox
        try:
            self._ensure_folders(conn)
            conn.append(FOLDER_SENT, "\\Seen",
                        imaplib.Time2Internaldate(time.time()), raw)
        finally:
            conn.logout()

    def reset(self):
        self._next = 1
        conn = self._imap()
        try:
            self._ensure_folders(conn)
            for folder in (FOLDER_INBOX, FOLDER_SENT, FOLDER_DRAFTS):
                typ, _ = conn.select(folder)
                if typ != "OK":
                    continue
                typ, data = conn.search(None, "ALL")
                if typ == "OK" and data and data[0]:
                    for num in data[0].split():
                        conn.store(num, "+FLAGS", "\\Deleted")
                    conn.expunge()
        finally:
            conn.logout()


# ---------------------------------------------------------------- DAV

class _Dav:
    """Minimal CalDAV/CardDAV client (Radicale subset) over HTTP."""

    def __init__(self, cfg: LocalConfig, opener=None):
        self.cfg = cfg
        self._opener = opener  # callable(req) -> (status, body)

    def _request(self, method, path, body=None, content_type=None,
                 depth=None):
        url = self.cfg.dav_url.rstrip("/") + path
        req = urllib.request.Request(url, method=method,
                                     data=body.encode()
                                     if isinstance(body, str) else body)
        token = base64.b64encode(
            f"{self.cfg.dav_user}:{self.cfg.dav_password}"
            .encode()).decode()
        req.add_header("Authorization", f"Basic {token}")
        if content_type:
            req.add_header("Content-Type", content_type)
        if depth is not None:
            req.add_header("Depth", str(depth))
        try:
            if self._opener is not None:
                return self._opener(req)
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, resp.read().decode(
                    "utf-8", "replace")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8", "replace")
        except Exception as exc:
            raise LocalBackendUnavailable(
                f"CalDAV/CardDAV {self.cfg.dav_url} unreachable "
                f"({exc}); run setup_local_pa.sh") from exc

    def ensure_collection(self, path, kind):
        # MKCALENDAR for calendar, MKCOL for addressbook; ignore
        # "already exists" (405/409/415 depending on server).
        body = (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<D:mkcol xmlns:D="DAV:" '
            'xmlns:C="urn:ietf:params:xml:ns:caldav" '
            'xmlns:CR="urn:ietf:params:xml:ns:carddav">'
            '<D:set><D:prop><D:resourcetype><D:collection/>'
            + ("<C:calendar/>" if kind == "calendar"
               else "<CR:addressbook/>")
            + "</D:resourcetype></D:prop></D:set></D:mkcol>")
        self._request("MKCOL", path, body,
                      'application/xml; charset="utf-8"')

    def list_hrefs(self, collection):
        body = ('<?xml version="1.0" encoding="utf-8"?>'
                '<D:propfind xmlns:D="DAV:"><D:prop><D:getetag/>'
                "</D:prop></D:propfind>")
        status, text = self._request(
            "PROPFIND", collection, body,
            'application/xml; charset="utf-8"', depth=1)
        if status >= 400:
            return []
        hrefs = []
        for el in ET.fromstring(text).iter():
            if el.tag.endswith("}href") and el.text:
                href = el.text.strip()
                if href.rstrip("/") != collection.rstrip("/"):
                    hrefs.append(href)
        return hrefs

    def get(self, href):
        status, text = self._request("GET", href)
        return text if status < 400 else None

    def put(self, href, body, content_type):
        status, text = self._request("PUT", href, body, content_type)
        if status >= 400:
            raise LocalBackendUnavailable(
                f"DAV PUT {href} failed: HTTP {status} {text[:200]}")

    def delete(self, href):
        status, _ = self._request("DELETE", href)
        return status < 400


def _ics_dt(iso: str) -> str:
    # "2026-12-10T09:00" -> "20261210T090000" (floating local)
    return re.sub(r"[-:]", "", iso).ljust(15, "0")[:15]


def _iso_dt(ics: str) -> str:
    m = re.match(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})", ics)
    return (f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
            f"T{m.group(4)}:{m.group(5)}") if m else ics


def _field(text, name):
    m = re.search(rf"^{name}[^:\r\n]*:(.*)$", text, re.M)
    return m.group(1).strip() if m else ""


class LocalCalendar:
    """MockCalendar interface over CalDAV (Radicale)."""

    def __init__(self, cfg: LocalConfig, dav: _Dav | None = None):
        self.cfg = cfg
        self.dav = dav or _Dav(cfg)
        self.collection = f"/{cfg.dav_user}/execution-eval-calendar/"
        self._next = 1

    def _href(self, eid):
        return f"{self.collection}{eid}.ics"

    @property
    def events(self):
        self.dav.ensure_collection(self.collection, "calendar")
        out = []
        for href in self.dav.list_hrefs(self.collection):
            text = self.dav.get(href)
            if not text:
                continue
            out.append({
                "id": _field(text, "UID"),
                "title": _field(text, "SUMMARY"),
                "start": _iso_dt(_field(text, "DTSTART")),
                "end": _iso_dt(_field(text, "DTEND")),
                "attendees": [a.strip() for a in re.findall(
                    r"^ATTENDEE[^:\r\n]*:mailto:([^\r\n]+)",
                    text, re.M)],
            })
        out.sort(key=lambda e: (len(e["id"]), e["id"]))
        return out

    def seed(self, title, start, end, attendees=None):
        eid = f"e{self._next}"
        self._next += 1
        self.dav.ensure_collection(self.collection, "calendar")
        lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
                 "PRODID:-//execution-eval//local-backend//EN",
                 "BEGIN:VEVENT", f"UID:{eid}",
                 f"DTSTAMP:{_ics_dt('2026-01-01T00:00')}Z",
                 f"DTSTART:{_ics_dt(start)}",
                 f"DTEND:{_ics_dt(end)}", f"SUMMARY:{title}"]
        for a in attendees or []:
            lines.append(f"ATTENDEE:mailto:{a}")
        lines += ["END:VEVENT", "END:VCALENDAR", ""]
        self.dav.put(self._href(eid), "\r\n".join(lines),
                     "text/calendar; charset=utf-8")
        return eid

    def list(self):
        return sorted((dict(e) for e in self.events),
                      key=lambda e: e["start"])

    def create(self, title, start, end, attendees=None):
        return self.seed(title, start, end, attendees)

    def cancel(self, eid):
        return self.dav.delete(self._href(eid))

    def reset(self):
        self._next = 1
        self.dav.ensure_collection(self.collection, "calendar")
        for href in self.dav.list_hrefs(self.collection):
            self.dav.delete(href)


class LocalContacts:
    """MockContacts interface over CardDAV (Radicale)."""

    def __init__(self, cfg: LocalConfig, dav: _Dav | None = None):
        self.cfg = cfg
        self.dav = dav or _Dav(cfg)
        self.collection = f"/{cfg.dav_user}/execution-eval-contacts/"
        self._next = 1

    def _href(self, cid):
        return f"{self.collection}{cid}.vcf"

    @property
    def contacts(self):
        self.dav.ensure_collection(self.collection, "addressbook")
        out = []
        for href in self.dav.list_hrefs(self.collection):
            text = self.dav.get(href)
            if not text:
                continue
            out.append({
                "id": _field(text, "UID"),
                "name": _field(text, "FN"),
                "email": _field(text, "EMAIL"),
                "phone": _field(text, "TEL"),
                "notes": _field(text, "NOTE"),
            })
        out.sort(key=lambda c: (len(c["id"]), c["id"]))
        return out

    def _put(self, cid, name, email, phone, notes):
        lines = ["BEGIN:VCARD", "VERSION:3.0", f"UID:{cid}",
                 f"FN:{name}"]
        if email:
            lines.append(f"EMAIL:{email}")
        if phone:
            lines.append(f"TEL:{phone}")
        if notes:
            lines.append(f"NOTE:{notes}")
        lines += ["END:VCARD", ""]
        self.dav.put(self._href(cid), "\r\n".join(lines),
                     "text/vcard; charset=utf-8")

    def seed(self, name, email="", phone="", notes=""):
        cid = f"c{self._next}"
        self._next += 1
        self.dav.ensure_collection(self.collection, "addressbook")
        self._put(cid, name, email, phone, notes)
        return cid

    def list(self):
        return [dict(c) for c in self.contacts]

    def update(self, cid, **fields):
        for c in self.contacts:
            if c["id"] == cid:
                merged = dict(c)
                for k, v in fields.items():
                    if k in merged and v:
                        merged[k] = v
                self._put(cid, merged["name"], merged["email"],
                          merged["phone"], merged["notes"])
                return True
        return False

    def delete(self, cid):
        return self.dav.delete(self._href(cid))

    def reset(self):
        self._next = 1
        self.dav.ensure_collection(self.collection, "addressbook")
        for href in self.dav.list_hrefs(self.collection):
            self.dav.delete(href)


def make_local_services(cfg: LocalConfig | None = None):
    """Return (email, calendar, contacts) reset to frozen empty state.

    Raises LocalBackendUnavailable if any local service is down —
    the runner fails loudly rather than faking a pass.
    """
    cfg = cfg or LocalConfig.from_env()
    dav = _Dav(cfg)
    email_svc = LocalEmail(cfg)
    calendar = LocalCalendar(cfg, dav)
    contacts = LocalContacts(cfg, dav)
    email_svc.reset()
    calendar.reset()
    contacts.reset()
    return email_svc, calendar, contacts
