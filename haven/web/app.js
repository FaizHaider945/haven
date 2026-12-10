"use strict";
/* Haven front end. Talks only to the Python side through window.pywebview.api.
   SECURITY RULE: text from the user, the AI or files is ALWAYS inserted with textContent
   (never innerHTML), so it can never run as code. innerHTML is used only for the fixed
   icon strings below. */

const $ = (s, r = document) => r.querySelector(s);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};

const ICONS = {
  chat: '<svg viewBox="0 0 24 24"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/></svg>',
  mood: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8.5 14.5s1.3 2 3.5 2 3.5-2 3.5-2"/><path d="M9 9.5h.01M15 9.5h.01"/></svg>',
  library: '<svg viewBox="0 0 24 24"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/><path d="M9 7h7M9 11h5"/></svg>',
  settings: '<svg viewBox="0 0 24 24"><circle cx="13.5" cy="6.5" r="1.5"/><circle cx="17.5" cy="10.5" r="1.5"/><circle cx="8.5" cy="7.5" r="1.5"/><circle cx="6.5" cy="12.5" r="1.5"/><path d="M12 2a10 10 0 1 0 0 20c1.1 0 2-.9 2-2 0-.5-.2-1-.5-1.3-.3-.4-.5-.8-.5-1.3 0-1.1.9-2 2-2h2.4A5.6 5.6 0 0 0 22 9.8C22 5.5 17.5 2 12 2z"/></svg>',
  help: '<svg viewBox="0 0 24 24"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8z"/></svg>',
  send: '<svg viewBox="0 0 24 24"><path d="M12 19V5M5 12l7-7 7 7"/></svg>',
  plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
  user: '<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>',
  search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>',
  image: '<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="9" cy="9" r="2"/><path d="M21 15l-5-5L5 21"/></svg>',
  palette: '<svg viewBox="0 0 24 24"><path d="M12 3v18M3 12h18"/></svg>',
  practice: '<svg viewBox="0 0 24 24"><path d="M12 21s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 5.6-7 10-7 10z"/><path d="M8.5 12h2l1-2 2 4 1-2h1"/></svg>',
  checkin: '<svg viewBox="0 0 24 24"><path d="M3 12h4l3-8 4 16 3-8h4"/></svg>',
  learn: '<svg viewBox="0 0 24 24"><path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.4 1 1.1 1 1.8V16h5v-.3c0-.7.4-1.4 1-1.8A6 6 0 0 0 12 3z"/></svg>',
  mic: '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>',
  speaker: '<svg viewBox="0 0 24 24"><path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/></svg>',
  mute: '<svg viewBox="0 0 24 24"><path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M17 9l5 6M22 9l-5 6"/></svg>',
  wind: '<svg viewBox="0 0 24 24"><path d="M3 8h10a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h7"/></svg>',
  leaf: '<svg viewBox="0 0 24 24"><path d="M5 19C5 9 11 4 20 4c0 9-5 15-15 15z"/><path d="M5 19l8-8"/></svg>',
  compass: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/></svg>',
  pause: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M10 9v6M14 9v6"/></svg>',
  ladder: '<svg viewBox="0 0 24 24"><path d="M7 3v18M17 3v18M7 7h10M7 12h10M7 17h10"/></svg>',
  sparkle: '<svg viewBox="0 0 24 24"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/></svg>',
  trophy: '<svg viewBox="0 0 24 24"><path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4M12 13v4M8 21h8M10 17h4v4h-4z"/></svg>',
  check: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.7 2.7L16 9.8"/></svg>',
  play: '<svg viewBox="0 0 24 24"><path d="M9 6l9 6-9 6z"/></svg>',
  lock: '<svg viewBox="0 0 24 24"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
  flame: '<svg viewBox="0 0 24 24"><path d="M12 22c4 0 7-3 7-7 0-4-3-6-4-10-2 2-3 4-3 6-1-1-2-2-2-4-3 3-5 5-5 8 0 4 3 7 7 7z"/></svg>',
  /* "Your brain explained" diagrams */
  "d-plasticity": '<svg viewBox="0 0 300 130"><circle class="fill" cx="40" cy="65" r="14"/><circle class="fill" cx="260" cy="65" r="14"/><path class="soft" d="M54 50 C110 20 190 20 246 50" stroke-dasharray="4 6"/><path d="M54 65 C110 60 190 60 246 65" stroke-width="3"/><path d="M54 80 C110 110 190 110 246 80" stroke-width="7"/><text class="lbl" x="150" y="22" text-anchor="middle">new skill</text><text class="lbl" x="150" y="56" text-anchor="middle">some practice</text><text class="lbl" x="150" y="122" text-anchor="middle">lots of practice = strong pathway</text></svg>',
  "d-stress": '<svg viewBox="0 0 300 130"><rect x="14" y="44" width="70" height="40" rx="10"/><rect x="115" y="44" width="70" height="40" rx="10"/><rect x="216" y="44" width="70" height="40" rx="10"/><path d="M84 64h28M185 64h28"/><path d="M251 84 C251 120 49 120 49 84" class="soft" stroke-dasharray="5 5"/><text class="lbl" x="49" y="68" text-anchor="middle">threat</text><text class="lbl" x="150" y="68" text-anchor="middle">hormones</text><text class="lbl" x="251" y="68" text-anchor="middle">body revs</text><text class="lbl" x="150" y="126" text-anchor="middle">slow breath + movement switch it off</text><text class="lbl" x="150" y="30" text-anchor="middle">adrenaline fast · cortisol slow</text></svg>',
  "d-alarm": '<svg viewBox="0 0 300 130"><path d="M60 100 C20 100 20 40 70 34 C90 8 150 10 168 30 C215 20 250 50 236 82 C246 104 210 112 190 104 C170 118 90 118 60 100z"/><circle class="fill" cx="150" cy="76" r="10"/><path d="M168 70 l14-8 M168 82 l14 8 M164 62 l8-12" /><text class="lbl" x="150" y="100" text-anchor="middle">amygdala alarm</text><path class="soft" d="M70 60 h50" stroke-dasharray="4 4"/><text class="lbl" x="95" y="54" text-anchor="middle">thinking brain</text></svg>',
  "d-naming": '<svg viewBox="0 0 300 130"><path d="M30 40 q20-20 40 0 t40 0 t40 0" class="soft"/><path d="M30 60 q20-30 40 0 t40 0 t40 0" class="soft"/><path d="M160 64h40"/><path d="M190 54l10 10-10 10"/><rect x="214" y="44" width="70" height="40" rx="10"/><text class="lbl" x="249" y="68" text-anchor="middle">“anger”</text><text class="lbl" x="90" y="100" text-anchor="middle">storm of feeling</text><text class="lbl" x="249" y="104" text-anchor="middle">named = calmer</text></svg>',
  "d-motivation": '<svg viewBox="0 0 300 130"><circle cx="150" cy="65" r="44" class="soft"/><circle class="fill" cx="150" cy="21" r="8"/><circle class="fill" cx="194" cy="65" r="8"/><circle class="fill" cx="106" cy="65" r="8"/><text class="lbl" x="150" y="12" text-anchor="middle">tiny action</text><text class="lbl" x="240" y="69" text-anchor="middle">small reward</text><text class="lbl" x="56" y="69" text-anchor="middle">more energy</text><path d="M183 34l8 0 0 8"/><text class="lbl" x="150" y="124" text-anchor="middle">action first, motivation follows</text></svg>',
  "d-habits": '<svg viewBox="0 0 300 130"><circle cx="60" cy="60" r="28"/><circle cx="150" cy="60" r="28"/><circle cx="240" cy="60" r="28"/><path d="M88 60h32M178 60h32"/><path d="M240 88 C240 122 60 122 60 88" class="soft" stroke-dasharray="5 5"/><text class="lbl" x="60" y="64" text-anchor="middle">cue</text><text class="lbl" x="150" y="64" text-anchor="middle">action</text><text class="lbl" x="240" y="64" text-anchor="middle">reward</text><text class="lbl" x="150" y="124" text-anchor="middle">if [cue], then [action]</text></svg>',
  "d-sleep": '<svg viewBox="0 0 300 130"><path class="fill" d="M80 24a40 40 0 1 0 40 52 32 32 0 1 1-40-52z"/><path d="M150 40h110M150 64h80M150 88h100" class="soft"/><circle class="fill" cx="150" cy="40" r="5"/><circle class="fill" cx="150" cy="64" r="5"/><circle class="fill" cx="150" cy="88" r="5"/><text class="lbl" x="205" y="34" text-anchor="middle">sort memories</text><text class="lbl" x="190" y="58" text-anchor="middle">store skills</text><text class="lbl" x="200" y="82" text-anchor="middle">reset emotions</text><text class="lbl" x="150" y="122" text-anchor="middle">the brain\'s night shift</text></svg>',
};
function icon(name) {
  const t = document.createElement("template");
  t.innerHTML = ICONS[name];   // constant strings only
  return t.content.firstChild;
}

/* ---------------------------------------------------------------- faces */
/* A cute, original face for every character. Moods: idle (blinks), listening (head tilt
   while you type), thinking (looks up), talking (mouth moves), happy (bounce + smile),
   caring (soft eyes and brows, for hard moments). */

const SVG_NS = "http://www.w3.org/2000/svg";
function svgEl(tag, attrs, parent) {
  const n = document.createElementNS(SVG_NS, tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]);
  if (parent) parent.append(n);
  return n;
}

/* Drawn portrait avatars: illustrated people, never photos, so it's always clear Haven is an AI. */
const LOOKS = {
  haven:  { skin: "#EDBB94", hair: "#4A3428", style: "bob" },
  hero:   { skin: "#D49A6A", hair: "#1E1A1A", style: "spiky" },
  sensei: { skin: "#F6D3B3", hair: "#24212E", style: "long", pin: "#FFD1E0" },
  sam:    { skin: "#A8704A", hair: "#2B1D16", style: "curly", hood: true },
  nana:   { skin: "#EDBB94", hair: "#CFCBC6", style: "bun", glasses: true },
  coach:  { skin: "#7A4E33", hair: "#141010", style: "buzz", band: true },
};
const SKINS = ["#F6D3B3", "#EDBB94", "#D49A6A", "#A8704A", "#7A4E33"];
const HAIRS = ["#2B1D16", "#4A3428", "#1E1A1A", "#8A5A2B", "#B5651D", "#24212E"];
const STYLES = ["bob", "long", "curly", "bun", "spiky", "short"];

function lookFor(who) {
  if (LOOKS[who.id]) return LOOKS[who.id];
  let h = 0;
  for (const ch of String(who.name || "")) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return { skin: SKINS[h % SKINS.length], hair: HAIRS[(h >> 3) % HAIRS.length], style: STYLES[(h >> 6) % STYLES.length] };
}

function tint(hex, amount) {
  const n = parseInt(String(hex).slice(1), 16);
  const mix = c => Math.round(c + (255 - c) * amount);
  return `rgb(${mix(n >> 16 & 255)},${mix(n >> 8 & 255)},${mix(n & 255)})`;
}

