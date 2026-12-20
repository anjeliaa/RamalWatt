"use strict";

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (n, d = 0) => Number(n).toLocaleString("id-ID", { maximumFractionDigits: d, minimumFractionDigits: d });
const FIELD_KEYS = ["daya_sekarang_w", "daya_1jam_w", "daya_3jam_w", "daya_24jam_w", "lampu_1jam_w",
                    "suhu_luar_c", "rh_luar", "suhu_dalam_c", "rh_dalam"];
const DRUMS = 4;
const DONUT_C = 2 * Math.PI * 40;
const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const ICONS = {
  pemakaian_terkini: '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
  pola_jam_hari: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  lampu: '<path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.2 1 2V17h6v-.3c0-.8.4-1.5 1-2A7 7 0 0 0 12 2z"/>',
  waktu: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
  cuaca_luar: '<path d="M17.5 19H9a7 7 0 1 1 6.7-9h1.8a4.5 4.5 0 0 1 0 9z"/>',
  ruang_tamu: '<path d="m3 11 9-8 9 8M5 10v10h14V10"/>',
};
const icon = (k) => `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[k] || ""}</svg>`;

let examples = [];
let currentActual = null;
let info = null;

/* ---------- navigasi tampilan ---------- */
function showView(name) {
  document.querySelectorAll(".view").forEach((v) => { v.hidden = v.id !== `view-${name}`; });
  document.querySelectorAll(".rail-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
  history.replaceState(null, "", name === "model" ? "#model" : "#");
}
document.querySelectorAll(".rail-btn").forEach((b) => b.addEventListener("click", () => showView(b.dataset.view)));

/* ---------- meter bergulir ---------- */
function buildDrums() {
  document.querySelectorAll(".drum").forEach((el) => {
    const roll = document.createElement("span");
    roll.className = "roll";
    for (let d = 0; d <= 9; d++) { const s = document.createElement("span"); s.textContent = d; roll.appendChild(s); }
    el.appendChild(roll);
  });
}
function setMeter(value) {
  const n = Math.min(Math.round(value), 10 ** DRUMS - 1);
  const digits = String(n).padStart(DRUMS, "0").split("").map(Number);
  const firstNonZero = digits.findIndex((d) => d !== 0);
  document.querySelectorAll(".drum").forEach((el, i) => {
    el.querySelector(".roll").style.transform = `translateY(${-digits[i] * 1.2}em)`;
    el.classList.toggle("lead", firstNonZero === -1 ? i < DRUMS - 1 : i < firstNonZero);
  });
  $("meter").setAttribute("aria-label", `Perkiraan ${fmt(n)} watt-jam`);
}

/* ---------- inisialisasi ---------- */
async function init() {
  buildDrums();
  setMeter(0);
  const now = new Date();
  now.setMinutes(0, 0, 0);
  $("waktu").value = new Date(now - now.getTimezoneOffset() * 60000).toISOString().slice(0, 16);

  try {
    const [inf, ex] = await Promise.all([fetch("/api/info").then((r) => r.json()), fetch("/api/contoh").then((r) => r.json())]);
    info = inf;
    FIELD_KEYS.forEach((k) => {
      const r = inf.rentang_latih[k];
      $(k).value = r.median;
      const hint = document.querySelector(`[data-hint="${k}"]`);
      if (hint) hint.textContent = `Rentang data latih: ${fmt(r.min)} sampai ${fmt(r.max)} W`;
    });
    examples = ex;
    ex.forEach((e) => {
      const o = document.createElement("option");
      o.value = e.id; o.textContent = e.label;
      $("contoh").appendChild(o);
    });
    $("chip-model").textContent = `${inf.model} · MAE uji ${fmt(inf.mae_uji)} Wh/jam · R² ${fmt(inf.r2_uji, 2)}`;
    renderModelView(inf);
  } catch (e) {
    $("chip-model").textContent = "Gagal memuat info model";
  }
  if (location.hash === "#model") showView("model");
}

/* ---------- tampilan "Tentang model" ---------- */
function renderModelView(inf) {
  $("mi-model").textContent = inf.model;
  $("mi-mae").innerHTML = `${fmt(inf.mae_uji, 1)} <small>Wh</small>`;
  $("mi-r2").textContent = fmt(inf.r2_uji, 3);
  $("mi-cov").textContent = `${fmt(inf.cakupan_rentang.cakupan_uji * 100, 1)}%`;
  const max = Math.max(...inf.metrik.map((m) => m.uji_MAE));
  $("mi-bars").innerHTML = inf.metrik.map((m) => {
    const cls = m.model === inf.model ? "pick" : m.jenis === "ML" ? "ml" : "";
    return `<div class="hbar-row"><span>${esc(m.model)}</span>
      <div class="hbar-track"><div class="hbar ${cls}" style="width:${(m.uji_MAE / max) * 100}%">${fmt(m.uji_MAE)}</div></div></div>`;
  }).join("");
  const nama = { train: "Latih", val: "Validasi", uji: "Uji" };
  $("mi-split").innerHTML = ["train", "val", "uji"].map((k) => {
    const [a, b, n] = inf.pembagian[k];
    return `<tr><td>${nama[k]}</td><td>${a.slice(0, 10)} sampai ${b.slice(0, 10)}</td><td>${fmt(n)}</td></tr>`;
  }).join("");
}

/* ---------- contoh ---------- */
function loadExample(ex) {
  $("waktu").value = ex.waktu;
  FIELD_KEYS.forEach((k) => { $(k).value = ex.inputs[k]; });
  currentActual = ex.aktual_wh;
  clearErrors();
  submit();
}
$("contoh").addEventListener("change", (ev) => {
  const ex = examples.find((e) => String(e.id) === ev.target.value);
  if (!ex) { currentActual = null; return; }
  loadExample(ex);
});
$("next-example").addEventListener("click", () => {
  if (!examples.length) return;
  const sel = $("contoh");
  const idx = examples.findIndex((e) => String(e.id) === sel.value);
  const next = examples[(idx + 1) % examples.length];
  sel.value = next.id;
  loadExample(next);
});

/* ---------- kirim ---------- */
function clearErrors() {
  $("errors").hidden = true; $("errors").innerHTML = "";
  document.querySelectorAll("[aria-invalid]").forEach((el) => el.removeAttribute("aria-invalid"));
}
function showErrors(list) {
  $("errors").innerHTML = `<b>Periksa isian berikut:</b><ul>${list.map((e) => `<li>${esc(e)}</li>`).join("")}</ul>`;
  $("errors").hidden = false;
}

async function submit() {
  clearErrors();
  const payload = { waktu: $("waktu").value };
  let missing = false;
  FIELD_KEYS.forEach((k) => {
    const v = $(k).value.trim();
    if (v === "" || Number.isNaN(Number(v))) { missing = true; $(k).setAttribute("aria-invalid", "true"); }
    payload[k] = v === "" ? null : Number(v);
  });
  if (!payload.waktu) missing = true;
  if (missing) { showErrors(["Semua kolom harus diisi dengan angka dan tanggal-jam yang valid."]); return; }

  const btn = $("submit"); btn.disabled = true; btn.textContent = "Menghitung...";
  try {
    const res = await fetch("/api/prediksi", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const data = await res.json();
    if (!res.ok) { showErrors(data.galat || ["Terjadi kesalahan pada server."]); return; }
    render(data);
    if (window.innerWidth < 1000) $("hasil").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" });
  } catch (e) {
    showErrors(["Tidak dapat menghubungi server. Pastikan server lokal masih berjalan."]);
  } finally {
    btn.disabled = false; btn.textContent = "Hitung perkiraan";
  }
}

$("form").addEventListener("submit", (ev) => {
  ev.preventDefault();
  if ($("contoh").value === "") currentActual = null;
  submit();
});
["input", "change"].forEach((evt) => $("form").addEventListener(evt, (ev) => {
  if (ev.target.id !== "contoh" && ev.target.id !== "submit" && !ev.target.id.startsWith("calc-")) { $("contoh").value = ""; currentActual = null; }
}));

/* ---------- tampilkan hasil ---------- */
function render(d) {
  $("kosong").hidden = true; $("isi").hidden = false;
  setMeter(d.prediksi_wh);
  $("setara").textContent = `Setara ${fmt(d.prediksi_wh / 1000, 2)} kWh (rata-rata ${fmt(d.prediksi_wh)} W selama 1 jam).`;

  // selisih terhadap biasanya
  const diff = d.tipikal_wh > 0 ? ((d.prediksi_wh - d.tipikal_wh) / d.tipikal_wh) * 100 : 0;
  const up = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7M9 7h8v8"/></svg>';
  const down = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M7 7l10 10M17 9v8H9"/></svg>';
  if (Math.abs(diff) < 3) $("delta").innerHTML = `<span class="same">Hampir sama dengan biasanya (${fmt(d.tipikal_wh)} Wh)</span>`;
  else if (diff > 0) $("delta").innerHTML = `<span class="up">${up} ${fmt(diff)}% di atas biasanya (${fmt(d.tipikal_wh)} Wh)</span>`;
  else $("delta").innerHTML = `<span class="down">${down} ${fmt(-diff)}% di bawah biasanya (${fmt(d.tipikal_wh)} Wh)</span>`;

  // rentang
  const [lo, hi] = d.rentang_wh;
  $("rentang-angka").innerHTML = `${fmt(lo)} – ${fmt(hi)} <small>Wh</small>`;
  $("rentang-teks").textContent = `Artinya: batas bawah ${fmt(lo)} Wh hingga batas atas ${fmt(hi)} Wh. Sekitar ${Math.round(d.level_rentang * 100)}% kemungkinan pemakaian nyata berada di antara kedua angka ini.` +
  (currentActual !== null ? ` Kenyataan di data uji: ${fmt(currentActual)} Wh.` : "");
  const axisMax = Math.max(hi, d.tipikal_wh, currentActual || 0, d.prediksi_wh) * 1.1;
  const pos = (v) => `${Math.min(100, (v / axisMax) * 100)}%`;
  $("band").style.left = pos(lo); $("band").style.width = `${((hi - lo) / axisMax) * 100}%`;
  $("m-pred").style.left = pos(d.prediksi_wh);
  $("m-typical").style.left = pos(d.tipikal_wh);
  $("axis-max").textContent = `${fmt(axisMax)} Wh`;
  const hasActual = currentActual !== null;
  $("m-actual").hidden = !hasActual; $("lg-actual").hidden = !hasActual;
  if (hasActual) $("m-actual").style.left = pos(currentActual);

  // donat + status
  const pct = Math.max(0, Math.min(100, d.persentil_jam_ini));
  const color = { tinggi: "#F26B2A", normal: "#0FA37F", rendah: "#3B82C4" }[d.status];
  const bar = $("donut-bar");
  bar.style.stroke = color;
  bar.style.strokeDasharray = `0 ${DONUT_C}`;
  requestAnimationFrame(() => requestAnimationFrame(() => { bar.style.strokeDasharray = `${(pct / 100) * DONUT_C} ${DONUT_C}`; }));
  $("donut-pct").textContent = `${fmt(pct)}%`;
  const label = { tinggi: "Tinggi untuk jam ini", normal: "Biasa untuk jam ini", rendah: "Rendah untuk jam ini" }[d.status];
  $("status").innerHTML = `<span class="pill ${d.status}">${label}</span>`;
  $("status-teks").textContent = `Lebih tinggi dari ${fmt(pct)}% pemakaian pada jam dan jenis hari yang sama di data latih.`;

  renderChart(d);

  // faktor
  const maxAbs = Math.max(50, ...d.penjelasan.map((e) => Math.abs(e.pengaruh_wh)));
  $("drivers").innerHTML = d.penjelasan.map((e, i) => {
    const cls = e.pengaruh_wh >= 0 ? "pos" : "neg";
    const sign = e.pengaruh_wh >= 0 ? "+" : "−";
    const w = (Math.abs(e.pengaruh_wh) / maxAbs) * 50;
    return `<li class="factor ${i === 0 ? "lead" : ""}">
      <div class="f-top"><span class="f-ico">${icon(e.kelompok)}</span><span class="f-val ${cls}">${sign}${fmt(Math.abs(e.pengaruh_wh))} Wh</span></div>
      <div class="f-name">${esc(e.label)}</div>
      <div class="f-desc">${esc(e.nilai)}</div>
      <div class="f-track" aria-hidden="true"><div class="f-bar ${cls}" style="width:${w}%"></div></div></li>`;
  }).join("");

  $("saran").innerHTML = d.saran.map((s) => `<li>${esc(s)}</li>`).join("");
  $("peringatan").innerHTML = d.peringatan.map((s) => `<li>${esc(s)}</li>`).join("");
}

/* ---------- grafik pola per jam (SVG) ---------- */
function niceStep(x) {
  const p = 10 ** Math.floor(Math.log10(x));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((s) => s >= x);
}

function renderChart(d) {
  const p = d.profil_jam;
  $("chart-title").textContent = `Pola biasa per jam pada ${p.akhir_pekan ? "akhir pekan" : "hari kerja"}`;
  const W = 720, H = 240, L = 46, R = 8, T = 14, B = 28;
  const iw = W - L - R, ih = H - T - B, slot = iw / 24, bw = Math.min(18, slot * 0.62);
  const vals = [d.rentang_wh[1], d.prediksi_wh, currentActual || 0, ...p.p75.filter((v) => v != null)];
  const step = niceStep((Math.max(...vals) * 1.08) / 4);
  const max = Math.ceil((Math.max(...vals) * 1.08) / step) * step;
  const y = (v) => T + ih - (v / max) * ih;
  const baseY = T + ih;
  const cx = (i) => L + i * slot + slot / 2;

  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Pola median energi 1 jam ke depan per jam; jam ${p.jam}:00 ditandai dengan perkiraan ${fmt(d.prediksi_wh)} Wh">`;
  for (let v = 0; v <= max + 1e-6; v += step) {
    s += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke="#E3E7F2" stroke-dasharray="${v === 0 ? "0" : "3 4"}"/>`;
    s += `<text x="${L - 8}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="#6A7290">${fmt(v)}</text>`;
  }
  for (let i = 0; i < 24; i++) {
    const med = p.median[i];
    if (med == null) continue;
    const cur = i === p.jam;
    s += `<rect x="${cx(i) - bw / 2}" y="${y(med)}" width="${bw}" height="${baseY - y(med)}" rx="5" fill="${cur ? "#141B3C" : "#BFE8DB"}"/>`;
    s += `<line x1="${cx(i)}" x2="${cx(i)}" y1="${y(p.p75[i])}" y2="${y(p.p25[i])}" stroke="${cur ? "#8D97BD" : "#9AA3C2"}" stroke-width="1.5" stroke-linecap="round"/>`;
    if (i % 3 === 0) s += `<text x="${cx(i)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="#6A7290">${String(i).padStart(2, "0")}</text>`;
  }
  // penanda jam terpilih: rentang, perkiraan, kenyataan
  const c = cx(p.jam);
  s += `<line x1="${c}" x2="${c}" y1="${y(d.rentang_wh[1])}" y2="${y(d.rentang_wh[0])}" stroke="#F26B2A" stroke-opacity=".35" stroke-width="9" stroke-linecap="round"/>`;
  s += `<circle cx="${c}" cy="${y(d.prediksi_wh)}" r="6.5" fill="#F26B2A" stroke="#fff" stroke-width="2.5"/>`;
  if (currentActual !== null) {
    const ya = y(currentActual);
    const ca = c + 13;  // digeser ke kanan agar tidak menutupi titik perkiraan
    s += `<rect x="${ca - 5.5}" y="${ya - 5.5}" width="11" height="11" transform="rotate(45 ${ca} ${ya})" fill="#141B3C" stroke="#fff" stroke-width="2"/>`;
  }
  for (let i = 0; i < 24; i++) s += `<rect class="hit" data-i="${i}" x="${L + i * slot}" y="${T}" width="${slot}" height="${ih}" fill="transparent"/>`;
  s += "</svg>";
  $("chart").innerHTML = s;

  const tip = $("tip"), wrap = $("chart-wrap");
  const show = (ev) => {
    const i = Number(ev.target.dataset.i);
    if (Number.isNaN(i) || p.median[i] == null) return;
    let html = `<b>Pukul ${String(i).padStart(2, "0")}:00</b><br>Biasa ${fmt(p.median[i])} Wh (${fmt(p.p25[i])} sampai ${fmt(p.p75[i])})`;
    if (i === p.jam) {
      html += `<br>Perkiraan ${fmt(d.prediksi_wh)} Wh (${fmt(d.rentang_wh[0])} sampai ${fmt(d.rentang_wh[1])})`;
      if (currentActual !== null) html += `<br>Kenyataan ${fmt(currentActual)} Wh`;
    }
    tip.innerHTML = html; tip.hidden = false;
    const r = wrap.getBoundingClientRect();
    let x = ev.clientX - r.left + 14;
    if (x + 230 > r.width) x = ev.clientX - r.left - 240;
    tip.style.left = `${Math.max(0, x)}px`; tip.style.top = `${Math.max(0, ev.clientY - r.top - 50)}px`;
  };
  document.querySelectorAll(".hit").forEach((el) => {
    el.addEventListener("pointermove", show);
    el.addEventListener("pointerdown", show);
    el.addEventListener("pointerleave", () => { tip.hidden = true; });
  });
}

/* ---------- kalkulator kWh -> W ---------- */
let calcWatt = null;
function updateCalc() {
  const kwh = parseFloat($("calc-kwh").value), min = parseFloat($("calc-min").value);
  if (Number.isFinite(kwh) && Number.isFinite(min) && kwh >= 0 && min > 0) {
    calcWatt = (kwh * 1000) / (min / 60);
    $("calc-out").textContent = `${fmt(kwh, 3)} kWh dalam ${fmt(min)} menit = ${fmt(calcWatt, 1)} W rata-rata`;
    $("calc-btn").disabled = false;
  } else {
    calcWatt = null;
    $("calc-out").textContent = "Isi kedua kolom untuk melihat hasilnya.";
    $("calc-btn").disabled = true;
  }
}
["calc-kwh", "calc-min"].forEach((id) => {
  $(id).addEventListener("input", updateCalc);
  $(id).addEventListener("keydown", (ev) => { if (ev.key === "Enter") ev.preventDefault(); });  // jangan kirim formulir
});
$("calc-btn").addEventListener("click", () => {
  if (calcWatt === null) return;
  const target = $($("calc-target").value);
  target.value = Math.round(calcWatt * 10) / 10;
  target.dispatchEvent(new Event("input", { bubbles: true }));
  target.focus();
});

init();
