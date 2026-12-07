"""
HTML einer Seite als Markdown für Sprachmodelle und KI-Agenten (``marketing/agenten.py``).

Umgewandelt wird nur der Inhalt in ``<main>``: Kopf- und Fußzeile, Navigation, Formulare, Skripte, Grafiken und
alles, was ohne JavaScript verborgen bleibt (``x-cloak``, ``hidden``, ``aria-hidden="true"``), fallen weg.
Überschriften, Absätze, Listen, Tabellen, Definitionslisten, Zitate, Code und Links bleiben erhalten (Knöpfe
außerhalb von Formularen als fetter Absatz: Sie tragen die Fragen der Akkordeons); Links werden
absolut, damit sie außerhalb der Seite funktionieren. Bilder erscheinen nur mit Alternativtext (schmückende Bilder
haben keinen).

Bewusst ohne Fremdbibliothek: ``html.parser`` aus der Standardbibliothek baut einen kleinen Baum, der Rest sind
Regeln für die Elemente, die die Vorlagen der Website verwenden.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urljoin

LEER = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
#: Elemente, deren Inhalt nicht in das Markdown gehört
WEGLASSEN = {
    "script", "style", "noscript", "template", "svg", "math", "canvas", "iframe", "object", "video", "audio",
    "form", "select", "textarea", "input", "label", "nav", "dialog", "altcha-widget", "picture",
}
BLOCK = {
    "p", "div", "section", "article", "aside", "header", "footer", "main", "figure", "figcaption", "address",
    "details", "summary", "fieldset", "center", "hgroup",
}
UEBERSCHRIFT = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}


class _Knoten:
    __slots__ = ("tag", "attrs", "kinder", "eltern")

    def __init__(self, tag: str, attrs: dict, eltern: _Knoten | None):
        self.tag = tag
        self.attrs = attrs
        self.kinder: list[_Knoten | str] = []
        self.eltern = eltern


class _Baum(HTMLParser):
    """Baut einen Baum aus dem HTML; fehlende End-Tags schließt er wie ein Browser an der nächsten Ebene."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.wurzel = _Knoten("#wurzel", {}, None)
        self.aktuell = self.wurzel

    def handle_starttag(self, tag, attrs):
        knoten = _Knoten(tag, {k: (v if v is not None else "") for k, v in attrs}, self.aktuell)
        self.aktuell.kinder.append(knoten)
        if tag not in LEER:
            self.aktuell = knoten

    def handle_startendtag(self, tag, attrs):
        self.aktuell.kinder.append(_Knoten(tag, {k: (v if v is not None else "") for k, v in attrs}, self.aktuell))

    def handle_endtag(self, tag):
        knoten = self.aktuell
        while knoten is not None and knoten.tag != tag:
            knoten = knoten.eltern
        if knoten is not None and knoten.eltern is not None:
            self.aktuell = knoten.eltern

    def handle_data(self, data):
        self.aktuell.kinder.append(data)


def _finden(knoten: _Knoten, tag: str) -> _Knoten | None:
    for kind in knoten.kinder:
        if isinstance(kind, _Knoten):
            if kind.tag == tag:
                return kind
            gefunden = _finden(kind, tag)
            if gefunden is not None:
                return gefunden
    return None


def _verborgen(knoten: _Knoten) -> bool:
    a = knoten.attrs
    if "hidden" in a or "x-cloak" in a or a.get("aria-hidden") == "true" or a.get("role") == "tablist":
        return True
    klassen = a.get("class", "").split()
    return "hidden" in klassen and not any(k.endswith(":block") or k.endswith(":inline") for k in klassen)


def _escape(text: str) -> str:
    """Zeichen maskieren, die Markdown im Text umdeuten würde (sparsam: nur ``*``, ``_``, Backtick, Backslash)."""
    return re.sub(r"([*_`\\])", r"\\\1", text)


