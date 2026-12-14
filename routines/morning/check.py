#!/usr/bin/env python3
"""Check a routine's run and write it as the document the Routines page reads.

    check.py <slug> --level read|act|urgent --gist "…" [--body F]
    check.py <slug> --silent
    check.py <slug> --failed --gist "<where it stopped>"

The run is one document of the `runs` collection, id `<slug>-<date in Paris>`:
{routine, date, at, level, gist, html}, `html` being the body.

  read, act, urgent  a message: a gist (200 characters at most); a body, required for act and urgent
  silent             no gist, no body
  failed             a gist, no body; written by Morning for a routine that stopped

The body is an HTML fragment of 100 KB at most, with text: no <html>, <head> or <body>, no script
but a figure (below), no form, frame, embed, media or link tag, no on… attribute, and no URL that
loads (src, url(…), @import); only <a href="https://…"> links and internal references (#…) are allowed.
An image (a thumbnail, a capture) sits in the body itself: <img src="data:image/jpeg;base64,…" alt="…">,
PNG, JPEG, WebP or GIF, its bytes counting in the 100 KB. A video cannot play in the page (claude.ai
refuses other sites' players): its thumbnail, in a link to it.

A chart is a Vega-Lite spec (https://vega.github.io/vega-lite/) in
<script type="application/vnd.vegalite+json">…</script>: a JSON object whose data sit in the spec
(data.values), never at a URL. A diagram (boxes and arrows: loops, a flow, states, an architecture)
is Graphviz DOT source (https://graphviz.org/doc/info/lang.html), `digraph { … }` or `graph { … }`, in
<script type="text/vnd.graphviz">…</script>, laid out by dot. The page draws both in the theme's
colours, font and the message's width: a figure gives neither colour nor width.
An interactive figure (a small game, a simulator, a quiz) is an HTML fragment with its own <style>
and <script> in <template data-play data-height="420">…</template>. The page runs it in a frame of
its own, at the message's width, without network and without access to the page, and the frame's
height follows the fragment's content (data-height, 400 by default, is only its first height); it gets the theme's variables (--bg, --fg, --accent, --s1…, --f-body…), plays with a
mouse, a keyboard and a finger alike, and keeps everything it needs inside the fragment.

A run that breaks a rule is refused with what to fix, exit code 1; otherwise the document goes to
/tmp/<slug>/run.json, and its id and path are printed.
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
ROOT = Path(__file__).resolve().parent
GIST_MAX = 200
BODY_MAX = 100_000
VEGA_LITE = "application/vnd.vegalite+json"
GRAPHVIZ = "text/vnd.graphviz"
DOT_GRAPH = re.compile(r"\s*(strict\s+)?(di)?graph\b[^{]*\{", re.I)
FORBIDDEN_TAGS = {"script", "form", "iframe", "frame", "frameset", "object", "embed", "meta", "base",
                  "link", "input", "button", "textarea", "select", "audio", "video", "source", "track",
                  "portal", "applet", "html", "head", "body"}
URL_ATTRS = {"href", "src", "xlink:href", "action", "formaction", "srcset", "poster", "background",
             "data", "ping", "cite", "longdesc"}
DATA_IMAGE = re.compile(r"data:image/(png|jpeg|webp|gif);base64,[A-Za-z0-9+/=\s]+$")
CSS_URL = re.compile(r"url\(\s*['\"]?([^'\")]*)", re.I)


class Refused(Exception):
    """A run the rules refuse; its message tells the routine how to fix it."""


def _has_url(node):
    if isinstance(node, dict):
        return "url" in node or any(_has_url(v) for v in node.values())
    return isinstance(node, list) and any(_has_url(v) for v in node)


class _Fence(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.problems = []
        self.stack = []
        self.text = ""
        self.figure = None
        self.source = ""
        self.play = 0

    def _url(self, value, where, tag=None, name=None):
        value = (value or "").strip()
        if value.startswith("#"):
            return
        if tag == "img" and name == "src" and DATA_IMAGE.match(value):
            return
        # Un lien sortant s'ouvre dans un nouvel onglet, par le clic du lecteur : rien ne se charge seul.
        if tag == "a" and name == "href" and value.lower().startswith("https://"):
            return
        self.problems.append(f"{where} : « {value[:60]} » ; seuls les liens <a href=\"https://…\">, les images en "
                             f"data:image/… et les références internes (#…) sont permis")

    def handle_starttag(self, tag, attrs):
        if self.play:
            self.play += tag == "template"
            return
        if tag == "template" and "data-play" in dict(attrs):
            extra = set(dict(attrs)) - {"data-play", "data-height"}
            if extra:
                self.problems.append(f"figure interactive : attribut {', '.join(sorted(extra))} inconnu")
            self.play, self.source = 1, ""
            return
        self.stack.append(tag)
        if tag == "script" and dict(attrs).get("type") in (VEGA_LITE, GRAPHVIZ) and len(attrs) == 1:
            self.figure, self.source = dict(attrs)["type"], ""
        elif tag == "script" and dict(attrs).get("type") == "text/x-mermaid":
            self.problems.append("schéma : Mermaid n'est plus dessiné ; un schéma s'écrit en DOT "
                                 f'(<script type="{GRAPHVIZ}">digraph {{ … }}</script>)')
        elif tag in FORBIDDEN_TAGS:
            self.problems.append(f"balise <{tag}> interdite : un body montre, il ne charge ni n'exécute "
                                 f"rien, et la page fournit déjà html, head et body")
        for name, value in attrs:
            if name.startswith("on"):
                self.problems.append(f"attribut {name} interdit sur <{tag}> : pas de script")
            elif name in URL_ATTRS:
                self._url(value, f"{name} de <{tag}>", tag, name)
            elif name == "style":
                self._css(value or "", f"style de <{tag}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.stack.pop()

    def handle_endtag(self, tag):
        if self.play:
            self.play -= tag == "template"
            if not self.play and not self.source.strip():
                self.problems.append("figure interactive : le fragment est vide")
            return
        if tag == "script" and self.figure is not None:
            if self.figure == VEGA_LITE:
                self._chart(self.source)
            elif not DOT_GRAPH.match(self.source):
                self.problems.append("schéma : la source DOT commence par digraph { ou graph {")
            self.figure = None
        while self.stack:
            if self.stack.pop() == tag:
                break

    def handle_data(self, data):
        if self.play:
            self.source += data
        elif self.figure is not None:
            self.source += data
        elif self.stack and self.stack[-1] == "style":
            self._css(data, "<style>")
        else:
            self.text += data.strip()

    def _chart(self, text):
        try:
            spec = json.loads(text)
        except ValueError as e:
            self.problems.append(f"graphe : JSON invalide ({e})")
            return
        if not isinstance(spec, dict):
            self.problems.append("graphe : une spec Vega-Lite est un objet JSON")
        elif _has_url(spec):
            self.problems.append("graphe : ses données vont dans la spec (data.values), jamais à une URL")

    def _css(self, css, where):
        if "@import" in css.lower():
            self.problems.append(f"@import interdit dans {where}")
        for match in CSS_URL.finditer(css):
            self._url(match.group(1), f"url() dans {where}")


def check_body(html):
    problems = []
    size = len(html.encode())
    if size > BODY_MAX:
        problems.append(f"{size} octets, plus que {BODY_MAX} : resserre-le (moins de lignes, des "
                        f"chiffres agrégés)")
    fence = _Fence()
    fence.feed(html)
    fence.close()
    problems += fence.problems
    if not fence.text:
        problems.append("aucun texte : un body dit quelque chose au lecteur")
    if problems:
        raise Refused("body refusé :\n- " + "\n- ".join(dict.fromkeys(problems)))


def run(slug, now, level, gist=None, body=None, root=ROOT):
    if not re.fullmatch(r"[a-z0-9-]+", slug or "") or not (root / slug / "PROMPT.md").is_file():
        raise Refused(f"slug {slug!r} : aucune routine de ce nom dans routines/morning/")
    gist = " ".join((gist or "").split()) or None
    body = (body or "").strip() or None
    if level == "silent":
        if gist or body:
            raise Refused("--silent : ni gist ni body, un silence ne dit rien")
    elif level == "failed":
        if not gist or body:
            raise Refused("--failed : un gist qui dit où la routine s'est arrêtée, sans body")
    else:
        if not gist:
            raise Refused("--gist est requis : ce que le lecteur doit savoir s'il ne lit que ça")
        if level in ("act", "urgent") and not body:
            raise Refused(f"--level {level} : ton body dit au lecteur ce qu'il doit faire (--body)")
    if gist and len(gist) > GIST_MAX:
        raise Refused(f"--gist : {GIST_MAX} caractères au plus ({len(gist)}) ; la suite va dans le body")
    if body:
        check_body(body)
    date = now.astimezone(PARIS).date().isoformat()
    doc = {"routine": slug, "date": date, "at": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "level": level, "gist": gist, "html": body}
    return f"{slug}-{date}", doc


def main(argv=None):
    parser = argparse.ArgumentParser(prog="check.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("slug")
    kind = parser.add_mutually_exclusive_group(required=True)
    kind.add_argument("--level", choices=["read", "act", "urgent"])
    kind.add_argument("--silent", action="store_true")
    kind.add_argument("--failed", action="store_true")
    parser.add_argument("--gist")
    parser.add_argument("--body", type=Path, help="le fichier HTML du body")
    args = parser.parse_args(argv)
    level = "silent" if args.silent else "failed" if args.failed else args.level
    try:
        body = args.body.read_text() if args.body else None
        doc_id, doc = run(args.slug, datetime.now(timezone.utc), level, args.gist, body)
    except (Refused, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    out = Path("/tmp") / args.slug / "run.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False))
    print(f"{doc_id} {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
