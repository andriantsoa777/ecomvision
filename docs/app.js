const $ = (s) => document.querySelector(s);
const fr = (x, d = 0) => Number(x).toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const money = (x) => (x >= 1e6 ? fr(x / 1e6, x >= 1e7 ? 1 : 2) + " M R$" : x >= 1e3 ? fr(x / 1e3, 0) + " k R$" : fr(x, 0) + " R$");

const CAT = {
  health_beauty: "Beauté & santé", watches_gifts: "Montres & cadeaux", bed_bath_table: "Linge de maison",
  sports_leisure: "Sport & loisirs", computers_accessories: "Accessoires info", furniture_decor: "Meubles & déco",
  housewares: "Maison", cool_stuff: "Gadgets", auto: "Auto", garden_tools: "Jardin", toys: "Jouets", baby: "Bébé",
  perfumery: "Parfumerie", telephony: "Téléphonie", office_furniture: "Meubles de bureau", stationery: "Papeterie",
  unknown: "Non renseignée", computers: "Ordinateurs", pet_shop: "Animalerie", small_appliances: "Petit électroménager",
};
const PAY = { credit_card: "Carte de crédit", boleto: "Boleto (bon de paiement)", voucher: "Bon d'achat", debit_card: "Carte de débit" };
const SEG = {
  VIP: ["VIP", "#0e9f8e"], Fideles: ["Fidèles", "#2bb673"], Nouveaux: ["Nouveaux", "#3d8bfd"], Prometteurs: ["Prometteurs", "#8a6cff"],
  Standards: ["Standards", "#9aa5a3"], "A risque": ["À risque", "#ff8a3d"], Perdus: ["Perdus", "#e5484d"],
};
const ACTION_FR = {
  VIP: "Récompense, accès prioritaire, offre premium.", Fideles: "Bundles ou offres pour augmenter le panier moyen.",
  Nouveaux: "Séquence de bienvenue et incitation au second achat.", Prometteurs: "Offre découverte et recommandation personnalisée.",
  Standards: "Animation marketing standard, suivi de l'évolution RFM.", "A risque": "Campagne de réactivation personnalisée.",
  Perdus: "Dernière offre ou exclusion des campagnes coûteuses.",
};

function bars(el, rows, { max, fmt, sub, color } = {}) {
  max = max ?? Math.max(...rows.map((r) => r.v));
  el.innerHTML = `<div class="bars">${rows.map((r) => `
    <div class="bar"><span class="lab" title="${r.k}">${r.k}${sub ? `<small>${sub(r)}</small>` : ""}</span>
      <div class="track"><div class="fill" data-w="${(100 * r.v) / max}" ${color ? `style="background:${color(r)}"` : ""}></div></div>
      <span class="val">${fmt(r.v)}</span></div>`).join("")}</div>`;
  requestAnimationFrame(() => el.querySelectorAll(".fill").forEach((f) => (f.style.width = f.dataset.w + "%")));
}

const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
const mlabel = (m) => MOIS[+m.slice(5) - 1] + " " + m.slice(0, 4);
const METRICS = {
  revenue: { f: money, name: "CA" }, orders: { f: (v) => fr(v) + " commandes", name: "Commandes" },
  late: { f: (v) => fr(v, 1) + " % en retard", name: "Retard" }, review: { f: (v) => fr(v, 2) + " / 5", name: "Note" },
};

function line(D, key) {
  const W = 900, H = 300, P = { l: 56, r: 16, t: 16, b: 34 };
  const vals = D.map((d) => d[key]);
  let lo = key === "review" ? 3.5 : 0, hi = Math.max(...vals) * 1.08;
  if (key === "review") hi = 4.5;
  const x = (i) => P.l + (i * (W - P.l - P.r)) / (D.length - 1);
  const y = (v) => H - P.b - ((v - lo) / (hi - lo)) * (H - P.t - P.b);
  const pts = D.map((d, i) => [x(i), y(d[key])]);
  const path = pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
  const area = path + ` L${x(D.length - 1)} ${H - P.b} L${x(0)} ${H - P.b} Z`;
  const ticks = 4, grid = [...Array(ticks + 1)].map((_, i) => lo + ((hi - lo) * i) / ticks);
  const short = (v) => key === "revenue" ? fr(v / 1e3) + "k" : key === "review" ? fr(v, 1) : fr(v);
  $("#line").innerHTML = `<svg class="linechart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Évolution mensuelle">
    <defs><linearGradient id="ga" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--a)" stop-opacity=".28"/><stop offset="1" stop-color="var(--a)" stop-opacity="0"/></linearGradient></defs>
    ${grid.map((g) => `<line x1="${P.l}" x2="${W - P.r}" y1="${y(g)}" y2="${y(g)}" stroke="#e3ecea"/><text x="${P.l - 8}" y="${y(g) + 4}" text-anchor="end">${short(g)}</text>`).join("")}
    ${D.map((d, i) => (i % 3 === 0 ? `<text x="${x(i)}" y="${H - 10}" text-anchor="middle">${mlabel(d.m)}</text>` : "")).join("")}
    <path d="${area}" fill="url(#ga)"/><path d="${path}" fill="none" stroke="var(--a)" stroke-width="3" stroke-linejoin="round"/>
    <line id="cur" y1="${P.t}" y2="${H - P.b}" stroke="var(--a2)" stroke-dasharray="4 4" opacity="0"/>
    <circle id="dot" r="6" fill="var(--a2)" stroke="#fff" stroke-width="2" opacity="0"/>
    <rect x="${P.l}" y="0" width="${W - P.l - P.r}" height="${H}" fill="transparent" id="hit"/>
  </svg>`;
  const svg = $("#line svg"), hit = $("#hit");
  const show = (ev) => {
    const r = svg.getBoundingClientRect(), cx = ((ev.touches ? ev.touches[0].clientX : ev.clientX) - r.left) * (W / r.width);
    const i = Math.max(0, Math.min(D.length - 1, Math.round(((cx - P.l) / (W - P.l - P.r)) * (D.length - 1))));
    $("#cur").setAttribute("x1", pts[i][0]); $("#cur").setAttribute("x2", pts[i][0]); $("#cur").setAttribute("opacity", 1);
    $("#dot").setAttribute("cx", pts[i][0]); $("#dot").setAttribute("cy", pts[i][1]); $("#dot").setAttribute("opacity", 1);
    const d = D[i];
    $("#tip").innerHTML = `<b>${mlabel(d.m)}</b> · ${money(d.revenue)} · ${fr(d.orders)} commandes · ${fr(d.late, 1)} % en retard · note ${fr(d.review, 2)}`;
  };
  hit.addEventListener("mousemove", show); hit.addEventListener("touchmove", show, { passive: true });
  const peak = D.reduce((a, b, i) => (b[key] > D[a][key] ? i : a), 0);
  show({ clientX: svg.getBoundingClientRect().left + (pts[peak][0] * svg.getBoundingClientRect().width) / W });
}