const HAIR_BACK = {
  bob: "M29 52 Q26 20 50 20 Q74 20 71 52 L71 61 Q66 63 64 57 L36 57 Q34 63 29 61 Z",
  long: "M28 50 Q25 18 50 18 Q75 18 72 50 L75 82 Q62 74 50 74 Q38 74 25 82 Z",
};
const HAIR_FRONT = {
  bob: "M30 46 Q31 23 50 23 Q69 23 70 46 Q63 33 52 31 Q44 37 30 46 Z",
  long: "M31 45 Q32 24 50 24 Q68 24 69 45 Q60 33 50 33 Q40 33 31 45 Z",
  short: "M30 44 Q30 22 50 22 Q70 22 70 44 Q66 31 50 30 Q34 31 30 44 Z",
  spiky: "M30 45 L27 31 L35 32 L36 20 L44 27 L50 15 L56 27 L64 20 L65 32 L73 31 L70 45 Q64 32 50 32 Q36 32 30 45 Z",
  buzz: "M31 41 Q32 24 50 24 Q68 24 69 41 Q60 30 50 30 Q40 30 31 41 Z",
  bun: "M31 44 Q31 24 50 24 Q69 24 69 44 Q62 31 50 31 Q38 31 31 44 Z",
};

function makeFace(who, size) {
  const look = lookFor(who);
  const wrap = el("div", "face" + (size ? " " + size : ""));
  wrap.dataset.mood = "idle";
  const svg = svgEl("svg", { viewBox: "0 0 100 100", "aria-hidden": "true" });
  const clip = "clip" + Math.random().toString(36).slice(2, 9);
  svgEl("circle", { cx: 50, cy: 50, r: 50, id: clip + "c" }, svgEl("clipPath", { id: clip }, svgEl("defs", {}, svg)));
  const g = svgEl("g", { "clip-path": `url(#${clip})` }, svg);
  svgEl("rect", { x: 0, y: 0, width: 100, height: 100, fill: tint(who.color, 0.78) }, g);
  const body = svgEl("g", { class: "f-body" }, g);
  if (HAIR_BACK[look.style]) svgEl("path", { d: HAIR_BACK[look.style], fill: look.hair }, body);
  svgEl("path", { d: "M12 102 Q14 77 50 75 Q86 77 88 102 Z", fill: who.color }, body);
  if (look.hood) {
    svgEl("path", { d: "M30 80 Q50 94 70 80", fill: "none", stroke: tint(who.color, 0.35), "stroke-width": 4 }, body);
    svgEl("path", { d: "M44 84 L43 96 M56 84 L57 96", stroke: "#fff", "stroke-width": 1.8, fill: "none" }, body);
  }
  svgEl("rect", { x: 43, y: 60, width: 14, height: 17, rx: 5, fill: look.skin, class: "f-neck" }, body);
  const head = svgEl("g", { class: "f-headg" }, body);
  for (const x of [31, 69]) svgEl("circle", { cx: x, cy: 48, r: 4, fill: look.skin }, head);
  svgEl("ellipse", { cx: 50, cy: 46, rx: 19, ry: 22, fill: look.skin, class: "f-head" }, head);
  if (look.style === "curly") {
    for (const [x, y, r] of [[33, 34, 7], [40, 27, 8], [50, 24, 8.5], [60, 27, 8], [67, 34, 7], [31, 42, 5], [69, 42, 5]])
      svgEl("circle", { cx: x, cy: y, r, fill: look.hair }, head);
  } else {
    svgEl("path", { d: HAIR_FRONT[look.style] || HAIR_FRONT.short, fill: look.hair }, head);
  }
  if (look.style === "bun") svgEl("circle", { cx: 50, cy: 19, r: 8, fill: look.hair }, head);
  if (look.pin) svgEl("circle", { cx: 64, cy: 30, r: 3.2, fill: look.pin }, head);
  if (look.band) svgEl("rect", { x: 31, y: 33, width: 38, height: 5, rx: 2.5, fill: who.color }, head);
  const eyes = svgEl("g", { class: "f-eyes" }, head);
  for (const x of [43, 57]) {
    const eye = svgEl("g", { class: "f-eye" }, eyes);
    svgEl("ellipse", { cx: x, cy: 47, rx: 2.3, ry: 2.9, class: "f-pupil" }, eye);
    svgEl("circle", { cx: x + 0.8, cy: 46, r: 0.8, class: "f-shine" }, eye);
  }
  if (look.glasses) {
    for (const x of [43, 57]) svgEl("circle", { cx: x, cy: 47, r: 5.2, fill: "none", stroke: "#6B5B4B", "stroke-width": 1.3 }, head);
    svgEl("path", { d: "M48.2 47 L51.8 47", stroke: "#6B5B4B", "stroke-width": 1.3 }, head);
  }
  svgEl("path", { d: "M39.5 41 Q43 39.4 46.5 40.6", class: "f-brow f-brow-n" }, head);
  svgEl("path", { d: "M53.5 40.6 Q57 39.4 60.5 41", class: "f-brow f-brow-n" }, head);
  svgEl("path", { d: "M39.5 40.4 Q43 40.2 46.5 38.6", class: "f-brow f-brow-c" }, head);
  svgEl("path", { d: "M53.5 38.6 Q57 40.2 60.5 40.4", class: "f-brow f-brow-c" }, head);
  svgEl("ellipse", { cx: 39, cy: 54, rx: 3.6, ry: 2.2, class: "f-blush" }, head);
  svgEl("ellipse", { cx: 61, cy: 54, rx: 3.6, ry: 2.2, class: "f-blush" }, head);
  svgEl("path", { d: "M45 56.5 Q50 61 55 56.5", class: "f-mouth f-smile" }, head);
  svgEl("ellipse", { cx: 50, cy: 58, rx: 3.2, ry: 2.6, class: "f-mouth f-open" }, head);
  svgEl("path", { d: "M46.5 58.5 Q50 57.2 53.5 58.5", class: "f-mouth f-soft" }, head);
  wrap.append(svg);
  return wrap;
}

function setMood(mood, ms) {
  const face = S.face;
  if (!face) return;
  clearTimeout(S.moodTimer);
  face.dataset.mood = mood;
  if (ms) S.moodTimer = setTimeout(() => { face.dataset.mood = S.caring ? "caring" : (V.talking ? "talking" : "idle"); }, ms);
}

const SUGGESTIONS = ["I can't sleep at night", "I'm feeling anxious", "Teach me a breathing exercise",
                     "I feel lonely", "I have no motivation", "What helps my brain, according to research?"];
const SCORE_COLORS = ["#C0392B", "#D35400", "#E67E22", "#E8A317", "#C9B11B", "#9DB52A", "#6AAE3A", "#3FA35B", "#2E9A6F", "#1F8A70"];
const DATA_URL = /^data:image\/(png|jpeg|gif|webp);base64,[A-Za-z0-9+/=]+$/;

let API = null;
const S = { state: null, character: null, busy: false, typing: null, reply: null, score: 5,
            custom: { color: null, symbol: null }, library: [], polling: false };

/* ------------------------------------------------------------------ boot */

function boot() {
  API = window.pywebview.api;
  API.boot().then(r => setupLock(!!r.exists));
}
if (window.pywebview && window.pywebview.api) boot();
else window.addEventListener("pywebviewready", boot, { once: true });

/* ------------------------------------------------------------------ lock */

function strength(pw) {
  let s = Math.min(pw.length, 16) / 16 * 60;
  if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) s += 15;
  if (/\d/.test(pw)) s += 12;
  if (/[^A-Za-z0-9]/.test(pw)) s += 13;
  return Math.min(100, s);
}

const IDLE_MS = 10 * 60 * 1000;   // auto-lock after 10 minutes without activity

function setupLock(exists, info) {
  S.lockMode = exists ? "unlock" : "new";
  const isNew = !exists;
  const btn = $("#lock-btn"), p1 = $("#pw1"), p2 = $("#pw2");
  p2.hidden = !isNew;
  $("#pw-strength").hidden = !isNew;
  $("#age-box").hidden = !isNew;
  $("#lock-err").textContent = "";
  $("#lock-info").textContent = info || (isNew
    ? "Create your private space. Your passphrase encrypts everything you write. If you forget it, nobody can recover your data, not even us."
    : "Welcome back. Enter your passphrase to unlock.");
  btn.textContent = isNew ? "Create my private space" : "Unlock";
  btn.disabled = false;
  if (!S.lockWired) {
    S.lockWired = true;
    p1.addEventListener("input", () => {
      const v = strength(p1.value), bar = $("#pw-strength span");
      bar.style.width = v + "%";
      bar.style.background = v < 45 ? "var(--danger)" : v < 75 ? "#E8A317" : "#22A06B";
    });
    btn.addEventListener("click", submitLock);
    [p1, p2].forEach(i => i.addEventListener("keydown", e => { if (e.key === "Enter") submitLock(); }));
    document.querySelectorAll("#age-box .age").forEach(b => b.addEventListener("click", () => chooseAge(b.dataset.age)));
  }
  p1.focus();
}

function chooseAge(age) {
  S.age = age;
  $("#lock-err").textContent = "";
  document.querySelectorAll("#age-box .age").forEach(b => b.classList.toggle("selected", b.dataset.age === age));
  if (age === "under13") API.create("", "under13").then(showKid);
}

function showKid(r) {
  const card = $(".lock-card");
  for (const c of card.children) {
    if (c.id === "kid-box" || c.classList.contains("logo")) continue;
    c.dataset.wasHidden = c.hidden ? "1" : "";
    c.hidden = true;
  }
  const box = $("#kid-box");
  box.hidden = false;
  box.textContent = "";
  box.className = "kid";
  box.append(el("h2", null, "Thanks for being honest"), el("p", null, r.message),
             el("div", "crisis", r.youth));
  const back = el("button", "btn", "Go back");
  back.style.marginTop = "14px";
  back.onclick = () => {
    box.hidden = true;
    box.textContent = "";
    for (const c of card.children) {
      if (c.id === "kid-box" || c.classList.contains("logo")) continue;
      c.hidden = c.dataset.wasHidden === "1";
    }
    S.age = null;
    document.querySelectorAll("#age-box .age").forEach(b => b.classList.remove("selected"));
  };
  box.append(back);
}

async function submitLock() {
  const isNew = S.lockMode === "new";
  const btn = $("#lock-btn"), err = $("#lock-err"), p1 = $("#pw1"), p2 = $("#pw2");
  if (btn.disabled) return;
  err.textContent = "";
  if (isNew) {
    if (!S.age) { err.textContent = "Please choose your age group first."; return; }
    if (p1.value.length < 8) { err.textContent = "Please use at least 8 characters."; return; }
    if (p1.value !== p2.value) { err.textContent = "The passphrases don't match."; return; }
  }
  if (!p1.value) return;
  btn.disabled = true;
  const label = btn.textContent;
  btn.textContent = isNew ? "Creating\u2026" : "Unlocking\u2026";
  let r;
  try {
    r = await (isNew ? API.create(p1.value, S.age) : API.unlock(p1.value));
  } catch (e) {
    r = { ok: false, error: "Something went wrong while unlocking: " + ((e && e.message) || e) +
                           ". Please send this message to the developer." };
  }
  if (!r || !r.ok) {
    if (r && r.under13) showKid(r);
    err.textContent = (r && r.error) || "";
    btn.disabled = false;
    btn.textContent = label;
    p1.value = "";
    p1.focus();
    return;
  }
  p1.value = p2.value = "";
  try {
    await startApp();
  } catch (e) {
    err.textContent = "Haven unlocked but couldn't open: " + ((e && e.message) || e) +
                      ". Please send this message to the developer.";
    btn.disabled = false;
    btn.textContent = label;
  }
}

