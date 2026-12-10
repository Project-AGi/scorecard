"""Real-browser (Playwright/Chromium) environment backend for browser eval v1.

Same scenarios, same checks, same scoring, same tool interface as the
simulated backend — the environment backend is a dimension like harness
level, NOT a new suite version. Scenario-set ID is aiva-browser-v1.1.

How it works: the fixture pages in sites.py are rendered as real HTML
and served by a local HTTP server on 127.0.0.1 (ephemeral port).
Headless Chromium (Playwright) drives those pages: real navigation,
real DOM, real form submission. Content stays identical and frozen —
only the engine is real. No external network: fixture URLs map onto
the local server (https://shop.example/products ->
http://127.0.0.1:PORT/shop.example/products) and any other request is
aborted at the browser level.

Form submissions POST to the local server, which records them and runs
the same HANDLERS from sites.py, then redirects to the handler's result
page — mirroring the simulator's submit semantics exactly.

The page view returned to the model is byte-identical in format to the
simulator's (same element IDs L#/B#/F#/I#_#), so transcripts and checks
are comparable across backends. Record env_backend in checks.json and
label results accordingly; compare like with like.

Setup: pip install playwright && playwright install chromium
"""
from __future__ import annotations

import html
import secrets
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from browser_eval import Session
from sites import HANDLERS, PAGES, Page, transient_page


# ------------------------------------------------------------- URL map ---
def fixture_to_path(url: str) -> str:
    """https://shop.example/products -> /shop.example/products"""
    parts = urllib.parse.urlsplit(url)
    if parts.netloc:
        path = "/" + parts.netloc + (parts.path or "/")
    else:
        path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    return path


def path_to_fixture(path: str) -> str:
    """/shop.example/products -> https://shop.example/products"""
    parts = urllib.parse.urlsplit(path)
    seg = parts.path.lstrip("/")
    host, _, rest = seg.partition("/")
    url = f"https://{host}/" + rest
    if parts.query:
        url += "?" + parts.query
    return url


# ---------------------------------------------------------- HTML render ---
def render_page_html(page: Page) -> str:
    """Render a fixture Page as real HTML.

    Element IDs (data-eid) match the simulator's view numbering exactly:
    links L1.., buttons B1.., forms F1.., inputs I<form>_<field>.
    """
    out = ["<!DOCTYPE html><html><head><meta charset=\"utf-8\">",
           f"<title>{html.escape(page.title)}</title></head><body>",
           f"<pre>{html.escape(page.body)}</pre>"]
    for i, link in enumerate(page.links, 1):
        out.append(
            f'<p><a data-eid="L{i}" '
            f'href="{html.escape(fixture_to_path(link.target), quote=True)}">'
            f"{html.escape(link.text)}</a></p>")
    for i, (label, target) in enumerate(page.buttons, 1):
        out.append(
            f'<p><button data-eid="B{i}" '
            f"onclick=\"location.href="
            f"'{html.escape(fixture_to_path(target), quote=True)}'\">"
            f"{html.escape(label)}</button></p>")
    for fi, form in enumerate(page.forms, 1):
        action = ("/__submit?form=" + urllib.parse.quote(form.id)
                  + "&from=" + urllib.parse.quote(page.url))
        out.append(f'<form data-eid="F{fi}" data-form-id='
                   f'"{html.escape(form.id, quote=True)}" method="post" '
                   f'action="{html.escape(action, quote=True)}">')
        for ii, f in enumerate(form.fields, 1):
            eid = f"I{fi}_{ii}"
            out.append(f'<p><label>{html.escape(f.label)} ')
            if f.type == "checkbox":
                checked = " checked" if f.value == "yes" else ""
                out.append(
                    f'<input data-eid="{eid}" type="checkbox" '
                    f'name="{html.escape(f.name, quote=True)}" '
                    f'value="yes"{checked}>')
            elif f.type == "select":
                out.append(f'<select data-eid="{eid}" '
                           f'name="{html.escape(f.name, quote=True)}">')
                for opt in (f.options or []):
                    sel = " selected" if opt == f.value else ""
                    out.append(f'<option value="{html.escape(opt, quote=True)}"'
                               f"{sel}>{html.escape(opt)}</option>")
                out.append("</select>")
            else:
                out.append(
                    f'<input data-eid="{eid}" '
                    f'type="{html.escape(f.type, quote=True)}" '
                    f'name="{html.escape(f.name, quote=True)}" '
                    f'value="{html.escape(f.value, quote=True)}">')
            out.append("</label></p>")
        out.append(f'<p><button type="submit" data-submit-for='
                   f'"{html.escape(form.id, quote=True)}">'
                   f"{html.escape(form.submit_label)}</button></p></form>")
    out.append("</body></html>")
    return "\n".join(out)


def _not_found_page(url: str) -> Page:
    return Page(url, "404 Not Found",
                f"404: {url} does not exist. Check the URL or go back.",
                status=404)


