// SPDX-License-Identifier: AGPL-3.0-or-later
//
// Kontaktformulare (templates/marketing/kontakt.html). Wird vor Alpine geladen (base.html, Block skripte_vor_alpine).
//
// * kontaktWahl – Umschalter „Termin | Nachricht“: wählt nach dem Anker (#termin, #nachricht) und scrollt dann zum
//   Umschalter, sobald die Seite vollständig steht (Ereignis stile:fertig des Ladeskripts in stile.py).
// * Spamschutz: Altcha (static/vendor/altcha) lädt erst, wenn jemand ein Formular betritt, nicht schon mit der
//   Seite. Das spart beim Aufruf von /kontakt/ rund 24 KB und die Zeit, in der der Browser das Modul übersetzt und
//   startet (Lighthouse: Total Blocking Time). Wie bisher (auto="onfocus") beginnt die Prüfung beim ersten Feld: Für
//   das Feld, das den Fokus schon hat, holt verify() sie nach, danach übernimmt das Widget selbst.
// * WebMCP: Beide Formulare sind Werkzeuge für KI-Agenten im Browser (toolname), ohne toolautosubmit: Der Agent
//   füllt aus, absenden muss die Person. Danach leert das Skript den Honigtopf (ein Agent hielte das Feld „Website“
//   für eine Angabe, der Server verwürfe die Anfrage), setzt die Einwilligung zurück (sie gibt die Person selbst,
//   nicht der Agent) und startet den Spamschutz (ohne Fokus im Formular startete er sonst nicht).

document.addEventListener("alpine:init", () => {
  const ANKER = () => location.hash === "#nachricht" || location.hash.startsWith("#termin");

  window.Alpine.data("kontaktWahl", (start) => ({
    ansicht: start,

    init() {
      this.wahl();
      if (ANKER()) {
        const zeigen = () => this.$refs.umschalter.scrollIntoView();
        if (document.documentElement.classList.contains("vorab")) {
          document.addEventListener("stile:fertig", zeigen, { once: true });
        } else {
          this.$nextTick(zeigen);
        }
      }
      window.addEventListener("hashchange", () => {
        this.wahl();
        this.$nextTick(() => this.$refs.umschalter.scrollIntoView());
      });
      // Ein KI-Agent hat ein Formular übernommen (unten): dessen Reiter zeigen, damit die Person es prüft
      window.addEventListener("kontakt:zeigen", (ereignis) => {
        this.ansicht = ereignis.detail;
      });
    },

    wahl() {
      if (location.hash === "#nachricht") this.ansicht = "nachricht";
      else if (location.hash.startsWith("#termin")) this.ansicht = "termin";
    },

    // Pfeiltasten im Umschalter: vom Reiter mit dem Fokus zum anderen, der Fokus folgt
    wechseln() {
      this.ansicht = document.activeElement === this.$refs.tabTermin ? "nachricht" : "termin";
      (this.ansicht === "termin" ? this.$refs.tabTermin : this.$refs.tabNachricht).focus();
    },
  }));
});

(() => {
  const quelle = document.currentScript.dataset.altcha;
  let geladen = false;

  const spamschutz = (form) => {
    const widget = form && form.querySelector("altcha-widget");
    if (!widget) return;
    if (!geladen) {
      geladen = true;
      const skript = document.createElement("script");
      skript.type = "module";
      skript.src = quelle;
      document.head.append(skript);
    }
    // Das Widget stellt verify() erst kurz nach seiner Definition bereit.
    const pruefen = (versuche) => {
      if (typeof widget.verify !== "function") {
        if (versuche > 0) setTimeout(() => pruefen(versuche - 1), 25);
        return;
      }
      if (widget.getState() === "unverified") widget.verify();
    };
    customElements.whenDefined("altcha-widget").then(() => pruefen(80));
  };

  document.addEventListener("focusin", (event) => spamschutz(event.target.closest && event.target.closest("form")));

  const kontext = document.modelContext || navigator.modelContext;
  if (!kontext) return;
  const uebernommen = (ereignis) => {
    const form = [...document.querySelectorAll("form[toolname]")].find(
      (f) => f.getAttribute("toolname") === ereignis.toolName,
    );
    if (!form) return;
    const topf = form.querySelector('input[name="website"]');
    if (topf) topf.value = "";
    const einwilligung = form.querySelector('input[name="datenschutz"]');
    if (einwilligung) einwilligung.checked = false;
    window.dispatchEvent(
      new CustomEvent("kontakt:zeigen", { detail: form.closest("#nachricht") ? "nachricht" : "termin" }),
    );
    spamschutz(form);
  };
  // Chrome meldet toolactivated je nach Fassung am Model Context (ab 156) oder am Fenster (davor); der Ablauf oben
  // verträgt es, zweimal zu laufen.
  window.addEventListener("toolactivated", uebernommen);
  if (typeof kontext.addEventListener === "function") kontext.addEventListener("toolactivated", uebernommen);
})();