function askAge() {
  return new Promise(resolve => {
    openModal(card => {
      card.append(el("h3", null, "One quick question"),
                  el("p", "muted", "How old are you? Haven uses this to keep you safe, for example with extra protections for teenagers. It stays encrypted on this computer and can only be set once."));
      const row = el("div", "row age-row");
      for (const [age, label] of [["under13", "Under 13"], ["13-17", "13\u201317"], ["18+", "18 or over"]]) {
        const b = el("button", "btn", label);
        b.onclick = async () => {
          const r = await API.set_age(age);
          $("#modal").hidden = true;
          if (r.under13) {
            S.locked = true;
            $("#app").hidden = true;
            const lock = $("#lock");
            lock.hidden = false;
            lock.classList.remove("leaving");
            showKid(r);
          }
          resolve();
        };
        row.append(b);
      }
      card.append(row);
    }, true);
  });
}

async function lockApp(auto) {
  if (S.locked) return;
  if (S.busy) { if (!auto) toast("Wait for the reply to finish first"); return; }
  const r = await API.lock();
  if (!r || !r.ok) return;
  stopSpeaking();
  if (V.listening) onVoice({ state: "idle" });
  S.locked = true;
  closePlayer();
  $("#modal").hidden = true;
  for (const id of ["#messages", "#entries", "#insights", "#chart"]) $(id).textContent = "";
  for (const id of ["#input", "#mood-note"]) $(id).value = "";
  S.reply = S.typing = null;
  $("#app").hidden = true;
  const lock = $("#lock");
  lock.hidden = false;
  lock.classList.remove("leaving");
  setupLock(true, auto
    ? "Haven locked itself after 10 minutes without activity, to keep your space private. Enter your passphrase to unlock."
    : "Locked. Enter your passphrase to unlock.");
}

function setupIdle() {
  if (S.idleWired) return;
  S.idleWired = true;
  S.lastActive = Date.now();
  for (const ev of ["mousemove", "keydown", "click", "scroll", "touchstart", "wheel"]) {
    document.addEventListener(ev, () => { S.lastActive = Date.now(); }, { passive: true, capture: true });
  }
  setInterval(checkIdle, 20000);
  setInterval(checkAiNotice, 60000);
}

function checkIdle() {
  if (!S.locked && !$("#app").hidden && Date.now() - S.lastActive > IDLE_MS) lockApp(true);
}

/* ------------------------------------------------------------------- app */

async function startApp() {
  S.locked = false;
  S.state = await API.state();
  if (!S.state.age) {
    await askAge();
    if (S.locked) return;
    S.state = await API.state();
  }
  applyTheme(S.state.theme.colors);
  applyCharacter(S.state.character);
  applyWallpaper(S.state.wallpaper);
  V.prefs = S.state.voice || V.prefs;
  if (!S.built) {
    S.built = true;
    buildNav();
    buildChat();
    buildPractice();
    buildCheckin();
    buildLearn();
    setupPlayer();
    buildSettings();
    setupVoice();
  } else {
    renderCharacters();
    renderWallpapers();
    renderThemes();
    loadPractice();
  }
  updateSpeakBtn();
  loadNatural();
  $("#custom-card").hidden = S.state.teen;
  $("#teen-note").hidden = !S.state.teen;
  $("#fill-web").hidden = !S.state.online_allowed;
  $("#about").textContent = `Haven ${S.state.version} \u00b7 AI model: ${S.state.model} (runs on this computer)`;
  $("#about-version").textContent = `Version ${S.state.version} (beta)`;
  $("#lock").classList.add("leaving");
  setTimeout(() => { if (!S.locked) $("#lock").hidden = true; }, 380);
  $("#app").hidden = false;
  showView("chat");
  greet();
  startPolling();
  setupIdle();
  S.lastActive = Date.now();
  $("#input").focus();
}

function applyTheme(c) {
  const r = document.documentElement.style;
  for (const k of ["bg", "panel", "ink", "muted", "line", "hover"]) r.setProperty("--" + k, c[k]);
  document.documentElement.dataset.dark = c.dark ? "1" : "0";
}

function applyCharacter(c) {
  S.character = c;
  document.documentElement.style.setProperty("--accent", c.color);
  const a = $("#top-avatar");
  a.className = "top-face";
  a.textContent = "";
  S.face = makeFace(c, "lg");
  a.append(S.face);
  $("#top-name").textContent = c.name;
  $("#top-name").append(el("span", "ai-pill", "AI"));
  $("#input").placeholder = `Message ${c.name}…`;
  document.querySelectorAll(".lib-try").forEach(b => { b.textContent = `Try this with ${c.name}`; });
}

function applyWallpaper(w) {
  const wrap = $("#chat-wrap");
  wrap.className = "chat-wrap wp-" + (w.id || "sage");
  wrap.style.backgroundImage = "";
  if (w.id === "custom" && typeof w.image === "string" && DATA_URL.test(w.image)) {
    wrap.style.backgroundImage = `linear-gradient(var(--veil), var(--veil)), url("${w.image}")`;
  } else if (w.id === "custom") {
    wrap.className = "chat-wrap wp-sage";
  }
}

function buildNav() {
  const nav = $("#sidebar");
  const items = [["chat", "Chat"], ["practice", "Practice"], ["checkin", "Check-in"], ["learn", "Learn"], ["settings", "Personalize"]];
  for (const [id, label] of items) {
    const b = el("button", "nav-btn" + (id === "chat" ? " active" : ""));
    b.dataset.view = id;
    b.append(icon(id === "settings" ? "settings" : id), el("span", null, label));
    b.addEventListener("click", () => showView(id));
    nav.append(b);
  }
  nav.append(el("div", "spacer"));
  const lk = el("button", "nav-btn lock-btn");
  lk.append(icon("lock"), el("span", null, "Lock"));
  lk.addEventListener("click", () => lockApp(false));
  nav.append(lk);
  const help = el("button", "nav-btn help");
  help.append(icon("help"), el("span", null, "Get help"));
  help.addEventListener("click", showHelp);
  nav.append(help);
}

function showView(id) {
  document.querySelectorAll(".view").forEach(v => v.classList.toggle("active", v.id === "view-" + id));
  document.querySelectorAll(".nav-btn[data-view]").forEach(b => b.classList.toggle("active", b.dataset.view === id));
  if (id === "checkin") loadCheckin();
  if (id === "practice") loadPractice();
  if (id === "chat") setTimeout(() => $("#input").focus(), 50);
}

function toast(text) {
  const t = $("#toast");
  t.textContent = text;
  t.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => t.classList.remove("show"), 2200);
}


/* ------------------------------------------------------------------ voice */
/* Read aloud: only voices installed on this PC (localService), never online voices,
   which would send the text to a company's servers. Listening: Windows' offline
   speech recognizer, run by the Python side; the words go into the message box and
   are never sent until the user presses Enter. */
const VOICE_STYLE = { haven: { rate: .95, pitch: 1 }, hero: { rate: 1.08, pitch: 1 }, sensei: { rate: 1, pitch: 1.15 },
                      sam: { rate: 1.05, pitch: 1 }, nana: { rate: .88, pitch: .95 }, coach: { rate: 1.12, pitch: 1.02 } };
const V = { prefs: { speak: false, voice: "", rate: 1 }, listening: false, talking: false, base: "",
            nat: null, queue: [], audio: null, lastText: "" };

function naturalOn() {
  if (!V.nat || !V.nat.installed) return false;
  const v = V.prefs.voice || "auto";
  return v === "auto" || V.nat.voices.some(x => x.id === v);
}

function localVoices() {
  if (!window.speechSynthesis) return [];
  return speechSynthesis.getVoices().filter(v => v.localService);
}

function pickVoice() {
  const vs = localVoices();
  return vs.find(v => v.name === V.prefs.voice) || vs.find(v => /^en/i.test(v.lang)) || vs[0] || null;
}

function cleanForSpeech(t) {
  return String(t).replace(/\*\*/g, "").replace(/https?:\/\/\S+/g, "")
    .replace(/[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{FE0F}]/gu, "").trim();
}

function speak(text, force) {
  if (!V.prefs.speak && !force) return;
  if (naturalOn()) {
    stopSpeaking(true);   // the new request itself cancels the old one on the PC side
    V.lastText = String(text);
    V.minGen = (V.maxGen || 0) + 1;   // ignore sentences still arriving from an older reply
    API.say(V.lastText, V.prefs.voice || "auto");
    return;
  }
  speakWindows(text, force);
}

/* Natural voice audio arrives one sentence at a time and is played in order. */
function onAudio(ev) {
  if (typeof ev.gen === "number") {
    V.maxGen = Math.max(V.maxGen || 0, ev.gen);
    if (ev.gen < (V.minGen || 0)) return;
  }
  if (ev.error) { speakWindows(V.lastText, true); return; }
  const bytes = Uint8Array.from(atob(ev.wav), c => c.charCodeAt(0));
  V.queue.push({ url: URL.createObjectURL(new Blob([bytes], { type: "audio/wav" })), last: ev.last });
  if (!V.audio) playNext();
}

function playNext() {
  const item = V.queue.shift();
  if (!item) {
    V.audio = null; V.talking = false;
    if (!S.caring && S.face && S.face.dataset.mood === "talking") setMood("idle");
    return;
  }
  const a = new Audio(item.url);
  V.audio = a;
  V.talking = true;
  if (!S.caring) setMood("talking");
  const next = () => { URL.revokeObjectURL(item.url); if (V.audio === a) playNext(); };
  a.onended = next;
  a.onerror = next;
  a.play().catch(next);
}

function speakWindows(text, force) {
  if (!window.speechSynthesis) return;
  const voice = pickVoice();
  if (!voice) { if (force) toast("No voices found on this PC"); return; }
  const t = cleanForSpeech(text);
  if (!t) return;
  // In a hard moment, queue the reply after the crisis message instead of cutting it off.
  if (!S.caring) speechSynthesis.cancel();
  const st = (S.character && VOICE_STYLE[S.character.id]) || { rate: 1, pitch: 1 };
  const u = new SpeechSynthesisUtterance(t.slice(0, 3000));
  u.voice = voice; u.lang = voice.lang;
  u.rate = Math.min(2, V.prefs.rate * st.rate); u.pitch = st.pitch;
  u.onstart = () => { V.talking = true; if (!S.caring) setMood("talking"); };
  u.onend = u.onerror = () => {
    V.talking = false;
    if (!S.caring && S.face && S.face.dataset.mood === "talking") setMood("idle");
  };
  speechSynthesis.speak(u);
}

function stopSpeaking(localOnly) {
  V.talking = false;
  if (window.speechSynthesis) speechSynthesis.cancel();
  if (V.audio) { const a = V.audio; V.audio = null; a.pause(); }
  for (const q of V.queue) URL.revokeObjectURL(q.url);
  V.queue = [];
  if (!localOnly && V.nat && V.nat.installed && API) API.hush();
}

