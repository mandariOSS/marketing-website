"""
AVIF-Varianten der Hero-Bilder (static/images/startseite): je Bild und Breite eine ``.avif`` neben der ``.webp``.

    python scripts/hero_avif.py [--quelle hero-work-mobil=pfad/zum/bildschirmfoto.png ...]

Vorlage ist je Bild die verlustfreie Aufnahme (``--quelle``, Bildschirmfoto als PNG in der Größe der breitesten
Variante oder größer), sonst die breiteste WebP-Variante. Die Dateien im Repository sind aus den PNG-Aufnahmen
entstanden. Aufnahme wie bei Session und Work: Querformat im Fenster 1280 × 800 mit Pixeldichte 1,25 (1600 × 1000),
Hochformat 390 × 633 mit Pixeldichte 2 (780 × 1266), heller Modus. Insight zeigt seit Oktober 2026 die Übersicht
für Münster im neuen Grün (mandari.de/insight/, Kommune Münster), ohne Personen in Nahaufnahme.

Neues Bild (Eintrag mit ``folgt`` in ``PRODUKTE``, etwa mandari Voice): Mit ``--nur hero-voice --quelle
hero-voice=pfad.png`` (PNG im Querformat 16:10, mindestens 1600 × 1000) legt das Skript auch die WebP-Dateien je Breite
an (Qualität 82, wie ``scripts/bildschirme.py``); ``--nur`` lässt die übrigen Bilder unangetastet. Ohne Vorlage und ohne WebP-Dateien überspringt es das Bild; die Seiten zeigen es erst,
wenn alle Breiten als WebP und AVIF vorliegen (``bild_da`` in marketing/templatetags/baender.py).

Qualität 55 und volle Farbauflösung (4:4:4, damit Schrift in den Bildschirmen farbrein bleibt): Gegen die Vorlage
gemessen (SSIM) liegt jede AVIF-Datei mindestens so nah wie das WebP derselben Breite und ist rund ein Drittel
kleiner. Verkleinert wird wie bei den WebP-Dateien mit Lanczos. Braucht Pillow mit AVIF (ab 11.3).
"""

import argparse
import pathlib
import sys

from PIL import Image, features

WURZEL = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from marketing.templatetags.baender import BILD_ORDNER, MOBIL_BREITEN, PRODUKTE, QUER_BREITEN  # noqa: E402

ORDNER = WURZEL / "static" / BILD_ORDNER
QUALITAET = 55
QUALITAET_WEBP = 82
QUERFORMAT = 16 / 10


def varianten():
    """Name ohne Breite → Breiten, wie sie srcset und Preload verwenden (marketing/templatetags/baender.py)."""
    for key, produkt in PRODUKTE.items():
        datei = produkt["bild"]["datei"]
        yield datei, QUER_BREITEN
        if key in ("work", "insight"):
            yield f"{datei}-mobil", MOBIL_BREITEN


def webp_anlegen(name, breiten, quelle):
    """WebP-Dateien je Breite aus der PNG-Vorlage (nur Querformat 16:10, wie die übrigen Hero-Bilder)."""
    vorlage = Image.open(quelle).convert("RGB")
    if abs(vorlage.width / vorlage.height - QUERFORMAT) > 0.01 or vorlage.width < max(breiten):
        sys.exit(f"{name}: Vorlage {vorlage.size}, erwartet Querformat 16:10 ab {max(breiten)} Pixel Breite")
    for breite in breiten:
        bild = vorlage.resize((breite, round(breite / QUERFORMAT)), Image.LANCZOS)
        bild.save(ORDNER / f"{name}-{breite}.webp", quality=QUALITAET_WEBP, method=6)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--quelle", action="append", default=[], metavar="NAME=PFAD")
    parser.add_argument("--nur", action="append", default=[], metavar="NAME",
                        help="nur diese Bilder, etwa --nur hero-voice (sonst alle)")
    args = parser.parse_args()
    if not features.check("avif"):
        sys.exit("Pillow ohne AVIF – bitte Pillow ab 11.3 installieren")
    quellen = dict(q.split("=", 1) for q in args.quelle)
    for name, breiten in varianten():
        if args.nur and name not in args.nur:
            continue
        fehlen = [b for b in breiten if not (ORDNER / f"{name}-{b}.webp").exists()]
        if fehlen and name in quellen:
            webp_anlegen(name, breiten, quellen[name])
        elif fehlen:
            print(f"{name}: keine WebP-Dateien und keine Vorlage, übersprungen (--quelle {name}=pfad.png)")
            continue
        vorlage = Image.open(quellen.get(name) or ORDNER / f"{name}-{max(breiten)}.webp").convert("RGB")
        for breite in breiten:
            groesse = Image.open(ORDNER / f"{name}-{breite}.webp").size
            bild = vorlage if vorlage.size == groesse else vorlage.resize(groesse, Image.LANCZOS)
            ziel = ORDNER / f"{name}-{breite}.avif"
            bild.save(ziel, "AVIF", quality=QUALITAET, subsampling="4:4:4", speed=2)
            webp = (ORDNER / f"{name}-{breite}.webp").stat().st_size
            print(f"{ziel.name}: {ziel.stat().st_size} Bytes (WebP {webp}, {ziel.stat().st_size / webp:.0%})")


if __name__ == "__main__":
    main()