class _Schreiber:
    def __init__(self, basis: str):
        self.basis = basis

    # ── Inline ────────────────────────────────────────────────────────────────────────────────────────────────
    def inline(self, knoten: _Knoten | str) -> str:
        if isinstance(knoten, str):
            return _escape(re.sub(r"\s+", " ", knoten))
        if knoten.tag in WEGLASSEN or _verborgen(knoten):
            return ""
        tag = knoten.tag
        if tag == "br":
            return "\n"
        if tag == "img":
            alt = " ".join(knoten.attrs.get("alt", "").split())
            quelle = knoten.attrs.get("src", "")
            return f"![{alt}]({urljoin(self.basis, quelle)})" if alt and quelle else ""
        innen = self.kinder_inline(knoten)
        if tag in ("strong", "b"):
            return f"**{innen.strip()}**" if innen.strip() else ""
        if tag in ("em", "i", "cite"):
            return f"*{innen.strip()}*" if innen.strip() else ""
        if tag == "code":
            text = "".join(_rohtext(k) for k in knoten.kinder)
            return f"`{text}`" if text else ""
        if tag == "a":
            text = " ".join(innen.split())
            ziel = knoten.attrs.get("href", "")
            if not text:
                return ""
            if not ziel or ziel.startswith(("#", "javascript:")):
                return text
            return f"[{text}]({urljoin(self.basis, ziel)})"
        if tag in BLOCK or tag in UEBERSCHRIFT or tag in ("ul", "ol", "li", "table", "dl", "dt", "dd", "pre"):
            # Block in einem Inline-Kontext (z. B. <div> in <a>): als Text mit Leerzeichen
            return f" {innen} "
        return innen

    def kinder_inline(self, knoten: _Knoten) -> str:
        """Kinder als Text. Zwei Elemente direkt nebeneinander (``<span>A</span><span>B</span>``) stehen in den Vorlagen
        meist untereinander (Klasse ``block``); im Text trennt sie deshalb ein Leerzeichen."""
        teile: list[str] = []
        vorher_element = False
        for kind in knoten.kinder:
            text = self.inline(kind)
            ist_element = isinstance(kind, _Knoten)
            if ist_element and vorher_element and text and teile and teile[-1] and not teile[-1][-1].isspace():
                if not text[0].isspace():
                    teile.append(" ")
            if text or not ist_element:
                vorher_element = ist_element
            teile.append(text)
        return "".join(teile)

    def zeile(self, knoten: _Knoten) -> str:
        """Inhalt eines Blocks als eine Zeile (Zeilenumbrüche aus <br> bleiben)."""
        text = self.kinder_inline(knoten)
        zeilen = [" ".join(z.split()) for z in text.split("\n")]
        return "  \n".join(z for z in zeilen if z)

    # ── Blöcke ────────────────────────────────────────────────────────────────────────────────────────────────
    def bloecke(self, knoten: _Knoten, tiefe: int = 0) -> list[str]:
        """Markdown-Blöcke (Absätze, Listen, Tabellen …) aus den Kindern eines Knotens."""
        ergebnis: list[str] = []
        lauf: list[_Knoten | str] = []  # Inline-Inhalt zwischen Blöcken

        def lauf_abschliessen():
            if lauf:
                tmp = _Knoten("p", {}, None)
                tmp.kinder = list(lauf)
                text = self.zeile(tmp)
                if text:
                    ergebnis.append(text)
                lauf.clear()

        for kind in knoten.kinder:
            if isinstance(kind, str) or not self._ist_block(kind):
                lauf.append(kind)
                continue
            lauf_abschliessen()
            ergebnis.extend(self.block(kind, tiefe))
        lauf_abschliessen()
        return ergebnis

    @staticmethod
    def _ist_block(knoten: _Knoten) -> bool:
        return (
            knoten.tag in BLOCK
            or knoten.tag in UEBERSCHRIFT
            or knoten.tag in ("ul", "ol", "table", "dl", "pre", "blockquote", "hr", "li", "dt", "dd", "button")
            or knoten.tag in WEGLASSEN
        )

    def block(self, knoten: _Knoten, tiefe: int = 0) -> list[str]:
        if knoten.tag in WEGLASSEN or _verborgen(knoten):
            return []
        tag = knoten.tag
        if tag in UEBERSCHRIFT:
            text = self.zeile(knoten).replace("  \n", " ")
            return [f"{'#' * UEBERSCHRIFT[tag]} {text}"] if text else []
        if tag == "hr":
            return ["---"]
        if tag == "pre":
            text = "".join(_rohtext(k) for k in knoten.kinder).strip("\n")
            return [f"```\n{text}\n```"] if text else []
        if tag == "blockquote":
            innen = self.bloecke(knoten, tiefe)
            return ["\n".join("> " + z if z else ">" for z in "\n\n".join(innen).split("\n"))] if innen else []
        if tag in ("ul", "ol"):
            return self.liste(knoten, tiefe)
        if tag == "table":
            tabelle = self.tabelle(knoten)
            return [tabelle] if tabelle else []
        if tag == "dl":
            return self.definitionen(knoten)
        if tag in ("summary", "button"):
            text = self.zeile(knoten).replace("  \n", " ").strip("* ")
            return [f"**{text}**"] if text else []
        return self.bloecke(knoten, tiefe)

    def liste(self, knoten: _Knoten, tiefe: int) -> list[str]:
        zeilen = []
        nummer = 1
        for kind in knoten.kinder:
            if not isinstance(kind, _Knoten) or kind.tag != "li" or _verborgen(kind):
                continue
            marke = f"{nummer}." if knoten.tag == "ol" else "-"
            nummer += 1
            einzug = "  " * tiefe
            # Folgeblöcke eines Eintrags stehen unter seinem Text (CommonMark: Einzug um Marke und Leerzeichen)
            weiter = einzug + " " * (len(marke) + 1)
            innen = self.bloecke(kind, tiefe + 1)
            if not innen:
                continue
            erste, *rest = innen
            zeilen.append(f"{einzug}{marke} {erste}")
            for teil in rest:
                if teil.startswith("  " * (tiefe + 1)) and teil.lstrip()[:1] in ("-", *"0123456789"):
                    zeilen.append(teil)  # verschachtelte Liste, schon eingerückt
                else:
                    zeilen.append("\n".join(f"{weiter}{z}" if z else "" for z in teil.split("\n")))
        return ["\n".join(zeilen)] if zeilen else []

    def definitionen(self, knoten: _Knoten) -> list[str]:
        zeilen = []

        def sammeln(eltern: _Knoten):
            for kind in eltern.kinder:
                if not isinstance(kind, _Knoten) or _verborgen(kind):
                    continue
                if kind.tag == "dt":
                    # Begriff fett; ein Zusatz in eigenem Element dahinter (Hinweis unter dem Begriff) normal
                    teile = [t for t in (" ".join(self.inline(k).split()) for k in kind.kinder) if t]
                    if teile:
                        begriff, zusatz = teile[0].strip("* "), " ".join(teile[1:])
                        zeilen.append(f"- **{begriff}**" + (f" {zusatz}" if zusatz else ""))
                elif kind.tag == "dd":
                    text = " ".join(self.bloecke(kind))
                    if text:
                        zeilen.append(f"  {text}" if zeilen else text)
                elif kind.tag == "div":  # <dl><div><dt/><dd/></div></dl>
                    sammeln(kind)

        sammeln(knoten)
        return ["\n".join(zeilen)] if zeilen else []

    def tabelle(self, knoten: _Knoten) -> str:
        reihen: list[tuple[list[str], bool]] = []

        def sammeln(eltern: _Knoten):
            for kind in eltern.kinder:
                if not isinstance(kind, _Knoten) or _verborgen(kind):
                    continue
                if kind.tag == "tr":
                    zellen = [c for c in kind.kinder if isinstance(c, _Knoten) and c.tag in ("td", "th")]
                    texte = [" ".join(" ".join(self.bloecke(c)).split()).replace("|", r"\|") for c in zellen]
                    kopf = bool(zellen) and all(c.tag == "th" for c in zellen)
                    if texte:
                        reihen.append((texte, kopf))
                elif kind.tag in ("thead", "tbody", "tfoot"):
                    sammeln(kind)

        sammeln(knoten)
        if not reihen:
            return ""
        breite = max(len(r) for r, _ in reihen)
        if reihen[0][1]:
            kopf, rest = reihen[0][0], [r for r, _ in reihen[1:]]
        else:
            kopf, rest = [""] * breite, [r for r, _ in reihen]
        kopf = kopf + [""] * (breite - len(kopf))
        zeilen = ["| " + " | ".join(kopf) + " |", "|" + "---|" * breite]
        zeilen += ["| " + " | ".join(r + [""] * (breite - len(r))) + " |" for r in rest]
        titel = _finden(knoten, "caption")
        if titel is not None:
            text = " ".join("".join(_rohtext(k) for k in titel.kinder).split())
            if text:
                zeilen.insert(0, f"*{text}*\n")
        return "\n".join(zeilen)


