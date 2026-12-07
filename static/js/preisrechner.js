// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Preisrechner auf /preise/ (templates/marketing/blocks/preisrechner.html, Daten aus marketing/preisrechner.py als
// JSON im Element #preisrechner-daten). Fragt, wer mandari nutzt. Verwaltungen geben die Einwohnerzahl an und
// wählen mit Ja/Nein: mandari Session, mandari Voice (Paket, Säle mit Gerät für Voice Bridge) und Work für alle Fraktionen.
// Fraktionen wählen ihre Größe (Stufe von mandari Work) und die Zahlweise.
// Ergebnis: Preis im Monat, im Jahr, einmalig und im ersten Jahr zusammen. Die Auswahl steht in der Adresse
// (?fuer=…&ew=…), damit sich ein Ergebnis teilen und von anderen Seiten aus vorbelegen lässt.
//
// Wird vor Alpine geladen (beide mit defer, base.html lädt diese Datei nur auf /preise/).
//
// WebMCP: Das Formular ist ein Werkzeug für KI-Agenten im Browser (toolname="preis_berechnen", toolautosubmit). Ruft
// ein Agent es auf, übernimmt der Rechner die Felder, rechnet und antwortet mit dem Ergebnis, wie es rechts steht,
// samt Link auf diese Auswahl (SubmitEvent.respondWith). Für Menschen hat das Formular nichts abzuschicken.