function updateSpeakBtn() {
  const b = $("#btn-speak");
  b.textContent = "";
  b.append(icon(V.prefs.speak ? "speaker" : "mute"));
  b.classList.toggle("on", V.prefs.speak);
  b.setAttribute("aria-pressed", V.prefs.speak ? "true" : "false");
  b.title = V.prefs.speak ? "Reading replies aloud (click to stop)" : "Read replies aloud";
  const box = $("#v-speak");
  if (box) box.checked = V.prefs.speak;
}

async function saveVoice(changes) {
  const r = await API.set_voice(Object.assign({}, V.prefs, changes));
  if (r && !r.error) V.prefs = r;
  updateSpeakBtn();
}

function setupVoice() {
  $("#mic").append(icon("mic"));
  $("#mic").addEventListener("click", () => {
    if (V.listening) { API.listen("stop"); return; }
    stopSpeaking();
    V.base = $("#input").value.trim();
    API.listen("start");
  });
  $("#btn-speak").addEventListener("click", () => {
    if (V.prefs.speak) stopSpeaking();
    saveVoice({ speak: !V.prefs.speak });
    toast(V.prefs.speak ? "Replies won't be read aloud" : "Replies will be read aloud");
  });
  $("#v-speak").addEventListener("change", e => saveVoice({ speak: e.target.checked }));
  $("#v-voice").addEventListener("change", e => saveVoice({ voice: e.target.value }));
  $("#v-rate").addEventListener("input", e => { $("#v-rate-val").textContent = Number(e.target.value).toFixed(1); });
  $("#v-rate").addEventListener("change", e => saveVoice({ rate: Number(e.target.value) }));
  $("#v-test").addEventListener("click", () => speak(`Hi, I'm ${S.character.name}. This is how I sound.`, true));
  if (window.speechSynthesis) speechSynthesis.addEventListener("voiceschanged", fillVoices);
  $("#nv-get").addEventListener("click", async () => {
    $("#nv-get").disabled = true;
    const r = await API.natural_voice("download");
    if (r && r.error) { toast(r.error); $("#nv-get").disabled = false; return; }
    $("#nv-progress").hidden = false;
  });
}

function onVoiceDownload(ev) {
  const box = $("#nv-progress");
  if (ev.error) { box.hidden = true; $("#nv-get").disabled = false; toast(ev.error); return; }
  box.hidden = false;
  $(".fill", box).style.width = (ev.percent || 0) + "%";
  $(".setup-hint", box).textContent = ev.done ? "Done!" : `${ev.percent || 0}%  \u00b7  ${ev.text || ""}`;
  if (ev.done) {
    toast("Natural voices are ready");
    saveVoice({ voice: "auto" }).then(loadNatural);
  }
}

async function loadNatural() {
  try { V.nat = await API.natural_voice("status"); } catch (e) { V.nat = null; }
  fillVoices();
}

function fillVoices() {
  const sel = $("#v-voice");
  const vs = localVoices();
  const nat = V.nat && V.nat.installed ? V.nat : null;
  sel.textContent = "";
  if (nat) {
    const g0 = el("optgroup");
    g0.label = "Natural voices (on this PC)";
    const auto = el("option", null, "Automatic \u2014 each character's own voice");
    auto.value = "auto";
    g0.append(auto);
    sel.append(g0);
    for (const [gender, label] of [["female", "Female"], ["male", "Male"]]) {
      const g = el("optgroup");
      g.label = label;
      for (const v of nat.voices.filter(x => x.gender === gender)) {
        const o = el("option", null, `${v.name} (${v.accent} ${gender})`);
        o.value = v.id;
        g.append(o);
      }
      sel.append(g);
    }
  }
  if (vs.length) {
    const g = el("optgroup");
    g.label = "Windows voices";
    for (const v of vs) {
      const o = el("option", null, `${v.name} (${v.lang})`);
      o.value = v.name;
      g.append(o);
    }
    sel.append(g);
  }
  if (naturalOn()) sel.value = V.prefs.voice || "auto";
  else { const cur = pickVoice(); if (cur) sel.value = cur.name; else if (nat) sel.value = "auto"; }
  const any = vs.length || nat;
  sel.disabled = !any;
  $("#v-test").disabled = !any;
  $("#nv-box").hidden = !(V.nat && V.nat.library && !V.nat.installed);
  $("#v-info").textContent = any ? "" : "No voices were found on this PC. Windows Settings > Time & Language > Speech lets you add one.";
  $("#v-rate").value = V.prefs.rate;
  $("#v-rate-val").textContent = Number(V.prefs.rate).toFixed(1);
}

function onVoice(ev) {
  const input = $("#input");
  const mic = $("#mic");
  const join = t => (V.base ? V.base + " " : "") + t;
  if (ev.state === "listening") {
    V.listening = true;
    mic.classList.add("on");
    mic.title = "Listening\u2026 tap to stop";
    input.placeholder = "Listening\u2026 speak now";
    if (!S.caring) setMood("listening");
    return;
  }
  if (ev.state === "partial") { input.value = join(ev.text); autosize(); return; }
  V.listening = false;
  mic.classList.remove("on");
  mic.title = "Talk instead of typing (offline)";
  input.placeholder = `Message ${S.character.name}\u2026`;
  if (!S.caring && !S.busy) setMood("idle");
  if (ev.state === "final") {
    input.value = join(ev.text);
    autosize();
    input.focus();
    toast("Check the words, then press Enter to send");
  } else if (ev.state === "error") {
    input.value = V.base;
    addNote(ev.text, true);
  } else {
    input.value = V.base;
    toast("I didn't catch that. Tap the mic to try again");
  }
}

/* ------------------------------------------------------------------ chat */

function buildChat() {
  $("#send").append(icon("send"));
  $("#btn-new").append(icon("plus"));
  $("#btn-character").append(icon("user"));
  $("#btn-new").addEventListener("click", newConversation);
  $("#btn-character").addEventListener("click", openCharacterPicker);
  $("#top-avatar").addEventListener("click", openCharacterPicker);
  $(".topbar .who").addEventListener("click", openCharacterPicker);
  $("#top-avatar").title = $(".topbar .who").title = "Change character";
  const input = $("#input");
  input.addEventListener("input", autosize);
  input.addEventListener("input", () => {
    if (!S.busy && !S.caring) setMood(input.value.trim() ? "listening" : "idle");
  });
  input.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
  });
  $("#send").addEventListener("click", () => send());
}

function autosize() {
  const i = $("#input");
  i.style.height = "auto";
  i.style.height = Math.min(i.scrollHeight, 160) + "px";
}

function scrollDown(force) {
  const m = $("#messages");
  const near = m.scrollHeight - m.scrollTop - m.clientHeight < 140;
  if (force || near) m.scrollTop = m.scrollHeight;
}

function setRich(node, text) {
  // Safe tiny formatter: **bold** only, everything else as plain text.
  node.textContent = "";
  for (const part of String(text).split(/(\*\*[^*\n]+\*\*)/g)) {
    if (/^\*\*[^*\n]+\*\*$/.test(part)) node.append(el("strong", null, part.slice(2, -2)));
    else if (part) node.append(document.createTextNode(part));
  }
}