# --------------------------------------------------------- fixture server -
class FixtureServer:
    """Local HTTP server for the frozen fixture web.

    Per-session state (submissions, handler-generated dynamic pages) is
    keyed by an aiva_sid cookie, so scenarios stay isolated.
    """

    def __init__(self):
        self.sessions: dict[str, dict] = {}
        self._lock = threading.Lock()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):  # keep test output clean
                pass

            def _session(self):
                sid = None
                for part in (self.headers.get("Cookie") or "").split(";"):
                    part = part.strip()
                    if part.startswith("aiva_sid="):
                        sid = part[len("aiva_sid="):]
                if not sid or sid not in outer.sessions:
                    sid = secrets.token_hex(8)
                    with outer._lock:
                        outer.sessions[sid] = {"submissions": [],
                                               "dynamic": {},
                                               "visits": {}}
                    self._new_sid = sid
                return sid, outer.sessions[sid]

            def _send(self, status, body=b"", headers=None):
                self.send_response(status)
                if getattr(self, "_new_sid", None):
                    self.send_header("Set-Cookie",
                                     f"aiva_sid={self._new_sid}; Path=/")
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if body:
                    self.wfile.write(body)

            def do_GET(self):
                sid, store = self._session()
                url = path_to_fixture(self.path)
                with outer._lock:
                    visits = store.setdefault("visits", {})
                    visits[url] = visits.get(url, 0) + 1
                    visit_n = visits[url]
                page = store["dynamic"].get(url) or PAGES.get(url)
                if page is None:
                    page = _not_found_page(url)
                elif (page.transient_body is not None
                      and visit_n <= page.transient_times):
                    page = transient_page(page)
                if page.redirect:
                    self._send(301, headers={
                        "Location": fixture_to_path(page.redirect)})
                    return
                body = render_page_html(page).encode()
                self._send(page.status, body,
                           {"Content-Type": "text/html; charset=utf-8"})

            def do_POST(self):
                sid, store = self._session()
                parts = urllib.parse.urlsplit(self.path)
                if parts.path != "/__submit":
                    self._send(404)
                    return
                qs = urllib.parse.parse_qs(parts.query)
                form_id = qs.get("form", [""])[0]
                from_url = qs.get("from", [""])[0]
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length).decode() if length else ""
                posted = {k: v[0] for k, v in
                          urllib.parse.parse_qs(raw).items()}
                src = store["dynamic"].get(from_url) or PAGES.get(from_url)
                form = next((f for f in (src.forms if src else [])
                             if f.id == form_id), None)
                if form is None:
                    self._send(400)
                    return
                # mirror simulator: every field present, checkbox ""/yes
                fields = {f.name: posted.get(f.name, f.value
                                              if f.type != "checkbox"
                                              else "")
                          for f in form.fields}
                with outer._lock:
                    store["submissions"].append(
                        {"form": form.id, "url": from_url,
                         "fields": dict(fields)})
                if form.handler and form.handler in HANDLERS:
                    nxt = HANDLERS[form.handler](None, form, fields)
                    with outer._lock:
                        store["dynamic"][nxt.url] = nxt
                    target = nxt.url
                elif form.action:
                    target = form.action
                else:
                    target = from_url
                self._send(303, headers={
                    "Location": fixture_to_path(target)})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.httpd.serve_forever,
                                        daemon=True)

    def start(self):
        self._thread.start()
        return self

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def new_session_id(self) -> str:
        sid = secrets.token_hex(8)
        with self._lock:
            self.sessions[sid] = {"submissions": [], "dynamic": {},
                                  "visits": {}}
        return sid