fetch("data/ecom_data.json").then((r) => r.json()).then((D) => {
  const k = D.kpi;
  $("#kpis").innerHTML = [
    [money(k.revenue), "chiffre d'affaires"], [fr(k.orders), "commandes"], [fr(k.aov, 0) + " R$", "panier moyen"],
    [fr(k.review, 2) + " / 5", "note moyenne"], [fr(k.late_rate, 1) + " %", "livrées en retard"],
  ].map(([b, s]) => `<div class="kpi"><b>${b}</b><span>${s}</span></div>`).join("");

  let cur = "revenue";
  line(D.monthly, cur);
  document.querySelectorAll("#metric button").forEach((b) => (b.onclick = () => {
    document.querySelectorAll("#metric button").forEach((x) => x.classList.toggle("on", x === b));
    line(D.monthly, (cur = b.dataset.m));
  }));
  addEventListener("resize", () => line(D.monthly, cur));

  const heat = (v, lo, hi) => { const t = Math.max(0, Math.min(1, (v - lo) / (hi - lo))); return `hsl(${170 - 170 * t} 65% 45%)`; };
  bars($("#c_delay"), D.delay_review.map((r) => ({ k: r.k, v: r.review, n: r.n })), { max: 5, fmt: (v) => fr(v, 2), sub: (r) => fr(r.n) + " commandes", color: (r) => heat(5 - r.v, 0.5, 3.5) });
  bars($("#c_bad"), D.delay_review.map((r) => ({ k: r.k, v: r.bad })), { max: 100, fmt: (v) => fr(v, 0) + " %", color: (r) => heat(r.v, 5, 80) });
  const sl = D.states.filter((s) => s.orders >= 300).sort((a, b) => b.late - a.late).slice(0, 10);
  bars($("#c_states_late"), sl.map((s) => ({ k: s.k, v: s.late, n: s.orders, d: s.days })), { fmt: (v) => fr(v, 1) + " %", sub: (r) => fr(r.n) + " cmd · " + fr(r.d, 0) + " j en moy.", color: (r) => heat(r.v, 5, 24) });

  bars($("#c_cats"), D.categories.slice(0, 10).map((c) => ({ k: CAT[c.k] || c.k, v: c.revenue, n: c.orders })), { fmt: money, sub: (r) => fr(r.n) + " commandes" });
  bars($("#c_states"), D.states.slice(0, 10).map((s) => ({ k: s.k, v: s.revenue, n: s.orders })), { fmt: money, sub: (r) => fr(r.n) + " commandes" });
  bars($("#c_low"), D.low_rated.slice(0, 7).map((c) => ({ k: CAT[c.k] || c.k, v: c.review, n: c.orders })), { max: 5, fmt: (v) => fr(v, 2) + " / 5", sub: (r) => fr(r.n) + " commandes", color: (r) => heat(4.3 - r.v, 0, 0.8) });
  bars($("#c_pay"), D.payments.map((p) => ({ k: PAY[p.k] || p.k, v: p.orders, i: p.inst })), { fmt: (v) => fr((100 * v) / k.orders, 1) + " %", sub: (r) => fr(r.i, 1) + " mensualités en moy." });

  const order = ["VIP", "Fideles", "Nouveaux", "Prometteurs", "Standards", "A risque", "Perdus"];
  const S = order.map((o) => D.segments.find((s) => s.k === o)).filter(Boolean);
  $("#segbar").innerHTML = S.map((s) => `<div style="flex:${s.n};background:${SEG[s.k][1]}" title="${SEG[s.k][0]} : ${fr(s.n)} clients">${s.share > 6 ? SEG[s.k][0] : ""}</div>`).join("");
  $("#segs").innerHTML = S.map((s) => `
    <div class="seg" style="--c:${SEG[s.k][1]}">
      <div class="seg-h"><b>${SEG[s.k][0]}</b><span>${fr(s.share, 1)} % des clients</span></div>
      <div class="seg-n"><div><b>${fr(s.n)}</b><span>clients</span></div><div><b>${fr(s.rev_share, 1)} %</b><span>du CA</span></div><div><b>${fr(s.rec)} j</b><span>depuis l'achat</span></div></div>
      <p>${ACTION_FR[s.k] || s.action}</p>
    </div>`).join("");
  $("#repeat").textContent = fr(D.repeat_rate, 1) + " %";
}).catch((e) => { $("#kpis").textContent = "Impossible de charger les données."; console.error(e); });