document.addEventListener("alpine:init", () => {
  const ZAHL = (betrag) =>
    new Intl.NumberFormat("de-DE", {
      style: "currency",
      currency: "EUR",
      minimumFractionDigits: Number.isInteger(betrag) ? 0 : 2,
      maximumFractionDigits: 2,
    }).format(betrag);
  const RUNDEN = (betrag) => Math.round(betrag * 100) / 100;
  const HANDY = window.matchMedia("(max-width: 1023px)");
  const WAHL = {
    fuer: ["verwaltung", "fraktion", "buerger"],
    paket: ["minutes", "komplett"],
    zahlung: ["monat", "jahr"],
  };

  window.Alpine.data("preisrechner", () => ({
    d: { klassen: [], work: { stufen: [] }, links: {}, mwst: 0.19, bridge: 0, nachlass_session: 0, probephase: 0 },
    fuer: "",
    stufe: "klein",
    ew: "",
    kreis: false,
    session: true,
    voiceAn: false,
    paket: "minutes",
    saele: 0,
    flat: false,
    zahlung: "monat",
    domain: false,
    // Preisleiste nur am Handy: Rechner im Bild, Ergebnis nicht
    handy: HANDY.matches,
    rechnerSichtbar: false,
    ergebnisSichtbar: false,

    init() {
      const quelle = document.getElementById("preisrechner-daten");
      if (quelle) this.d = JSON.parse(quelle.textContent);
      const q = new URLSearchParams(window.location.search);
      if (WAHL.fuer.includes(q.get("fuer"))) this.fuer = q.get("fuer");
      if (q.get("ew")) this.ew = this.punkte(q.get("ew"));
      this.kreis = q.get("kreis") === "1";
      // Ohne Angaben zu den Produkten: Session an, Voice aus. Mit Angaben gilt genau die Auswahl der Adresse.
      if (q.has("session") || q.has("voice") || q.has("flat")) {
        this.session = q.get("session") === "1";
        this.voiceAn = WAHL.paket.includes(q.get("voice"));
        this.flat = q.get("flat") === "1";
      }
      if (WAHL.paket.includes(q.get("voice"))) this.paket = q.get("voice");
      const saele = parseInt(q.get("saele"), 10);
      if (saele >= 0 && saele <= 20) this.saele = saele;
      if (WAHL.zahlung.includes(q.get("zahlung"))) this.zahlung = q.get("zahlung");
      if (this.d.work.stufen.some((s) => s.kuerzel === q.get("stufe"))) this.stufe = q.get("stufe");
      this.domain = q.get("domain") === "1";

      HANDY.addEventListener("change", (e) => (this.handy = e.matches));
      const formular = this.$el.querySelector("form");
      if (formular) {
        formular.addEventListener("submit", (ereignis) => {
          if (!ereignis.agentInvoked || typeof ereignis.respondWith !== "function") return;
          ereignis.preventDefault();
          ereignis.respondWith(this.agentAntwort(formular));
        });
      }
      if ("IntersectionObserver" in window) {
        new IntersectionObserver(([e]) => (this.rechnerSichtbar = e.isIntersecting)).observe(this.$el);
        new IntersectionObserver(([e]) => (this.ergebnisSichtbar = e.isIntersecting), { threshold: 0.35 }).observe(
          this.$refs.ergebnis,
        );
      }
    },

    // Auswahl in die Adresse schreiben (ohne neuen Eintrag im Verlauf)
    merken() {
      const q = new URLSearchParams();
      if (this.fuer) q.set("fuer", this.fuer);
      if (this.fuer === "verwaltung") {
        if (this.einwohner) q.set("ew", String(this.einwohner));
        if (this.kreis) q.set("kreis", "1");
        q.set("session", this.session ? "1" : "0");
        q.set("voice", this.voiceAn ? this.paket : "ohne");
        if (this.voiceAn && this.anzahlSaele) q.set("saele", String(this.anzahlSaele));
        if (this.flat) q.set("flat", "1");
      }
      if (this.fuer === "fraktion") {
        q.set("stufe", this.stufe);
        q.set("zahlung", this.zahlung);
        if (this.domain) q.set("domain", "1");
      }
      const abfrage = q.toString();
      const adresse = window.location.pathname + (abfrage ? `?${abfrage}` : "") + window.location.hash;
      window.history.replaceState(window.history.state, "", adresse);
    },

    // WebMCP: Felder des Formulars übernehmen (der Agent setzt sie ohne Eingabe-Ereignisse), rechnen, Ergebnis als Text
    async agentAntwort(formular) {
      const feld = (name) => formular.querySelector(`[name="${name}"]`);
      const gewaehlt = (name) => formular.querySelector(`input[name="${name}"]:checked`)?.value;
      const an = (name) => Boolean(feld(name)?.checked);
      if (WAHL.fuer.includes(gewaehlt("fuer"))) this.fuer = gewaehlt("fuer");
      if (feld("einwohner")) this.ew = this.punkte(feld("einwohner").value);
      this.kreis = an("kreis");
      this.session = an("session");
      this.voiceAn = an("voice");
      this.flat = an("flat");
      this.domain = an("domain");
      if (WAHL.paket.includes(gewaehlt("paket"))) this.paket = gewaehlt("paket");
      if (WAHL.zahlung.includes(gewaehlt("zahlung"))) this.zahlung = gewaehlt("zahlung");
      if (this.d.work.stufen.some((s) => s.kuerzel === gewaehlt("stufe"))) this.stufe = gewaehlt("stufe");
      const saele = parseInt(feld("saele")?.value, 10);
      this.saele = saele >= 0 && saele <= 20 ? saele : 0;
      await this.$nextTick();
      await new Promise((fertig) => setTimeout(fertig, 0));
      if (!this.fuer) return "Bitte angeben, wer mandari nutzt: verwaltung, fraktion oder buerger.";
      const text = this.$refs.ergebnis.innerText.replace(/\n{2,}/g, "\n").trim();
      return `${text}\n\nAlle Preise inklusive 19 % USt. Dieses Ergebnis im Preisrechner: ${window.location.href}`;
    },

    // Ein Tipp auf die Leiste springt zum Ergebnis mit allen Posten
    zumErgebnis() {
      const ruhig = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      this.$refs.ergebnis.scrollIntoView({ behavior: ruhig ? "auto" : "smooth", block: "start" });
      this.$refs.ergebnis.focus({ preventScroll: true });
    },

    eur: ZAHL,
    netto(brutto) {
      return RUNDEN(brutto / (1 + this.d.mwst));
    },
    // Tausenderpunkte beim Tippen: „25000“ → „25.000“
    punkte(text) {
      const ziffern = String(text).replace(/\D/g, "").slice(0, 9);
      return ziffern ? Number(ziffern).toLocaleString("de-DE") : "";
    },
    eingabe(ereignis) {
      this.ew = this.punkte(ereignis.target.value);
    },

    get einwohner() {
      return parseInt(String(this.ew).replace(/\D/g, ""), 10) || 0;
    },
    get anzahlSaele() {
      const n = parseInt(this.saele, 10);
      return Number.isFinite(n) && n > 0 ? Math.min(n, 20) : 0;
    },
    // Klasse nach Einwohnerzahl; Landkreise eine Klasse niedriger; über der größten Klasse: „individuell“
    get klasse() {
      if (!this.einwohner) return null;
      let i = this.d.klassen.findIndex((k) => this.einwohner <= k.bis);
      if (i === -1) return "individuell";
      if (this.kreis) i = Math.max(0, i - 1);
      return this.d.klassen[i];
    },
    get hatKlasse() {
      return this.klasse !== null && this.klasse !== "individuell";
    },
    get klassenText() {
      if (!this.einwohner) return "Die Preise richten sich nach der Einwohnerzahl.";
      if (this.klasse === "individuell") return "Über 500.000 Einwohner:innen: Preis nach Angebot.";
      return `Klasse ${this.klasse.kuerzel}: ${this.klasse.einwohner} Einwohner:innen${this.kreis ? ", als Landkreis eine Klasse niedriger" : ""}`;
    },
    // Preis in der Beschriftung einer Wahl: mit Klasse genau, sonst „ab“ der kleinsten Klasse
    wert(feld) {
      return this.hatKlasse ? this.klasse[feld] : this.d.klassen.length ? this.d.klassen[0][feld] : 0;
    },
    preisText(feld) {
      return `${this.hatKlasse ? "" : "ab "}${ZAHL(this.wert(feld))} im Monat`;
    },
    get flatFeld() {
      return this.session ? "flat_mit_session" : "flat_ohne_session";
    },

    // Posten (nur mit Klasse)
    get sessionMonat() {
      return this.hatKlasse && this.session ? this.klasse.session : 0;
    },
    get voiceName() {
      return this.paket === "komplett" ? "Voice Komplett" : "Voice Minutes";
    },
    get voiceMonat() {
      return this.hatKlasse && this.voiceAn ? this.klasse[this.paket] : 0;
    },
    get nachlass() {
      return this.session ? RUNDEN((this.voiceMonat * this.d.nachlass_session) / 100) : 0;
    },
    get flatMonat() {
      return this.hatKlasse && this.flat ? this.klasse[this.flatFeld] : 0;
    },
    get gewaehlt() {
      return this.session || this.voiceAn || this.flat;
    },
    get monat() {
      return RUNDEN(this.sessionMonat + this.voiceMonat - this.nachlass + this.flatMonat);
    },
    get jahr() {
      return RUNDEN(this.monat * 10);
    },
    get einrichtungSession() {
      return this.sessionMonat ? this.klasse.session_einrichtung : 0;
    },
    get einrichtungVoice() {
      return this.voiceMonat ? this.klasse[`${this.paket}_einrichtung`] : 0;
    },
    get bridge() {
      return this.voiceAn ? this.anzahlSaele * this.d.bridge : 0;
    },
    get einmalig() {
      return this.einrichtungSession + this.einrichtungVoice + this.bridge;
    },
    get einmaligAb() {
      if (!this.hatKlasse) return false;
      return (this.session && this.klasse.session_einrichtung_ab) || (this.voiceAn && this.klasse.einrichtung_ab);
    },
    get erstesJahr() {
      return RUNDEN(this.jahr + this.einmalig);
    },
    ab(betragText) {
      return (this.einmaligAb ? "ab " : "") + betragText;
    },
    get anfrage() {
      if (this.session || this.flat) return this.d.links.session;
      return this.d.links.voice;
    },

    // mandari Work: Stufe nach Größe der Fraktion. Bis zum 31.12.2026 gilt bei Buchung noch der bisherige Preis,
    // gleich für jede Größe: er ist dann der Preis im Ergebnis, der Preis der Stufe steht darunter.
    get workStufe() {
      const stufen = this.d.work.stufen;
      return stufen.find((s) => s.kuerzel === this.stufe) || stufen[0] || { name: "", monat: 0, jahr: 0 };
    },
    get workGrund() {
      return this.d.work.bisher || this.workStufe;
    },
    get workPreis() {
      return this.zahlung === "jahr" ? this.workGrund.jahr : this.workGrund.monat;
    },
    get workStufenPreis() {
      return this.zahlung === "jahr" ? this.workStufe.jahr : this.workStufe.monat;
    },
    get workBetrag() {
      if (this.zahlung === "jahr") return this.workGrund.jahr + (this.domain ? this.d.work.domain * 12 : 0);
      return RUNDEN(this.workGrund.monat + (this.domain ? this.d.work.domain : 0));
    },
    get workEinheit() {
      return this.zahlung === "jahr" ? "im Jahr" : "im Monat";
    },

    // Preisleiste am Handy
    get leisteZeigen() {
      if (!this.handy || !this.rechnerSichtbar || this.ergebnisSichtbar) return false;
      if (this.fuer === "verwaltung") return this.hatKlasse && this.gewaehlt;
      return this.fuer === "fraktion" || this.fuer === "buerger";
    },
    get leisteBetrag() {
      if (this.fuer === "fraktion") return ZAHL(this.workBetrag);
      if (this.fuer === "buerger") return ZAHL(0);
      return ZAHL(this.monat);
    },
    get leisteEinheit() {
      if (this.fuer === "fraktion") return this.workEinheit;
      if (this.fuer === "buerger") return "für immer";
      return "im Monat";
    },
    get leisteZusatz() {
      if (this.fuer === "verwaltung") return `${this.ab(ZAHL(this.erstesJahr))} im ersten Jahr`;
      if (this.fuer === "fraktion" && this.d.work.bisher) return "bei Buchung bis zum 31.12.2026";
      if (this.fuer === "fraktion") return `mandari Work, ${this.workStufe.name}`;
      return "mandari Insight, das Bürgerportal";
    },
    get leisteZiel() {
      if (this.fuer === "fraktion") return this.d.links.work;
      if (this.fuer === "buerger") return this.d.links.insight;
      return this.anfrage;
    },
    get leisteAufruf() {
      if (this.fuer === "fraktion") return "Anfragen";
      if (this.fuer === "buerger") return "Öffnen";
      return "Angebot anfragen";
    },
  }));
});