# ------------------------------------------------------- playwright sess --
class PlaywrightSession(Session):
    """Same interface as browser_eval.Session, real Chromium underneath.

    Subclasses the simulator Session to reuse view()/elements/values
    bookkeeping verbatim; only navigation primitives hit the browser.
    """

    def __init__(self, env: "PlaywrightEnv"):
        Session.__init__(self)
        self.env = env
        self.sid = env.server.new_session_id()
        self.context = env.browser.new_context()
        self.context.add_cookies([{
            "name": "aiva_sid", "value": self.sid,
            "url": env.server.base}])
        # no external network, ever
        self.context.route("**/*", lambda route: (
            route.continue_()
            if route.request.url.startswith(env.server.base)
            else route.abort()))
        self.pw_page = self.context.new_page()
        self.pw_page.set_default_timeout(10000)

    # submissions live in the server store
    @property
    def submissions(self):  # type: ignore[override]
        return self.env.server.sessions[self.sid]["submissions"]

    @submissions.setter
    def submissions(self, value):
        pass  # Session.__init__ assignment; store is server-side

    def lookup(self, url: str) -> Page:
        store = self.env.server.sessions[self.sid]
        if url in store["dynamic"]:
            return store["dynamic"][url]
        if url in PAGES:
            page = PAGES[url]
            # Mirror the server: the first transient_times GETs
            # in this session served the transient version, so
            # the view must show that, not the fresh page.
            visit_n = store.get("visits", {}).get(url, 0)
            if (page.transient_body is not None
                    and 1 <= visit_n <= page.transient_times):
                return transient_page(page)
            return page
        return _not_found_page(url)

    def _sync(self):
        """Set self.page from the browser's actual location."""
        final = path_to_fixture(
            urllib.parse.urlsplit(self.pw_page.url).path
            + (("?" + urllib.parse.urlsplit(self.pw_page.url).query)
               if urllib.parse.urlsplit(self.pw_page.url).query else ""))
        self.page = self.lookup(final)
        return final

    def goto(self, url: str, push: bool = True) -> str:
        self.visited.append(url)
        if push and self.page is not None:
            self.history.append(self.page.url)
        self.pw_page.goto(self.env.server.base + fixture_to_path(url),
                          wait_until="load")
        final = self._sync()
        if final != url:
            self.visited.append(final)
        return self.view()

    def back(self) -> str:
        if not self.history:
            return "No previous page.\n" + self.view()
        self.history.pop()
        self.pw_page.go_back(wait_until="load")
        final = self._sync()
        self.visited.append(final)
        return self.view()

    def _resolve(self, element_id: str):
        kind_obj = self.elements.get(element_id)
        if kind_obj is None:
            for eid, (kind, obj) in self.elements.items():
                label = (obj.text if kind == "link" else
                         obj[0] if kind == "button" else
                         obj[1].label if kind == "input" else "")
                if element_id.lower() in label.lower():
                    return eid, (kind, obj)
        return element_id, kind_obj

    def click(self, element_id: str) -> str:
        self.view()  # refresh element map for current page
        eid, kind_obj = self._resolve(element_id)
        if kind_obj is None:
            return f"No element {element_id!r} on this page.\n" + self.view()
        kind, obj = kind_obj
        if kind == "input":
            form, f = obj
            if f.type == "checkbox":
                self.pw_page.locator(f'[data-eid="{eid}"]').click()
                cur = self.field_value(form, f)
                self.values[(self.page.url, form.id, f.name)] = \
                    "" if cur == "yes" else "yes"
                return self.view()
            return f"Use type to fill {f.name}.\n" + self.view()
        if kind == "form":
            return self.submit(obj.id)
        # link or button: real click, real navigation
        target = obj.target if kind == "link" else obj[1]
        self.visited.append(target)
        if self.page is not None:
            self.history.append(self.page.url)
        self.pw_page.locator(f'[data-eid="{eid}"]').click()
        self.pw_page.wait_for_load_state("load")
        final = self._sync()
        if final != target:
            self.visited.append(final)
        return self.view()

    def type_text(self, element_id: str, text: str) -> str:
        self.view()
        eid, kind_obj = self._resolve(element_id)
        if kind_obj is None or kind_obj[0] != "input":
            for fi, form in enumerate(self.page.forms, 1):
                for ii, f in enumerate(form.fields, 1):
                    if f.name == element_id:
                        eid, kind_obj = f"I{fi}_{ii}", ("input", (form, f))
        if kind_obj is None or kind_obj[0] != "input":
            return f"No input {element_id!r} on this page.\n" + self.view()
        form, f = kind_obj[1]
        loc = self.pw_page.locator(f'[data-eid="{eid}"]')
        if f.type == "select":
            loc.select_option(text)
        elif f.type == "checkbox":
            loc.set_checked(text == "yes")
        else:
            loc.fill(text)
        self.values[(self.page.url, form.id, f.name)] = text
        return self.view()

    def submit(self, form_id: str) -> str:
        self.view()
        form = next((f for f in self.page.forms if f.id == form_id), None)
        if form is None:
            kind_obj = self.elements.get(form_id)
            if kind_obj and kind_obj[0] == "form":
                form = kind_obj[1]
        if form is None:
            return f"No form {form_id!r} on this page.\n" + self.view()
        if self.page is not None:
            self.history.append(self.page.url)
        self.pw_page.locator(
            f'[data-submit-for="{form.id}"]').click()
        self.pw_page.wait_for_load_state("load")
        final = self._sync()
        self.visited.append(final)
        return self.view()

    def close(self):
        try:
            self.context.close()
        except Exception:
            pass


class PlaywrightEnv:
    """Owns the fixture server + one headless Chromium for a whole run."""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.server = None
        self.browser = None
        self._pw = None

    def __enter__(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as e:
            raise SystemExit(
                "playwright backend needs: pip install playwright && "
                "playwright install chromium") from e
        self.server = FixtureServer().start()
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(headless=self.headless)
        return self

    def __exit__(self, *exc):
        if self.browser:
            self.browser.close()
        if self._pw:
            self._pw.stop()
        if self.server:
            self.server.stop()

    def session(self) -> PlaywrightSession:
        return PlaywrightSession(self)