function clock() {
  return new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

function addMessage(kind, text, who) {
  who = who || S.character;
  const row = el("div", "msg " + kind);
  // Messages in a row from the same side are grouped, like in a messaging app.
  const prev = $("#messages").lastElementChild;
  const side = kind === "user" ? "user" : "assistant";
  if (prev && prev.classList.contains("msg") && prev.classList.contains(side === "user" ? "user" : "assistant")) row.classList.add("cont");
  if (kind === "typing" && prev && prev.classList.contains("assistant")) row.classList.add("cont");
  const bubble = el("div", "bubble");
  if (kind !== "user") {
    const face = makeFace(who);
    if (kind === "typing") face.dataset.mood = "thinking";
    row.append(face);
  }
  const body = el("div", "body");
  bubble.append(body);
  if (kind === "typing") {
    const dots = el("span", "typing-dots");
    dots.append(el("i"), el("i"), el("i"));
    body.append(dots);
  } else {
    setRich(body, text);
    bubble.append(el("div", "time", clock()));
  }
  row.append(bubble);
  $("#messages").append(row);
  scrollDown(true);
  return { row, body, text: text || "" };
}

/* Clear, bold notice that the companion is a computer program, at the start of each
   session and again every 3 hours of continued use (New York's AI companion law asks
   for this; it is good practice everywhere). After 3 hours it also suggests a break. */
const AI_NOTICE_MS = 3 * 60 * 60 * 1000;
function addAiNotice(longSession) {
  const name = (S.character && S.character.name) || "Haven";
  const box = el("div", "ai-notice");
  box.append(el("div", "caps", `${name} is a computer program and not a human being. It is unable to feel human emotion.`));
  if (longSession) box.append(el("div", null, "You've been chatting for a while. How about a short break? Stretch, have some water, or step outside for a few minutes."));
  $("#messages").append(box);
  S.aiNoticeAt = Date.now();
  scrollDown(true);
}

function checkAiNotice() {
  if (S.locked || $("#app").hidden || !S.aiNoticeAt) return;
  if (Date.now() - S.aiNoticeAt >= AI_NOTICE_MS) addAiNotice(true);
}

function addNote(text, warn) {
  $("#messages").append(el("div", "note" + (warn ? " warn" : ""), text));
  scrollDown(true);
}

function crisisCard(text) {
  const card = el("div", "crisis");
  const h = el("h3");
  h.append(el("span", "sym", "\u2665"), el("span", null, "You're not alone"));
  card.append(h, el("div", null, text));
  const plan = el("button", "btn", S.state && S.state.has_safety_plan ? "Open my safety plan" : "Make a safety plan");
  plan.addEventListener("click", openSafetyPlan);
  card.append(plan);
  return card;
}

function supportCard(text) {
  const card = el("div", "support");
  card.append(el("h3", null, "Support for you"), el("div", null, text));
  return card;
}

function insertSupport(text) {
  S.caring = true;
  setMood("caring");
  const card = supportCard(text);
  if (S.typing) $("#messages").insertBefore(card, S.typing.row);
  else $("#messages").append(card);
  scrollDown(true);
}

function timeHello() {
  const h = new Date().getHours();
  if (h >= 5 && h < 12) return "Good morning \u2600\ufe0f";
  if (h >= 12 && h < 17) return "Good afternoon \ud83c\udf24\ufe0f";
  if (h >= 17 && h < 22) return "Good evening \ud83c\udf19";
  return "Hey, it's late \ud83c\udf19 I'm here.";
}

function greet() {
  $("#messages").textContent = "";
  $("#messages").append(el("div", "day", "Today"));
  addAiNotice(false);
  addNote(S.state.privacy_note.replace("{name}", S.character.name));
  if (S.state.followup) {
    addNote("Last time things felt really hard. How are you doing today? Your safety plan and helplines are under Get help.", true);
  }
  addMessage("assistant", timeHello());
  addMessage("assistant", S.character.greeting);
  S.caring = false;
  setMood("happy", 1800);
  showChips(true);
}

function openCharacterPicker() {
  if (S.busy) { toast("Wait for the reply to finish first"); return; }
  openModal(card => {
    card.append(el("h3", null, "Who would you like to talk to?"),
                el("p", "muted", "The character changes how Haven talks. Safety rules and crisis help always stay the same."));
    const grid = el("div", "grid picker-grid");
    for (const c of S.state.presets) {
      const item = el("div", "card pick" + (S.character.id === c.id ? " selected" : ""));
      const txt = el("div");
      txt.append(el("div", "t", c.name), el("div", "d", c.tagline));
      item.append(makeFace(c, "xl"), txt);
      item.addEventListener("click", async () => {
        $("#modal").hidden = true;
        await chooseCharacter({ id: c.id });
      });
      grid.append(item);
    }
    if (S.character.id === "custom") {
      const item = el("div", "card pick selected");
      const txt = el("div");
      txt.append(el("div", "t", S.character.name), el("div", "d", "Your own character"));
      item.append(makeFace(S.character, "lg"), txt);
      item.addEventListener("click", () => { $("#modal").hidden = true; });
      grid.append(item);
    }
    card.append(grid);
    const actions = el("div", "modal-actions");
    if (!S.state.teen) {
      const own = el("button", "btn", "Create your own\u2026");
      own.onclick = () => {
        $("#modal").hidden = true;
        showView("settings");
        setTimeout(() => { $("#custom-card").scrollIntoView({ behavior: "smooth" }); $("#custom-name").focus(); }, 300);
      };
      actions.append(own);
    }
    const close = el("button", "btn primary", "Close");
    close.onclick = () => { $("#modal").hidden = true; };
    actions.append(close);
    card.append(actions);
  });
}

function showChips(show) {
  const box = $("#chips");
  box.textContent = "";
  if (!show) return;
  SUGGESTIONS.forEach((s, i) => {
    const c = el("button", "chip", s);
    c.style.animationDelay = (i * 60) + "ms";
    c.addEventListener("click", () => send(s));
    box.append(c);
  });
}

async function send(override) {
  if (S.busy) return;
  const input = $("#input");
  const text = (override != null ? override : input.value).trim();
  if (!text) return;
  input.value = "";
  autosize();
  showChips(false);
  S.caring = false;
  stopSpeaking();
  addMessage("user", text);
  // Asked whether it's an AI or a person: the app always answers plainly too.
  S.askedIfAi = /\b(are|r)\s+(you|u)\s+(an?\s+)?(real|human|person|bot|robot|ai|machine|computer|alive)\b|\b(is this|am i talking to)\s+(an?\s+)?(real|human|person|bot|robot|ai|machine)\b/i.test(text);
  setMood("thinking");
  S.typing = null;
  S.reply = null;
  setBusy(true);
  // A short "reading" pause before the typing dots, like a person picking up their phone.
  setTimeout(() => { if (S.busy && !S.reply && !S.typing) S.typing = addMessage("typing", ""); }, 450);
  const r = await API.send(text);
  if (r && r.error) { endReply(); addNote(r.error, true); setBusy(false); }
}

function setBusy(b) {
  S.busy = b;
  $("#send").disabled = b;
  const sub = $("#top-sub");
  if (b) {
    if (!sub.classList.contains("typing")) S.subText = sub.textContent;
    sub.textContent = "typing\u2026";
    sub.classList.add("typing");
  } else if (sub.classList.contains("typing")) {
    sub.classList.remove("typing");
    sub.textContent = S.subText || "";
  }
}

/* Long replies arrive as a few short bubbles, the way people text. */
function splitReply(r) {
  const parts = r.text.trim().split(/\n\s*\n/).map(p => p.trim()).filter(Boolean);
  if (parts.length < 2 || parts.length > 5) return;
  setRich(r.body, parts[0]);
  let after = r.row;
  for (const p of parts.slice(1)) {
    const m = addMessage("assistant", p);
    m.row.classList.add("cont");
    after.after(m.row);
    after = m.row;
  }
}

function takeTyping() {
  if (S.typing) {
    S.reply = S.typing;
    S.typing = null;
    S.reply.row.className = "msg assistant" + (S.reply.row.classList.contains("cont") ? " cont" : "");
    S.reply.body.textContent = "";
    S.reply.body.parentNode.append(el("div", "time", clock()));
    S.reply.text = "";
    const f = S.reply.row.querySelector(".face");
    if (f) f.dataset.mood = "idle";
  }
  if (!S.caring) setMood("talking");
}

function streamToken(t) {
  takeTyping();
  if (!S.reply) S.reply = addMessage("assistant", "");
  S.reply.text += t;
  setRich(S.reply.body, S.reply.text.replace(/^\s+/, ""));
  scrollDown();
}

function replaceReply(t) {
  takeTyping();
  if (!S.reply) S.reply = addMessage("assistant", "");
  S.reply.text = t;
  setRich(S.reply.body, t);
}

function endReply() {
  if (S.typing) { S.typing.row.remove(); S.typing = null; }
  if (S.reply && S.reply.text.trim()) {
    const full = S.reply.text;
    splitReply(S.reply);
    speak(full);
  }
  if (S.askedIfAi) {
    S.askedIfAi = false;
    addNote(`${S.character.name} is an AI computer program, not a human.`);
  }
  if (S.reply || S.busy) {
    if (S.caring) setMood("caring");
    else setMood("happy", 2600);
  }
  S.reply = null;
}

function insertCrisis(text) {
  S.caring = true;
  setMood("caring");
  const card = crisisCard(text);
  speak("You're not alone. " + text);
  if (S.typing) $("#messages").insertBefore(card, S.typing.row);
  else $("#messages").append(card);
  scrollDown(true);
}

/* First-run setup: walks a new user through installing Ollama and downloading the model.
   Every action is one fixed word sent to the Python side. */
function setupButton(label, action, primary) {
  const b = el("button", "btn" + (primary ? " primary" : ""), label);
  b.addEventListener("click", async () => {
    b.disabled = true;
    try {
      const r = await API.setup(action);
      if (r && r.error) toast(r.error);
      if (action === "download_page") toast("Opened the Ollama download page in your browser");
    } catch (e) { toast("Something went wrong. Please try again."); }
    setTimeout(() => { b.disabled = false; }, 1500);
  });
  return b;
}

const SETUP_STEPS = {
  no_engine: ["Set up Haven's AI (one time)",
    "1. Click \u201cGet Ollama\u201d and install it (free, about 1 GB).\n2. Come back here and click \u201cCheck again\u201d."],
  not_running: ["Start the AI engine", "Ollama is installed but switched off."],
  no_model: ["Almost ready", "This needs internet once. After that Haven works fully offline."],
};

function setStatus(ev) {
  const ok = !!ev.ok;
  S.aiReady = ok;
  $("#status-dot").className = "dot " + (ok ? "ok" : "bad");
  const subText = ok ? "Private · running on this computer"
    : (ev.working ? "Starting the local AI\u2026" : "Local AI not ready");
  if ($("#top-sub").classList.contains("typing")) S.subText = subText;
  else $("#top-sub").textContent = subText;
  const b = $("#banner");
  b.hidden = ok;
  b.textContent = "";
  if (ok) {
    if (S.setupShown) toast("All set! Haven's AI is ready.");
    S.setupShown = false;
    return;
  }
  S.setupShown = true;
  b.className = "banner setup";
  const step = SETUP_STEPS[ev.stage];
  b.append(el("h3", null, step ? step[0] : "The local AI isn't ready"), el("div", "setup-text", ev.text || ""));
  if (step) b.append(el("div", "setup-hint", step[1]));
  if (ev.working) { b.append(el("div", "setup-hint", "Please wait a few seconds\u2026")); return; }
  const row = el("div", "setup-actions");
  if (ev.stage === "no_engine") row.append(setupButton("Get Ollama", "download_page", true));
  if (ev.stage === "not_running") row.append(setupButton("Start the AI engine", "start", true));
  if (ev.stage === "no_model") row.append(setupButton("Download the AI model", "pull", true));
  row.append(setupButton("Check again", "check"));
  b.append(row);
}

function setupProgress(ev) {
  const b = $("#banner");
  if (b.hidden) return;
  let box = $(".setup-progress", b);
  if (!box) {
    const row = $(".setup-actions", b);
    if (row) row.hidden = true;
    box = el("div", "setup-progress");
    const bar = el("div", "bar"), fill = el("div", "fill");
    bar.append(fill);
    box.append(bar, el("div", "setup-hint"));
    b.append(box);
  }
  if (ev.error) {
    box.remove();
    const row = $(".setup-actions", b);
    if (row) row.hidden = false;
    toast(ev.error);
    return;
  }
  const pct = Math.max(0, Math.min(100, Number(ev.percent) || 0));
  $(".fill", box).style.width = pct + "%";
  $(".setup-hint", box).textContent = pct + "%  \u00b7  " + (ev.text || "");
}

function handleEvent(ev) {
  switch (ev.type) {
    case "status": setStatus(ev); break;
    case "setup": setupProgress(ev); break;
    case "crisis": insertCrisis(ev.text); break;
    case "support": insertSupport(ev.text); break;
    case "token": streamToken(ev.text); break;
    case "replace": replaceReply(ev.text); break;
    case "done": endReply(); break;
    case "error": endReply(); addNote(ev.text, true); break;
    case "finished": endReply(); setBusy(false); break;
    case "voice": onVoice(ev); break;
    case "audio": onAudio(ev); break;
    case "voicedl": onVoiceDownload(ev); break;
  }
}

function startPolling() {
  if (S.polling) return;
  S.polling = true;
  const tick = async () => {
    try {
      const events = await API.poll();
      for (const ev of events) handleEvent(ev);
    } catch (e) { /* keep polling */ }
    setTimeout(tick, S.busy ? 60 : 250);
  };
  tick();
}

async function newConversation() {
  if (S.busy) return;
  stopSpeaking();
  await API.new_conversation();
  greet();
  toast("New conversation started");
}

/* --------------------------------------------------------------- modals */

function openModal(build, locked) {
  const m = $("#modal"), card = $("#modal-card");
  card.textContent = "";
  build(card);
  m.hidden = false;
  const close = () => { if (!locked) m.hidden = true; };
  m.onclick = e => { if (e.target === m) close(); };
  document.onkeydown = e => { if (e.key === "Escape") close(); };
  return () => { m.hidden = true; };
}

async function openSafetyPlan() {
  closePlayer();
  const r = await API.get_safety_plan();
  if (r.error) { toast(r.error); return; }
  openModal(card => {
    card.append(el("h3", null, "My safety plan"),
      el("p", "muted", "A plan for hard moments, based on the Stanley-Brown method used by clinicians. Fill it in when you feel okay, so it's ready when you need it. One item per line. It's encrypted on this computer. Consider sharing it with someone you trust."));
    const fields = {};
    for (const step of r.steps) {
      const box = el("div", "plan-step");
      const t = el("textarea", "field");
      t.maxLength = 1800;
      t.value = (r.plan[step.key] || []).join("\n");
      t.dataset.key = step.key;
      fields[step.key] = t;
      box.append(el("label", "lbl", step.title), el("div", "h", step.hint), t);
      card.append(box);
    }
    card.append(el("div", "crisis", (S.state.teen ? S.state.youth_helplines + "\n\n" : "") + S.state.helplines));
    const actions = el("div", "modal-actions");
    const close = el("button", "btn", "Close");
    close.onclick = () => { $("#modal").hidden = true; };
    const save = el("button", "btn primary", "Save plan");
    save.onclick = async () => {
      const plan = {};
      for (const k in fields) plan[k] = fields[k].value.split("\n").map(x => x.trim()).filter(Boolean);
      const res = await API.save_safety_plan(plan);
      if (res.error) { toast(res.error); return; }
      S.state.has_safety_plan = Object.values(res.plan).some(v => v.length);
      $("#modal").hidden = true;
      toast("Safety plan saved");
    };
    actions.append(close, save);
    card.append(actions);
  });
}

function confirmModal(title, text, okLabel, danger) {
  return new Promise(resolve => {
    const close = openModal(card => {
      card.append(el("h3", null, title), el("p", "muted", text));
      const actions = el("div", "modal-actions");
      const no = el("button", "btn", "Cancel");
      const yes = el("button", "btn " + (danger ? "danger" : "primary"), okLabel);
      no.onclick = () => { close(); resolve(false); };
      yes.onclick = () => { close(); resolve(true); };
      actions.append(no, yes);
      card.append(actions);
    });
  });
}

function showHelp() {
  openModal(card => {
    const h = el("h3");
    h.append(el("span", "sym", "♥ "), el("span", null, "Get help now"));
    card.append(h,
      el("p", null, "If you are in danger or thinking about ending your life, please reach out now. You deserve support from a real person."),
      el("div", "crisis", (S.state.teen ? S.state.youth_helplines + "\n\n" : "") + S.state.helplines),
      el("p", "muted", "You can also tell someone you trust how you're feeling."));
    const actions = el("div", "modal-actions");
    const plan = el("button", "btn", S.state.has_safety_plan ? "My safety plan" : "Make a safety plan");
    plan.onclick = openSafetyPlan;
    const ok = el("button", "btn primary", "Close");
    ok.onclick = () => { $("#modal").hidden = true; };
    actions.append(plan, ok);
    card.append(actions);
  });
}

/* ---------------------------------------------------------------- player */
/* One step-by-step player for exercises and questionnaires. */

const P = { steps: [], i: 0, timers: [], answers: [], onNext: null, ex: null };

function setupPlayer() {
  $("#pl-close").addEventListener("click", closePlayer);
  $("#pl-back").addEventListener("click", () => { if (P.i > 0) { P.i--; renderStep(); } });
  $("#pl-next").addEventListener("click", nextStep);
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !$("#player").hidden) closePlayer(); });
}

