// SPDX-License-Identifier: AGPL-3.0-or-later
//
// WebMCP-Werkzeuge der Website für KI-Agenten im Browser (imperativ über document.modelContext, Chrome mit
// Origin-Trial; den Token schickt marketing/agenten.py als Kopfzeile). Lädt static/js/kopfzeile.js nur in Browsern,
// die WebMCP kennen. Beide Werkzeuge lesen nur: Sie holen die Übersicht /llms.txt und Seiten der Website als
// Markdown (Accept: text/markdown, marketing/agenten.py).
//
// Die Formulare sind eigene, deklarative Werkzeuge (toolname): preis_berechnen auf /preise/, erstgespraech_anfragen
// und nachricht_senden auf /kontakt/. Die Ratsinformationen der Kommunen liefert das Bürgerportal unter /insight/ mit
// eigenen Werkzeugen und einem MCP-Server.

(() => {
  const kontext = document.modelContext || navigator.modelContext;
  if (!kontext || typeof kontext.registerTool !== "function") return;

  // Pfade, die nicht diese Website ausliefert (Anwendung, Schnittstellen) oder die keine Seiten sind
  const FREMD = /^\/(insight|work|api|oparl|cms-admin|django-admin|documents|static|media)(\/|$)/;

  const holen = async (pfad, signal) => {
    const antwort = await fetch(pfad, {
      headers: { Accept: "text/markdown, text/plain;q=0.9" },
      credentials: "omit",
      signal,
    });
    if (!antwort.ok) return `Die Seite ${pfad} gibt es nicht (HTTP ${antwort.status}). Die Seiten nennt mandari_ueberblick.`;
    return antwort.text();
  };

  const werkzeuge = [
    {
      name: "mandari_ueberblick",
      description:
        "Überblick über mandari, die offene Software für Ratsinformation, Sitzungsdienst, Fraktionsarbeit und Bürgerportal: " +
        "Produkte und ihr Stand, Schnittstellen (OParl, MCP-Server), Hinweise zum Zitieren und alle Seiten dieser Website mit " +
        "Kurzbeschreibung. Zuerst nutzen bei Fragen zu mandari selbst.",
      inputSchema: { type: "object", properties: {} },
      annotations: { readOnlyHint: true },
      execute: (_eingabe, optionen) => holen("/llms.txt", optionen && optionen.signal),
    },
    {
      name: "seite_lesen",
      description:
        "Liest eine Seite von mandari.de als Markdown, etwa /preise/, /fraktionen/, /kommunen/, /roadmap/ oder /releases/. " +
        "Die Pfade aller Seiten nennt mandari_ueberblick.",
      inputSchema: {
        type: "object",
        properties: {
          pfad: { type: "string", description: "Pfad der Seite auf mandari.de, beginnt mit /, etwa /preise/" },
        },
        required: ["pfad"],
      },
      annotations: { readOnlyHint: true },
      execute: (eingabe, optionen) => {
        const ziel = new URL(String((eingabe && eingabe.pfad) || "/"), window.location.origin);
        // Ein Pfad wie „/.//andere.example/“ wird zu „//andere.example/“: als Adresse ein anderer Server
        if (ziel.origin !== window.location.origin || ziel.pathname.startsWith("//")) {
          return "Nur Seiten von mandari.de. Die Pfade nennt mandari_ueberblick.";
        }
        if (FREMD.test(ziel.pathname)) {
          return "Das ist keine Seite der Website. Ratsinformationen der Kommunen stehen im Bürgerportal unter /insight/.";
        }
        ziel.search = "";
        ziel.hash = "";
        // Die geprüfte, vollständige Adresse holen, nicht den Pfad allein
        return holen(ziel.href, optionen && optionen.signal);
      },
    },
  ];

  for (const werkzeug of werkzeuge) {
    try {
      // Ab Chrome 151 ein Promise; ein Fehler (etwa schon angemeldet) soll die Seite nicht stören
      Promise.resolve(kontext.registerTool(werkzeug)).catch(() => {});
    } catch (fehler) {
      // ältere Fassung der Schnittstelle oder Werkzeug schon angemeldet
    }
  }
})();
