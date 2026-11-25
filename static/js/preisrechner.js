// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Preisrechner auf /preise/ (templates/marketing/blocks/preisrechner.html, Daten aus marketing/preisrechner.py als
// JSON im Element #preisrechner-daten). Fragt, wer mandari nutzt, bei Verwaltungen Einwohnerzahl und Produkte, und
// zeigt den Preis im Monat, im Jahr und einmalig. Die Auswahl steht in der Adresse (?fuer=…&ew=…), damit sich ein
// Ergebnis teilen und von anderen Seiten aus vorbelegen lässt.
//
// Wird vor Alpine geladen (beide mit defer, base.html lädt diese Datei nur auf /preise/).

document.addEventListener("alpine:init", () => {
  const ZAHL = (betrag) =>
    new Intl.NumberFormat("de-DE", {
      style: "currency",
      currency: "EUR",
      minimumFractionDigits: Number.isInteger(betrag) ? 0 : 2,
      maximumFractionDigits: 2,
    }).format(betrag);
  const RUNDEN = (betrag) => Math.round(betrag * 100) / 100;
  const WAHL = {
    fuer: ["verwaltung", "fraktion", "buerger"],
    voice: ["ohne", "minutes", "komplett"],
    zahlung: ["monat", "jahr"],
  };

  window.Alpine.data("preisrechner", () => ({
    d: { klassen: [], work: {}, links: {}, mwst: 0.19, bridge: 0, nachlass_session: 0, probephase: 0 },
    fuer: "",
    ew: "",
    kreis: false,
    session: false,
    voice: "minutes",
    saele: 0,
    zahlung: "monat",
    domain: false,
    // Preisleiste am Handy: Rechner im Bild, Ergebnis nicht
    rechnerSichtbar: false,
    ergebnisSichtbar: false,

    init() {
      const quelle = document.getElementById("preisrechner-daten");
      if (quelle) this.d = JSON.parse(quelle.textContent);
      const q = new URLSearchParams(window.location.search);
      if (WAHL.fuer.includes(q.get("fuer"))) this.fuer = q.get("fuer");
      if (q.get("ew")) this.ew = this.punkte(q.get("ew"));
      this.kreis = q.get("kreis") === "1";
      this.session = q.get("session") === "1";
      if (WAHL.voice.includes(q.get("voice"))) this.voice = q.get("voice");
      const saele = parseInt(q.get("saele"), 10);
      if (saele >= 0 && saele <= 20) this.saele = saele;
      if (WAHL.zahlung.includes(q.get("zahlung"))) this.zahlung = q.get("zahlung");
      this.domain = q.get("domain") === "1";
      if ("IntersectionObserver" in window) {
        new IntersectionObserver(([e]) => (this.rechnerSichtbar = e.isIntersecting)).observe(this.$el);
        new IntersectionObserver(([e]) => (this.ergebnisSichtbar = e.isIntersecting), { threshold: 0.35 }).observe(
          this.$refs.ergebnis,
        );
      }
    },

    // Ein Tipp auf die Leiste springt zum Ergebnis mit allen Posten
    zumErgebnis() {
      const ruhig = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      this.$refs.ergebnis.scrollIntoView({ behavior: ruhig ? "auto" : "smooth", block: "start" });
      this.$refs.ergebnis.focus({ preventScroll: true });
    },

    // Auswahl in die Adresse schreiben (ohne neuen Eintrag im Verlauf)
    merken() {
      const q = new URLSearchParams();
      if (this.fuer) q.set("fuer", this.fuer);
      if (this.fuer === "verwaltung") {
        if (this.einwohner) q.set("ew", String(this.einwohner));
        if (this.kreis) q.set("kreis", "1");
        q.set("voice", this.voice);
        if (this.voice !== "ohne" && this.anzahlSaele) q.set("saele", String(this.anzahlSaele));
        if (this.session) q.set("session", "1");
      }
      if (this.fuer === "fraktion") {
        q.set("zahlung", this.zahlung);
        if (this.domain) q.set("domain", "1");
      }
      const abfrage = q.toString();
      const adresse = window.location.pathname + (abfrage ? `?${abfrage}` : "") + window.location.hash;
      window.history.replaceState(window.history.state, "", adresse);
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
    preisFuer(paket) {
      return this.hatKlasse ? this.klasse[paket] : this.d.klassen.length ? this.d.klassen[0][paket] : 0;
    },
    paketPreis(paket) {
      const betrag = this.preisFuer(paket);
      return `${this.hatKlasse ? "" : "ab "}${ZAHL(betrag)} im Monat`;
    },

    get mitVoice() {
      return this.voice !== "ohne";
    },
    get voiceName() {
      return this.voice === "komplett" ? "Voice Komplett" : "Voice Minutes";
    },
    get voiceMonat() {
      return this.hatKlasse && this.mitVoice ? this.klasse[this.voice] : 0;
    },
    get nachlass() {
      return this.session ? RUNDEN((this.voiceMonat * this.d.nachlass_session) / 100) : 0;
    },
    get monat() {
      return RUNDEN(this.voiceMonat - this.nachlass);
    },
    get jahr() {
      return RUNDEN(this.monat * 10);
    },
    get einrichtung() {
      return this.hatKlasse && this.mitVoice ? this.klasse[`${this.voice}_einrichtung`] : 0;
    },
    get bridge() {
      return this.mitVoice ? this.anzahlSaele * this.d.bridge : 0;
    },
    get einmalig() {
      return this.einrichtung + this.bridge;
    },
    get einmaligAb() {
      return this.hatKlasse && this.klasse.einrichtung_ab;
    },
    get anfrage() {
      if (this.session) return this.d.links.session;
      return this.d.links.voice;
    },
    // Laufende Kosten im ersten Jahr plus Einrichtung und Geräte
    get erstesJahr() {
      return RUNDEN(this.jahr + this.einmalig);
    },

    // Preisleiste am Handy
    get leisteZeigen() {
      if (!this.rechnerSichtbar || this.ergebnisSichtbar) return false;
      if (this.fuer === "verwaltung") return this.hatKlasse && (this.mitVoice || this.session);
      return this.fuer === "fraktion" || this.fuer === "buerger";
    },
    get leisteBetrag() {
      if (this.fuer === "fraktion") return ZAHL(this.workBetrag);
      if (this.fuer === "buerger") return ZAHL(0);
      return this.mitVoice ? ZAHL(this.monat) : "nach Angebot";
    },
    get leisteEinheit() {
      if (this.fuer === "fraktion") return this.workEinheit;
      if (this.fuer === "buerger") return "für immer";
      return this.mitVoice ? "im Monat" : "";
    },
    get leisteZusatz() {
      if (this.fuer === "verwaltung" && this.mitVoice) {
        const ab = this.einmaligAb ? "ab " : "";
        return `${ab}${ZAHL(this.erstesJahr)} im ersten Jahr`;
      }
      if (this.fuer === "verwaltung") return "mandari Session";
      if (this.fuer === "fraktion") return "mandari Work";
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

    // mandari Work
    get workBetrag() {
      if (this.zahlung === "jahr") return this.d.work.jahr + (this.domain ? this.d.work.domain * 12 : 0);
      return RUNDEN(this.d.work.monat + (this.domain ? this.d.work.domain : 0));
    },
    get workEinheit() {
      return this.zahlung === "jahr" ? "im Jahr" : "im Monat";
    },
  }));
});