function clearTimers() {
  P.timers.forEach(t => { clearTimeout(t); clearInterval(t); });
  P.timers = [];
}

function openPlayer(kind, title, steps) {
  P.steps = steps; P.i = 0; P.answers = [];
  $("#pl-kind").textContent = kind;
  $("#pl-title").textContent = title;
  $("#pl-crisis").textContent = "";
  $("#player").hidden = false;
  renderStep();
}

function closePlayer() {
  clearTimers();
  $("#player").hidden = true;
  P.steps = [];
}

function renderStep() {
  clearTimers();
  const step = P.steps[P.i], body = $("#pl-body");
  body.textContent = "";
  body.style.animation = "none"; void body.offsetWidth; body.style.animation = "";
  $("#pl-progress").style.width = Math.round((P.i + 1) / P.steps.length * 100) + "%";
  $("#pl-back").style.visibility = P.i > 0 && !step.noBack ? "visible" : "hidden";
  const next = $("#pl-next");
  next.textContent = step.nextLabel || (P.i === P.steps.length - 1 ? "Done" : "Next");
  next.disabled = false;
  step.render(body, step);
}

async function nextStep() {
  const step = P.steps[P.i];
  if (step.check) {
    const ok = await step.check(step);
    if (ok === false) return;
  }
  if (P.i >= P.steps.length - 1) { closePlayer(); return; }
  P.i++;
  renderStep();
}

async function crisisCheck(text) {
  if (!text || !text.trim()) return;
  const r = await API.safety_check(text);
  if (r && r.crisis) {
    const box = $("#pl-crisis");
    box.textContent = "";
    box.append(crisisCard(r.crisis));
  }
}

/* -- step builders -- */

function textStep(text) {
  return { render: b => b.append(el("div", "pl-text", text)) };
}

function inputStep(s) {
  const step = {
    value: "",
    render: (b, st) => {
      b.append(el("div", "pl-text", s.text));
      const t = el("textarea", "field");
      t.maxLength = 2000;
      t.placeholder = s.placeholder || "";
      t.value = st.value;
      t.addEventListener("input", () => { st.value = t.value; });
      b.append(t, el("div", "credit", "Not saved. Only you see this."));
      setTimeout(() => t.focus(), 50);
    },
    check: st => crisisCheck(st.value),
  };
  return step;
}

function ratingStep(s) {
  return {
    value: 5,
    render: (b, st) => {
      b.append(el("div", "pl-text", s.text));
      const v = el("div", "rating-val", String(st.value));
      const r = el("input", "rating");
      r.type = "range"; r.min = 0; r.max = 10; r.value = st.value;
      r.addEventListener("input", () => { st.value = +r.value; v.textContent = r.value; });
      const lab = el("div", "scale-labels");
      lab.append(el("span", null, s.low), el("span", null, s.high));
      b.append(v, r, lab);
    },
  };
}

function ringSvg() {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 130 130");
  svg.setAttribute("class", "ring");
  const mk = (cls) => { const c = document.createElementNS(NS, "circle"); c.setAttribute("cx", 65); c.setAttribute("cy", 65); c.setAttribute("r", 56); c.setAttribute("class", cls); return c; };
  const bg = mk("bg"), fg = mk("fg");
  const C = 2 * Math.PI * 56;
  fg.setAttribute("stroke-dasharray", C);
  fg.setAttribute("stroke-dashoffset", 0);
  const t = document.createElementNS(NS, "text");
  t.setAttribute("x", 65); t.setAttribute("y", 65);
  svg.append(bg, fg, t);
  return { svg, fg, t, C };
}

function timerStep(s) {
  return {
    render: b => {
      b.append(el("div", "pl-text", s.text));
      const wrap = el("div", "timer");
      const ring = ringSvg();
      let left = s.seconds;
      ring.t.textContent = left;
      const note = el("div", "breath-time", "Take your time. You can tap Next whenever you're ready.");
      wrap.append(ring.svg, note);
      b.append(wrap);
      const iv = setInterval(() => {
        left--;
        ring.t.textContent = Math.max(left, 0);
        ring.fg.setAttribute("stroke-dashoffset", ring.C * (1 - Math.max(left, 0) / s.seconds));
        if (left <= 0) { clearInterval(iv); note.textContent = "Done. Tap Next when you're ready."; }
      }, 1000);
      P.timers.push(iv);
    },
  };
}

function breathStep(s) {
  return {
    render: b => {
      const prompt = el("div", "pl-text", "How long would you like to breathe?");
      b.append(prompt);
      const row = el("div", "row");
      const wrap = el("div", "breath-wrap");
      const scene = el("div", "breath-scene");
      const circle = el("div", "breath", "Ready");
      scene.append(el("i", "halo h2"), el("i", "halo h1"), circle);
      const time = el("div", "breath-time", "");
      wrap.append(scene, time);
      for (const m of s.choices) {
        const btn = el("button", "btn", `${m} min`);
        btn.addEventListener("click", () => {
          row.hidden = true;
          prompt.textContent = "Follow the circle: in through the nose, a little more, then slowly out.";
          startBreath(circle, time, m * 60);
        });
        row.append(btn);
      }
      b.append(row, wrap);
    },
  };
}

function startBreath(circle, time, total) {
  clearTimers();
  const phases = [["Breathe in", 2500, 1.0], ["…a little more", 1000, 1.1], ["Slowly out", 6000, 0.72]];
  const end = Date.now() + total * 1000;
  let k = 0;
  const step = () => {
    if (Date.now() >= end) {
      circle.style.transitionDuration = "1.5s";
      circle.style.transform = "scale(.85)";
      circle.textContent = "Well done";
      time.textContent = "Notice how you feel. Tap Next.";
      return;
    }
    const [label, ms, scale] = phases[k % phases.length];
    circle.textContent = label;
    circle.style.transitionDuration = ms + "ms";
    circle.style.transform = `scale(${scale})`;
    k++;
    P.timers.push(setTimeout(step, ms));
  };
  const tick = () => {
    const left = Math.max(0, Math.round((end - Date.now()) / 1000));
    time.textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")} left`;
  };
  tick();
  P.timers.push(setInterval(tick, 1000));
  step();
}

function chooseStep(s) {
  return {
    chosen: [],
    render: (b, st) => {
      b.append(el("div", "pl-text", s.text));
      const box = el("div", "opt-chips");
      for (const o of s.options) {
        const c = el("button", "opt-chip" + (st.chosen.includes(o) ? " on" : ""), o);
        c.addEventListener("click", () => {
          if (st.chosen.includes(o)) st.chosen = st.chosen.filter(x => x !== o);
          else if (st.chosen.length < s.max) st.chosen.push(o);
          else { toast(`Pick up to ${s.max}`); return; }
          c.classList.toggle("on");
        });
        box.append(c);
      }
      b.append(box);
    },
  };
}

function buildSteps(ex) {
  const map = { text: s => textStep(s.text), input: inputStep, rating: ratingStep, timer: timerStep,
                breath: breathStep, choose: chooseStep };
  const steps = ex.steps.map(s => map[s.type](s));
  const finish = {
    helpful: null, nextLabel: "Finish",
    render: (b, st) => {
      b.append(el("div", "pl-text", "How helpful was this?"));
      const row = el("div", "helpful");
      for (let n = 1; n <= 5; n++) {
        const btn = el("button", st.helpful === n ? "on" : "", String(n));
        btn.addEventListener("click", () => { st.helpful = n; [...row.children].forEach((x, k) => x.classList.toggle("on", k + 1 === n)); });
        row.append(btn);
      }
      const lab = el("div", "scale-labels");
      lab.append(el("span", null, "1 = not really"), el("span", null, "5 = very"));
      b.append(row, lab, el("div", "credit", "Only the fact that you practiced and this rating are saved, encrypted."));
    },
    check: async st => {
      const r = await API.complete_exercise(ex.id, st.helpful);
      if (r.error) { toast(r.error); return false; }
      P.result = r;
      S.stats = r.stats;
    },
  };
  const done = {
    noBack: true, nextLabel: "Done",
    render: b => {
      const r = P.result, c = el("div", "celebrate");
      c.append(el("div", "big", String(r.count)),
               el("div", "pl-text", r.count === 1 ? `First ${ex.title} session!` : `${ex.title} sessions so far`),
               el("div", "kind", `Level: ${r.level}`),
               el("div", "muted", r.stats.streak > 1 ? `${r.stats.streak}-day practice streak. Each session strengthens this skill's brain pathways.`
                                                      : "Each session strengthens this skill's brain pathways. Missing a day is fine. What matters is coming back."));
      b.append(c);
      loadPractice();
    },
  };
  return [...steps, finish, done];
}

/* -------------------------------------------------------------- practice */