def _rohtext(knoten: _Knoten | str) -> str:
    if isinstance(knoten, str):
        return knoten
    if knoten.tag in ("script", "style", "template"):
        return ""
    return "".join(_rohtext(k) for k in knoten.kinder)


def _meta(baum: _Knoten) -> dict[str, str]:
    """Titel, Beschreibung und kanonische Adresse aus dem Kopf der Seite."""
    angaben = {"title": "", "description": "", "url": ""}
    kopf = _finden(baum, "head")
    if kopf is None:
        return angaben
    titel = _finden(kopf, "title")
    if titel is not None:
        angaben["title"] = " ".join(_rohtext(titel).split())
    stapel = list(kopf.kinder)
    while stapel:
        kind = stapel.pop()
        if not isinstance(kind, _Knoten):
            continue
        stapel.extend(kind.kinder)
        if kind.tag == "meta" and kind.attrs.get("name") == "description":
            angaben["description"] = " ".join(kind.attrs.get("content", "").split())
        elif kind.tag == "link" and kind.attrs.get("rel") == "canonical":
            angaben["url"] = kind.attrs.get("href", "")
    return angaben


def _yaml(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def html_zu_markdown(html: str, basis: str) -> str:
    """Markdown aus einer ganzen HTML-Seite: Kopf als YAML-Vorspann (title, description, url), dann ``<main>``."""
    parser = _Baum()
    parser.feed(html)
    parser.close()
    baum = parser.wurzel
    angaben = _meta(baum)
    haupt = _finden(baum, "main") or _finden(baum, "body") or baum
    bloecke = _Schreiber(angaben["url"] or basis).bloecke(haupt)
    vorspann = ["---"] + [f"{k}: {_yaml(v)}" for k, v in angaben.items() if v] + ["---"]
    text = "\n".join(vorspann) + "\n\n" + "\n\n".join(bloecke)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