/* 3D tilt: cards lean toward the mouse with a soft light glare. Off when the PC asks for reduced motion. */
const REDUCED_MOTION = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
function addTilt(card, max) {
  card.classList.add("tilt");
  if (REDUCED_MOTION) return card;
  const deg = max || 9;
  card.addEventListener("pointermove", e => {
    const r = card.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
    card.style.transform = `perspective(900px) rotateX(${((0.5 - y) * deg).toFixed(2)}deg) rotateY(${((x - 0.5) * deg * 1.2).toFixed(2)}deg) translateY(-4px)`;
    card.style.setProperty("--mx", (x * 100).toFixed(1) + "%");
    card.style.setProperty("--my", (y * 100).toFixed(1) + "%");
  });
  card.addEventListener("pointerleave", () => { card.style.transform = ""; });
  return card;
}

const KINDS = {
  "Breathing": ["#1FA3A3", "wind"], "Grounding": ["#3FA35B", "leaf"], "CBT": ["#3B82D6", "learn"],
  "ACT": ["#8B5CF6", "compass"], "Behavioral activation": ["#E8803A", "flame"], "DBT": ["#D6457A", "pause"],
  "Body": ["#C99A2E", "user"], "Self-compassion": ["#E0607E", "help"], "Mindfulness": ["#14A3C7", "sparkle"],
  "Problem solving": ["#5B6BD6", "checkin"], "Exposure": ["#D9534F", "ladder"], "Positive action": ["#E0A526", "mood"],
};

async function buildPractice() {
  S.exercises = await API.exercises();
  await loadPractice();
}

async function loadPractice() {
  S.stats = await API.practice_stats();
  const st = S.stats, box = $("#practice-stats");
  box.textContent = "";
  const stat = (n, l, ic) => {
    const d = el("div", "stat");
    const ico = el("div", "stat-ico");
    ico.append(icon(ic));
    const txt = el("div");
    txt.append(el("div", "n", String(n)), el("div", "l", l));
    d.append(ico, txt);
    return d;
  };
  box.append(stat(st.streak, st.today ? "day streak (done today)" : "day streak", "flame"),
             stat(st.total, "practice sessions", "check"), stat(st.best, "best streak", "trophy"));
  const grid = $("#ex-grid");
  grid.textContent = "";
  S.exercises.forEach((ex, i) => {
    const count = st.counts[ex.id] || 0;
    const c = el("div", "card ex-card");
    const [hue, ic] = KINDS[ex.kind] || ["#3F7468", "practice"];
    c.style.setProperty("--hue", hue);
    c.style.animationDelay = Math.min(i * 35, 420) + "ms";
    const meta = el("div", "ex-meta");
    const dots = el("span", "dots");
    const filled = count === 0 ? 0 : count < 3 ? 1 : count < 10 ? 2 : 3;   // Learning, Practicing, Automatic
    for (let k = 0; k < 3; k++) dots.append(el("i", k < filled ? "on" : ""));
    meta.append(el("span", null, `${ex.minutes} min · ${st.levels[ex.id]}${count ? " · " + count + "×" : ""}`), dots);
    const top = el("div", "ex-top");
    const ib = el("div", "ex-ico");
    ib.append(icon(ic));
    const play = el("div", "ex-play");
    play.append(icon("play"));
    top.append(ib, play);
    c.append(top, el("span", "kind", ex.kind), el("div", "t", ex.title), el("div", "d", ex.why), meta);
    c.addEventListener("click", () => openPlayer(ex.kind, ex.title, buildSteps(ex)));
    addTilt(c);
    grid.append(c);
  });
}

/* --------------------------------------------------------------- check-in */

const HABITS = [["sleep", "Slept well"], ["move", "Moved my body"], ["daylight", "Got daylight"],
                ["connect", "Connected with someone"], ["nature", "Time in nature"]];

function buildCheckin() {
  const box = $("#scores");
  for (let i = 1; i <= 10; i++) {
    const b = el("button", "score", String(i));
    b.style.background = SCORE_COLORS[i - 1];
    b.addEventListener("click", () => selectScore(i));
    box.append(b);
  }
  selectScore(5);
  S.habits = new Set();
  const hb = $("#habits");
  for (const [id, label] of HABITS) {
    const b = el("button", "habit", label);
    b.addEventListener("click", () => {
      if (S.habits.has(id)) S.habits.delete(id); else S.habits.add(id);
      b.classList.toggle("on");
    });
    hb.append(b);
  }
  $("#mood-save").addEventListener("click", async () => {
    const note = $("#mood-note").value.trim();
    const r = await API.add_mood(S.score, note, [...S.habits]);
    if (r.error) { toast(r.error); return; }
    $("#mood-note").value = "";
    S.habits.clear();
    [...hb.children].forEach(b => b.classList.remove("on"));
    toast("Check-in saved");
    loadCheckin();
  });
}

function selectScore(i) {
  S.score = i;
  [...$("#scores").children].forEach((b, k) => b.classList.toggle("selected", k + 1 === i));
}

async function loadCheckin() {
  const [entries, ins, qs] = await Promise.all([API.moods(), API.insights(), API.questionnaires()]);
  drawChart(entries.slice(0, 30).reverse());
  const list = $("#entries");
  list.textContent = "";
  if (!entries.length) list.append(el("p", "empty", "No check-ins yet. Your first one takes ten seconds."));
  const labels = Object.fromEntries(HABITS);
  for (const e of entries.slice(0, 12)) {
    const row = el("div", "card entry");
    const s = el("div", "s", String(e.score));
    s.style.background = SCORE_COLORS[e.score - 1];
    const txt = el("div");
    const extra = (e.habits || []).map(h => labels[h]).filter(Boolean).join(" · ");
    txt.append(el("div", "w", new Date(e.ts * 1000).toLocaleString([], { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })),
               el("div", null, e.note || (extra ? "" : "\u2014")));
    if (extra) txt.append(el("div", "w", extra));
    row.append(s, txt);
    list.append(row);
  }
  const insBox = $("#insights");
  insBox.textContent = "";
  if (!ins.length) {
    insBox.append(el("p", "muted", "Keep checking in and ticking what you did each day. After a few entries, Haven will show you what seems to help your mood."));
  }
  for (const i of ins) {
    const d = el("div", "ins " + i.tone);
    d.append(el("span", "b"), el("span", null, i.text));
    insBox.append(d);
  }
  const recent = entries.slice(0, 7);
  $("#insight").textContent = recent.length >= 3
    ? `Average of your last ${recent.length} check-ins: ${(recent.reduce((x, e) => x + e.score, 0) / recent.length).toFixed(1)}`
    : "Add a few check-ins to see your trend.";
  renderQuestionnaires(qs);
}

function renderQuestionnaires(qs) {
  const grid = $("#q-grid");
  grid.textContent = "";
  for (const q of qs) {
    const c = addTilt(el("div", "card q-card"), 6);
    if (q.next.due) c.append(el("span", "due", q.next.last ? "Due for a check" : "Not done yet"));
    c.append(el("div", "t", q.title), el("div", "d", q.about));
    if (q.next.last) {
      c.append(el("div", "q-last", `Last: ${q.next.last.total} on ${new Date(q.next.last.ts * 1000).toLocaleDateString()}`));
    }
    const b = el("button", "btn primary", q.next.last ? "Check again" : "Start (2 minutes)");
    b.addEventListener("click", () => startQuestionnaire(q));
    c.append(b);
    grid.append(c);
  }
}

function startQuestionnaire(q) {
  const answers = new Array(q.items.length).fill(null);
  const intro = {
    render: b => {
      b.append(el("div", "pl-text", q.about),
               el("p", "muted", "Answer for the last two weeks. There are no right or wrong answers. This is a screening to help you notice changes, not a diagnosis. Your answers are encrypted on this computer."),
               el("div", "credit", q.credit));
    },
    nextLabel: "Start",
  };
  const items = q.items.map((text, k) => ({
    render: b => {
      b.append(el("div", "q-stem", `${k + 1} of ${q.items.length} · ${q.stem}`), el("div", "pl-text", text));
      const box = el("div", "answers");
      for (const o of q.options) {
        const btn = el("button", "answer" + (answers[k] === o.value ? " on" : ""), o.label);
        btn.addEventListener("click", () => {
          clearTimers();   // a double tap must not skip the next question
          answers[k] = o.value;
          [...box.children].forEach(x => x.classList.remove("on"));
          btn.classList.add("on");
          $("#pl-next").disabled = false;
          P.timers.push(setTimeout(nextStep, 260));
        });
        box.append(btn);
      }
      b.append(box);
      $("#pl-next").disabled = answers[k] === null;
    },
    check: () => answers[k] !== null,
    nextLabel: k === q.items.length - 1 ? "See result" : "Next",
  }));
  items[items.length - 1].check = async () => {
    if (answers.includes(null)) return false;
    const r = await API.submit_checkin(q.id, answers);
    if (r.error) { toast(r.error); return false; }
    P.result = r;
  };
  const result = {
    noBack: true, nextLabel: "Done",
    render: b => {
      const r = P.result;
      const pct = r.percent != null ? r.percent : Math.round(r.total / r.max * 100);
      const good = r.higher_is === "better" ? pct >= 50 : r.total < 10;
      b.append(el("div", "pl-text", r.percent != null ? `${r.percent} / 100 · ${r.band}` : `${r.total} / ${r.max} · ${r.band}`));
      const bar = el("div", "result-bar"), fill = el("span");
      fill.style.background = good ? "#22A06B" : "#E8A317";
      bar.append(fill);
      b.append(bar, el("p", null, r.message));
      if (r.crisis_text) b.append(crisisCard(r.crisis_text));
      setTimeout(() => { fill.style.width = Math.max(4, pct) + "%"; }, 50);
      loadCheckin();
    },
  };
  openPlayer("Self-check", q.title, [intro, ...items, result]);
}

function drawChart(points) {
  const svg = $("#chart"), NS = "http://www.w3.org/2000/svg";
  svg.textContent = "";
  const W = 600, H = 190, L = 28, R = 10, T = 12, B = 18;
  const y = v => T + (10 - v) / 9 * (H - T - B);
  const mk = (tag, attrs) => { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); return n; };
  for (const v of [1, 5, 10]) {
    svg.append(mk("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), class: "grid-line" }));
    const t = mk("text", { x: 4, y: y(v) + 4, class: "axis" }); t.textContent = v; svg.append(t);
  }
  if (!points.length) return;
  const step = (W - L - R) / Math.max(points.length - 1, 1);
  const xy = points.map((p, i) => [points.length > 1 ? L + i * step : (W + L - R) / 2, y(p.score)]);
  const line = xy.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
  if (xy.length > 1) {
    svg.append(mk("path", { d: `${line} L ${xy[xy.length - 1][0]} ${H - B} L ${xy[0][0]} ${H - B} Z`, class: "area" }));
    svg.append(mk("path", { d: line, class: "line" }));
  }
  for (const [px, py] of xy) svg.append(mk("circle", { cx: px, cy: py, r: 4, class: "pt" }));
}

/* --------------------------------------------------------------- library */

async function buildLearn() {
  document.querySelectorAll("#learn-tabs .tab").forEach(t => t.addEventListener("click", () => {
    document.querySelectorAll("#learn-tabs .tab").forEach(x => x.classList.toggle("active", x === t));
    $("#tab-brain").hidden = t.dataset.tab !== "brain";
    $("#tab-library").hidden = t.dataset.tab !== "library";
  }));
  const cards = await API.brain();
  const grid = $("#brain-grid");
  cards.forEach((c, i) => {
    const card = el("div", "card brain-card");
    addTilt(card, 6);
    card.style.animationDelay = (i * 40) + "ms";
    const d = el("div", "diagram");
    d.append(icon("d-" + c.id));
    card.append(d, el("div", "t", c.title), el("div", "d", c.lead));
    card.addEventListener("click", () => openBrain(c));
    grid.append(card);
  });
  await buildLibrary();
}

function openBrain(c) {
  openModal(card => {
    const d = el("div", "diagram");
    d.style.height = "160px";
    d.append(icon("d-" + c.id));
    card.append(d, el("h3", null, c.title), el("p", "muted", c.lead));
    const ul = el("ul", "points");
    c.points.forEach(p => ul.append(el("li", null, p)));
    card.append(ul);
    if (c.source) card.append(el("p", "credit", "Source: " + c.source));
    const ex = (S.exercises || []).find(e => e.id === c.exercise);
    const actions = el("div", "modal-actions");
    const close = el("button", "btn", "Close");
    close.onclick = () => { $("#modal").hidden = true; };
    actions.append(close);
    if (ex) {
      const go = el("button", "btn primary", `Practice: ${ex.title}`);
      go.onclick = () => { $("#modal").hidden = true; showView("practice"); openPlayer(ex.kind, ex.title, buildSteps(ex)); };
      actions.append(go);
    }
    card.append(actions);
  });
}

async function buildLibrary() {
  $("#search-icon").append(icon("search"));
  S.library = await API.library();
  renderLibrary(S.library);
  let timer = null;
  $("#lib-search").addEventListener("input", e => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const q = e.target.value.trim();
      if (!q) { renderLibrary(S.library); return; }
      const ids = await API.library_search(q);
      renderLibrary(ids.map(i => S.library[i]).filter(Boolean));
    }, 180);
  });
}

function badge(note) {
  const b = el("span", "badge", note.level);
  b.style.background = note.color;
  return b;
}

function renderLibrary(notes) {
  const grid = $("#lib-grid");
  grid.textContent = "";
  if (!notes.length) {
    grid.append(el("p", "empty", "No topics match. Try simpler words like “sleep”, “lonely” or “stress”."));
    return;
  }
  notes.forEach((n, i) => {
    const c = addTilt(el("div", "card lib-card"), 6);
    c.style.animationDelay = Math.min(i * 25, 400) + "ms";
    c.append(badge(n), el("div", "t", n.title), el("div", "d", n.summary));
    c.addEventListener("click", () => openNote(n));
    grid.append(c);
  });
}

function openNote(n) {
  openModal(card => {
    card.append(badge(n), el("h3", null, n.title));
    if (n.evidence) card.append(el("p", "muted", "Evidence: " + n.evidence));
    card.append(el("div", "note-body", n.body));
    if (n.sources.length) {
      card.append(el("h4", null, "Sources"));
      const ul = el("ul", "sources");
      n.sources.forEach(s => ul.append(el("li", null, s)));
      card.append(ul);
    }
    const actions = el("div", "modal-actions");
    const close = el("button", "btn", "Close");
    close.onclick = () => { $("#modal").hidden = true; };
    const tryIt = el("button", "btn primary lib-try", `Try this with ${S.character.name}`);
    tryIt.onclick = () => {
      $("#modal").hidden = true;
      showView("chat");
      send(`Can you walk me through “${n.title}”, step by step?`);
    };
    actions.append(close, tryIt);
    card.append(actions);
  });
}

/* -------------------------------------------------------------- settings */

function buildSettings() {
  renderCharacters();
  const st = S.state;
  const custom = st.character.id === "custom" ? st.character : null;
  S.custom.color = custom ? custom.color : st.colors[1];
  S.custom.symbol = custom ? custom.symbol : st.symbols[1];
  if (custom) { $("#custom-name").value = custom.name; $("#custom-desc").value = custom.style; }
  const colors = $("#custom-colors");
  for (const c of st.colors) {
    const s = el("button", "swatch");
    s.style.background = c;
    s.title = c;
    s.addEventListener("click", () => { S.custom.color = c; refreshCustom(); });
    colors.append(s);
  }
  const syms = $("#custom-symbols");
  for (const sym of st.symbols) {
    const b = el("button", "symbol", sym);
    b.addEventListener("click", () => { S.custom.symbol = sym; refreshCustom(); });
    syms.append(b);
  }
  refreshCustom();
  $("#fill-ai").addEventListener("click", () => fillCustom(false));
  $("#fill-web").addEventListener("click", () => fillCustom(true));
  if (!st.online_allowed) $("#fill-web").hidden = true;
  $("#custom-save").addEventListener("click", saveCustom);
  renderWallpapers();
  renderThemes();
  $("#delete-all").addEventListener("click", deleteAll);
}

function refreshCustom() {
  const p = $("#custom-preview");
  p.className = "";
  p.textContent = "";
  p.append(makeFace({ color: S.custom.color, symbol: S.custom.symbol }, "xl"));
  [...$("#custom-colors").children].forEach(s => s.classList.toggle("selected", s.title === S.custom.color));
  [...$("#custom-symbols").children].forEach(b => b.classList.toggle("selected", b.textContent === S.custom.symbol));
}

function renderCharacters() {
  const grid = $("#char-grid");
  grid.textContent = "";
  for (const c of S.state.presets) {
    const card = el("div", "card pick" + (S.character.id === c.id ? " selected" : ""));
    const txt = el("div");
    txt.append(el("div", "t", c.name), el("div", "d", c.tagline));
    card.append(makeFace(c, "lg"), txt);
    addTilt(card, 7);
    card.addEventListener("click", () => chooseCharacter({ id: c.id }));
    grid.append(card);
  }
}

async function chooseCharacter(data) {
  if (S.busy) { toast("Wait for the reply to finish first"); return; }
  const r = await API.set_character(data);
  if (r.error) { setInfo(r.error, true); return; }
  if (r.character.id === S.character.id && r.character.name === S.character.name && data.id !== "custom") return;
  applyCharacter(r.character);
  renderCharacters();
  addNote(`You're now talking with ${r.character.name}.`);
  addMessage("assistant", r.character.greeting);
  toast(`${r.character.name} is ready`);
}

function setInfo(text, err) {
  const i = $("#custom-info");
  i.textContent = text;
  i.className = "info" + (err ? " err" : "");
}

async function fillCustom(online) {
  const name = $("#custom-name").value.trim();
  if (!name) { setInfo("Type the character's name first.", true); return; }
  if (online) {
    const ok = await confirmModal("Search online?",
      `This looks up “${name}” on Wikipedia. Only the character name is sent. Your chats and journal never leave this computer.`,
      "Search now");
    if (!ok) return;
  }
  const btns = [$("#fill-ai"), $("#fill-web")];
  btns.forEach(b => { b.disabled = true; });
  setInfo(online ? `Searching Wikipedia for “${name}”…` : `Asking the AI on this computer about “${name}”… this can take up to a minute.`);
  const r = await (online ? API.search_online(name) : API.describe_local(name));
  btns.forEach(b => { b.disabled = false; });
  if (r.error) { setInfo(r.error, true); return; }
  if (!r.text) { setInfo(`Couldn't find “${name}”. Try Search online, or describe them yourself in a few words.`, true); return; }
  $("#custom-desc").value = r.text;
  setInfo(`Is this right?${r.source ? " (from Wikipedia: " + r.source + ")" : ""} Edit anything that's wrong, then click “Use this character”.`);
}

async function saveCustom() {
  const name = $("#custom-name").value.trim(), style = $("#custom-desc").value.trim();
  if (!name || !style) { setInfo("Give your character a name and a few words about what they're like.", true); return; }
  setInfo("");
  await chooseCharacter({ id: "custom", name, style, color: S.custom.color, symbol: S.custom.symbol });
  showView("chat");
}

function renderWallpapers() {
  const grid = $("#wall-grid");
  grid.textContent = "";
  const current = S.state.wallpaper.id;
  for (const w of S.state.wallpapers) {
    const t = addTilt(el("div", "tile" + (current === w.id ? " selected" : "")), 8);
    const prev = el("div", "prev wp-" + w.id);
    t.append(prev, el("div", "cap", w.label));
    t.addEventListener("click", async () => {
      const r = await API.set_wallpaper(w.id);
      if (r.error) { toast(r.error); return; }
      S.state.wallpaper = r;
      applyWallpaper(r);
      renderWallpapers();
    });
    grid.append(t);
  }
  const add = el("div", "tile add-tile" + (current === "custom" ? " selected" : ""));
  const prev = el("div", "prev");
  if (current === "custom" && DATA_URL.test(S.state.wallpaper.image || "")) {
    prev.style.backgroundImage = `url("${S.state.wallpaper.image}")`;
  } else {
    prev.append(icon("image"));
  }
  add.append(prev, el("div", "cap", "Use my own picture…"));
  add.addEventListener("click", async () => {
    const r = await API.choose_wallpaper();
    if (!r || r.cancelled) return;
    if (r.error) { toast(r.error); return; }
    S.state.wallpaper = r;
    applyWallpaper(r);
    renderWallpapers();
    toast("Wallpaper updated");
  });
  grid.append(add);
}

function renderThemes() {
  const grid = $("#theme-grid");
  grid.textContent = "";
  const cur = S.state.theme;
  for (const th of S.state.themes) {
    const t = addTilt(el("div", "tile" + (cur.id === th.id ? " selected" : "")), 8);
    const prev = el("div", "prev theme");
    prev.style.background = th.colors.bg;
    prev.style.setProperty("--tp", th.colors.panel);
    prev.style.setProperty("--tl", th.colors.line);
    t.append(prev, el("div", "cap", th.label));
    t.addEventListener("click", () => setTheme(th.id, null));
    grid.append(t);
  }
  const custom = el("label", "tile add-tile" + (cur.id === "custom" ? " selected" : ""));
  const prev = el("div", "prev");
  const picker = el("input");
  picker.type = "color";
  picker.value = cur.id === "custom" && cur.color ? cur.color : "#FFD1DC";
  picker.style.cssText = "width:54px;height:54px;border:0;background:none;cursor:pointer";
  picker.addEventListener("change", () => setTheme("custom", picker.value));
  prev.append(picker);
  custom.append(prev, el("div", "cap", "Pick my own color…"));
  grid.append(custom);
}

async function setTheme(id, color) {
  const r = await API.set_theme(id, color);
  if (r.error) { toast(r.error); return; }
  S.state.theme = r;
  applyTheme(r.colors);
  renderThemes();
}

async function deleteAll() {
  const ok = await confirmModal("Delete all my data?",
    "This permanently deletes every conversation, journal entry and setting on this computer. It cannot be undone.",
    "Delete everything", true);
  if (!ok) return;
  const r = await API.delete_all();
  if (!r.ok) { toast(r.error || "Couldn't delete"); return; }
  const g = el("div", "goodbye");
  const inner = el("div");
  inner.append(el("h2", null, "Everything has been deleted."), el("p", "muted", "Haven will close now. Take care of yourself."));
  g.append(inner);
  document.body.append(g);
  setTimeout(() => API.quit(), 2500);
}
