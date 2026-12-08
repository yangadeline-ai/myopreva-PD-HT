/* MyoPREVA Cutter UI. Talks to the local service at /api with the per-launch token. */
(function () {
  "use strict";

  const TOKEN = document.querySelector('meta[name="app-token"]').content;
  const $ = (s, el) => (el || document).querySelector(s);
  const $$ = (s, el) => Array.from((el || document).querySelectorAll(s));

  // ------------------------------------------------------------------ icons (24px stroke icons)
  const ICONS = {
    glasses: '<svg viewBox="0 0 40 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"><path d="M2 6h14c1 0 1.6.7 1.5 1.7l-.9 7.6C16.3 18.4 14.4 20 11.6 20H7.2C4.6 20 3 18.6 2.7 16L2 6z"/><path d="M38 6H24c-1 0-1.6.7-1.5 1.7l.9 7.6c.3 3.1 2.2 4.7 5 4.7h4.4c2.6 0 4.2-1.4 4.5-4L38 6z"/><path d="M17.5 8c1.5-1.3 3.5-1.3 5 0"/></svg>',
    history: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3 2"/></svg>',
    settings: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
    user: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg>',
    upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M17 8l-5-5-5 5"/><path d="M12 3v12"/></svg>',
    download: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M7 10l5 5 5-5"/><path d="M12 15V3"/></svg>',
    zoomIn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="7"/><path d="M21 21l-5.5-5.5M10.5 7.5v6M7.5 10.5h6"/></svg>',
    zoomOut: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="7"/><path d="M21 21l-5.5-5.5M7.5 10.5h6"/></svg>',
    focus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3"/><circle cx="12" cy="10" r="2"/><path d="M8.5 16c.8-1.6 2-2.4 3.5-2.4s2.7.8 3.5 2.4"/></svg>',
    rotCw: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11a8 8 0 1 1-2.3-5.7"/><path d="M20 3v5h-5"/></svg>',
    rotCcw: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11a8 8 0 1 0 2.3-5.7"/><path d="M4 3v5h5"/></svg>',
    crosshair: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 2v20M2 12h20"/><circle cx="12" cy="12" r="4"/></svg>',
    image: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/></svg>',
    info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9.5"/><path d="M12 11v6"/><circle cx="12" cy="7.5" r=".6" fill="currentColor"/></svg>',
    chevDown: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>',
    chevUp: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 15l6-6 6 6"/></svg>',
    folder: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M2 6.5A2.5 2.5 0 0 1 4.5 4h4.2l2 2.2h8.8A2.5 2.5 0 0 1 22 8.7V9H6.4a2 2 0 0 0-1.9 1.4L2 18.2z"/><path d="M5.2 10.6A1.5 1.5 0 0 1 6.6 10H22.5l-2.7 8.7a2 2 0 0 1-1.9 1.3H2.6z"/></svg>',
    eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/></svg>',
    reset: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12a8 8 0 1 0 2.3-5.7"/><path d="M4 3v5h5"/></svg>',
    arrowRight: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16M13 5l7 7-7 7"/></svg>',
    arrowLeft: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 12H4M11 5l-7 7 7 7"/></svg>',
    plus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
    alert: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/></svg>',
    scissors: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4L8.1 15.9M14.5 14.5L20 20M8.1 8.1L12 12"/></svg>',
    move: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 9l-3 3 3 3M9 5l3-3 3 3M15 19l-3 3-3-3M19 9l3 3-3 3M2 12h20M12 2v20"/></svg>',
    usb: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="9" width="10" height="13" rx="2"/><path d="M9 9V3h6v6M10.5 5.5h.01M13.5 5.5h.01"/></svg>',
    search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/></svg>',
    ruler: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 15.5L15.5 3 21 8.5 8.5 21z"/><path d="M7 11.5l2 2M10 8.5l2 2M13 5.5l2 2"/></svg>',
    refresh: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 0 1-15.5 6.2L3 16M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5M3 21v-5h5"/></svg>'
  };
  function paintIcons(root) {
    $$("[data-icon]", root).forEach((el) => { if (!el.firstChild) el.innerHTML = ICONS[el.dataset.icon] || ""; });
  }

  // ------------------------------------------------------------------ i18n
  let LANG = "en";
  function t(key, vars) {
    let s = (I18N[LANG] && I18N[LANG][key]) || I18N.en[key] || key;
    if (vars) Object.keys(vars).forEach((k) => { s = s.split("{" + k + "}").join(vars[k]); });
    return s;
  }
  function applyLang() {
    document.documentElement.lang = LANG;
    $$("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    $$("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
    $$(".langswitch button").forEach((b) => b.classList.toggle("on", b.dataset.lang === LANG));
    renderPairs();
    updateFrameLabel();
    if (state.lastPreview) renderPreview(state.lastPreview);
    if (currentScreen === "history") loadHistory();
    renderSendStatus();
  }

  // ------------------------------------------------------------------ API
  async function api(path, body, extraHeaders) {
    const opts = { method: body === undefined ? "GET" : "POST", headers: Object.assign({ "X-App-Token": TOKEN }, extraHeaders || {}) };
    if (body !== undefined) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
    let res;
    try { res = await fetch(path, opts); } catch (e) { throw Object.assign(new Error(t("err.network")), { code: "network" }); }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw Object.assign(new Error(data.error || res.statusText), data);
    return data;
  }
  function errText(e) {
    const key = "err." + (e.code || "");
    if (I18N.en[key]) return t(key, { msg: e.message || "" });
    return e.message || String(e);
  }

  // ------------------------------------------------------------------ toasts and tips
  function toast(msg, kind) {
    const el = document.createElement("div");
    el.className = "toast " + (kind || "");
    el.textContent = msg;
    $("#toasts").appendChild(el);
    setTimeout(() => el.remove(), kind === "err" ? 7000 : 4000);
  }
  const tip = $("#tip");
  document.addEventListener("mouseover", (e) => {
    const el = e.target.closest("[data-tip],[data-tipk]");
    if (!el) { tip.hidden = true; return; }
    tip.textContent = t(el.dataset.tip || el.dataset.tipk);
    const r = el.getBoundingClientRect();
    tip.hidden = false;
    const w = tip.offsetWidth;
    tip.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, r.left + r.width / 2 - w / 2)) + "px";
    tip.style.top = (r.top > 60 ? r.top - tip.offsetHeight - 8 : r.bottom + 8) + "px";
  });

  // ------------------------------------------------------------------ spinner input
  function makeSpin(el, o) {
    const dec = o.decimals == null ? 1 : o.decimals;
    el.innerHTML = '<input type="text" inputmode="decimal" autocomplete="off"><span class="unit"></span><span class="arrows">' +
      '<button type="button" tabindex="-1" class="up"><span class="ico" data-icon="chevUp"></span></button>' +
      '<button type="button" tabindex="-1" class="down"><span class="ico" data-icon="chevDown"></span></button></span>';
    paintIcons(el);
    const input = $("input", el);
    $(".unit", el).textContent = o.unit == null ? "mm" : o.unit;
    if (!o.unit && o.unit !== undefined) $(".unit", el).remove();
    const api_ = {
      get() {
        const v = input.value.trim().replace(",", ".");
        if (v === "") return null;
        const n = Number(v);
        return isFinite(n) ? n : NaN;
      },
      set(v) { input.value = v == null || v === "" ? "" : Number(v).toFixed(dec); api_.check(); },
      valid() {
        const v = api_.get();
        if (v === null) return !!o.allowEmpty;
        return !isNaN(v) && v >= o.min && v <= o.max;
      },
      check() { el.classList.toggle("bad", !api_.valid()); return api_.valid(); },
      input,
      opts: o
    };
    function step(dir) {
      let v = api_.get();
      if (v === null || isNaN(v)) v = o.base != null ? o.base : o.min;
      else v = Math.round((v + dir * o.step) / o.step) * o.step;
      v = Math.min(o.max, Math.max(o.min, v));
      api_.set(v);
      o.onChange && o.onChange(v);
    }
    let holdTimer = null;
    function hold(dir) {
      step(dir);
      holdTimer = setTimeout(function rep() { step(dir); holdTimer = setTimeout(rep, 90); }, 450);
    }
    function release() { clearTimeout(holdTimer); }
    $(".up", el).addEventListener("mousedown", () => hold(1));
    $(".down", el).addEventListener("mousedown", () => hold(-1));
    ["mouseup", "mouseleave"].forEach((ev) => el.addEventListener(ev, release));
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowUp") { e.preventDefault(); step(1); }
      if (e.key === "ArrowDown") { e.preventDefault(); step(-1); }
    });
    input.addEventListener("input", () => { api_.check(); o.onChange && o.onChange(api_.get()); });
    input.addEventListener("blur", () => { const v = api_.get(); if (v !== null && !isNaN(v)) api_.set(v); });
    input.addEventListener("wheel", (e) => { if (document.activeElement === input) { e.preventDefault(); step(e.deltaY < 0 ? 1 : -1); } }, { passive: false });
    return api_;
  }

  // ------------------------------------------------------------------ state
  const DEFAULTS = { pdR: 31, pdL: 31, pdTotal: 62, htR: 20, htL: 20, htBoth: 20 };
  const state = {
    eyeMode: "mono", src: "catalogue", frameId: "", file: null, frames: [], shapes: [],
    lastPreview: null, config: null, watchSeq: 0, cutOffset: 0
  };
  const spins = {};
  let currentScreen = "fit";

  function renderPairs() {
    const pd = $("#pd-pair"), ht = $("#ht-pair");
    const keepVals = {};
    Object.keys(spins).forEach((k) => { if (/^(pd|ht)/.test(k)) keepVals[k] = spins[k].get(); });
    pd.innerHTML = ""; ht.innerHTML = "";
    const mk = (parent, key, tag, opts, def) => {
      const wrap = document.createElement("div");
      wrap.innerHTML = '<div class="eye-tag"></div><div class="spin"></div>';
      $(".eye-tag", wrap).textContent = tag;
      parent.appendChild(wrap);
      spins[key] = makeSpin($(".spin", wrap), Object.assign({ step: 0.5, onChange: onMeasChange }, opts));
      const prev = keepVals[key];
      spins[key].set(prev !== undefined && prev !== null && !isNaN(prev) ? prev : def);
    };
    const mono = state.eyeMode === "mono";
    pd.classList.toggle("single", !mono); ht.classList.toggle("single", !mono);
    if (mono) {
      mk(pd, "pdR", t("meas.right"), { min: 18, max: 40, base: 31 }, DEFAULTS.pdR);
      mk(pd, "pdL", t("meas.left"), { min: 18, max: 40, base: 31 }, DEFAULTS.pdL);
      mk(ht, "htR", t("meas.right"), { min: 5, max: 45, base: 20 }, DEFAULTS.htR);
      mk(ht, "htL", t("meas.left"), { min: 5, max: 45, base: 20 }, DEFAULTS.htL);
    } else {
      mk(pd, "pdTotal", t("meas.total"), { min: 36, max: 80, base: 62 }, DEFAULTS.pdTotal);
      mk(ht, "htBoth", t("meas.both"), { min: 5, max: 45, base: 20 }, DEFAULTS.htBoth);
    }
    $$("#eye-mode button").forEach((b) => b.classList.toggle("on", b.dataset.mode === state.eyeMode));
    onMeasChange();
  }

  function measurements() {
    if (state.eyeMode === "mono") {
      return { pd_right: spins.pdR.get(), pd_left: spins.pdL.get(), height_right: spins.htR.get(), height_left: spins.htL.get() };
    }
    const p = spins.pdTotal.get(), h = spins.htBoth.get();
    return { pd_right: p / 2, pd_left: p / 2, height_right: h, height_left: h };
  }
  function measValid() {
    const keys = state.eyeMode === "mono" ? ["pdR", "pdL", "htR", "htL"] : ["pdTotal", "htBoth"];
    let ok = true, msg = "";
    keys.forEach((k) => {
      if (!spins[k].check()) {
        ok = false;
        const o = spins[k].opts;
        msg = msg || t("meas.range", { name: k.startsWith("pd") ? "PD" : "HT", min: o.min, max: o.max });
      }
    });
    $("#meas-msg").textContent = msg;
    return ok;
  }
  function onMeasChange() { if (spins.pdR || spins.pdTotal) measValid(); }

  // ------------------------------------------------------------------ frame source
  function source() {
    if (state.src === "catalogue") return state.frameId ? { kind: "catalogue", frame_id: state.frameId } : null;
    if (state.src === "file") return state.file ? { kind: "file", name: state.file.name, text: state.file.text } : null;
    const eye = spins.stdEye.get(), bridge = spins.stdBridge.get(), lh = spins.stdLh.get();
    if (!spins.stdEye.valid() || !spins.stdBridge.valid() || !spins.stdLh.valid()) return null;
    return { kind: "shape", shape: $("#std-shape").value, eye, bridge, lens_height: lh };
  }
  function job() {
    return Object.assign({ source: source(), cut_offset: spins.cutOffset ? spins.cutOffset.get() || 0 : 0,
      order_no: $("#order-no").value.trim(), notes: $("#notes").value.trim() }, measurements());
  }

  function setSrc(kind) {
    state.src = kind;
    $$('#src-radios input').forEach((r) => { r.checked = r.value === kind; });
    $$(".src-pane").forEach((p) => { p.hidden = p.dataset.pane !== kind; });
    if (kind === "shape") updateStdThumb();
  }

  function frameById(id) { return state.frames.find((f) => f.id === id); }
  function updateFrameLabel() {
    const f = frameById(state.frameId);
    $("#frame-combo-label").textContent = f ? f.label : t("frame.pick");
    $("#frame-thumb").innerHTML = f && f.thumb ? f.thumb : '<span class="muted">' + t("frame.none") + "</span>";
  }
  function chooseFrame(id) {
    state.frameId = id;
    updateFrameLabel();
    $("#frame-combo-pop").hidden = true;
    $("#browse-modal").hidden = true;
  }
  function fmtSize(f) { return f.eye && f.bridge ? f.eye + "□" + f.bridge + (f.temple ? "-" + f.temple : "") : (f.shape || ""); }
  function renderOptions(q) {
    q = (q || "").toLowerCase().trim();
    const words = q.split(/\s+/).filter(Boolean);
    const list = state.frames.filter((f) => {
      const hay = (f.id + " " + f.label + " " + (f.shape || "")).toLowerCase();
      return words.every((w) => hay.includes(w)) || fuzzy(hay, q);
    });
    const ul = $("#frame-options");
    ul.innerHTML = list.length ? "" : '<li class="muted">' + t("frame.noResults") + "</li>";
    list.forEach((f) => {
      const li = document.createElement("li");
      li.className = f.id === state.frameId ? "on" : "";
      li.innerHTML = '<span class="mini">' + (f.thumb || "") + '</span><span class="nm"></span><small></small>';
      $(".nm", li).textContent = f.brand + " " + f.model;
      $("small", li).textContent = fmtSize(f);
      li.addEventListener("click", () => chooseFrame(f.id));
      ul.appendChild(li);
    });
    return list;
  }
  function fuzzy(hay, q) { // letters of q in order (typo-tolerant search for short queries)
    if (!q || q.length < 3) return false;
    let i = 0;
    for (const c of hay) if (c === q[i]) i++;
    return i === q.length;
  }
  function renderBrowse(q) {
    q = (q || "").toLowerCase().trim();
    const words = q.split(/\s+/).filter(Boolean);
    const grid = $("#browse-grid");
    grid.innerHTML = "";
    state.frames.filter((f) => { const h = (f.id + " " + f.label + " " + (f.shape || "")).toLowerCase(); return words.every((w) => h.includes(w)) || fuzzy(h, q); })
      .forEach((f) => {
        const d = document.createElement("div");
        d.className = "frame-card-item" + (f.id === state.frameId ? " on" : "");
        d.innerHTML = '<div class="pic">' + (f.thumb || "") + '</div><div class="nm"></div><div class="sz"></div>';
        $(".nm", d).textContent = f.brand + " " + f.model;
        $(".sz", d).textContent = fmtSize(f);
        d.addEventListener("click", () => { setSrc("catalogue"); chooseFrame(f.id); });
        grid.appendChild(d);
      });
  }

  async function loadShapeFile(name, text, fromWatch) {
    state.file = { name, text };
    setSrc("file");
    $("#file-name").textContent = name;
    $("#file-size").textContent = (text.length / 1024).toFixed(1) + " KB";
    $("#file-thumb").innerHTML = '<span class="muted">…</span>';
    try {
      const r = await api("/api/frame-thumb", { source: { kind: "file", name, text } });
      $("#file-thumb").innerHTML = r.thumb;
      $("#file-size").textContent = "A " + r.a + " × B " + r.b + " mm, DBL " + r.dbl + " mm";
      if (fromWatch) toast(t("toast.newOma", { name }), "ok");
    } catch (e) {
      $("#file-thumb").innerHTML = '<span class="muted"></span>';
      $("#file-thumb span").textContent = errText(e);
      state.file = null;
      toast(errText(e), "err");
    }
  }
  function readFile(file) {
    return new Promise((res, rej) => {
      const fr = new FileReader();
      fr.onload = () => res(fr.result);
      fr.onerror = rej;
      fr.readAsText(file, /\.oma$/i.test(file.name) ? "latin1" : "utf-8");
    });
  }
  let stdTimer = null;
  function updateStdThumb() {
    clearTimeout(stdTimer);
    stdTimer = setTimeout(async () => {
      const src = state.src === "shape" ? source() : null;
      if (!src) { $("#std-thumb").innerHTML = ""; return; }
      try { $("#std-thumb").innerHTML = (await api("/api/frame-thumb", { source: src })).thumb; } catch (e) { $("#std-thumb").textContent = errText(e); }
    }, 200);
  }

  // ------------------------------------------------------------------ patient photo
  const ph = { scale: 1, rot: 0, tx: 0, ty: 0, w: 0, h: 0, guides: true, gx: 0.5, gy: 0.42 };
  const stage = $("#photo-stage"), img = $("#photo-img");
  function phApply() {
    img.style.transform = "translate(-50%, -50%) translate(" + ph.tx + "px," + ph.ty + "px) rotate(" + ph.rot + "deg) scale(" + ph.scale + ")";
    const show = !img.hidden && ph.guides;
    $("#guide-v").hidden = !show; $("#guide-h").hidden = !show;
    $("#guide-v").style.left = ph.gx * 100 + "%";
    $("#guide-h").style.top = ph.gy * 100 + "%";
    $("#ph-guides").classList.toggle("on", ph.guides);
    renderMarks();
  }
  function phFit() {
    if (!ph.w) return;
    const sw = stage.clientWidth, sh = stage.clientHeight;
    const rotated = Math.abs(ph.rot / 90) % 2 === 1;
    const iw = rotated ? ph.h : ph.w, ih = rotated ? ph.w : ph.h;
    ph.scale = Math.max(sw / iw, sh / ih); // fill the panel like the mockup
    ph.tx = 0; ph.ty = 0;
    phApply();
  }
  function phLoad(file) {
    if (!file || !/^image\//.test(file.type)) return;
    const url = URL.createObjectURL(file);
    img.onload = () => {
      ph.w = img.naturalWidth; ph.h = img.naturalHeight; ph.rot = 0;
      img.style.width = ph.w + "px"; img.style.height = ph.h + "px";
      img.hidden = false; $("#photo-empty").hidden = true;
      pm.pts = {}; pm.on = false; stage.classList.remove("measuring"); $("#ph-measure").classList.remove("on");
      phFit();
    };
    img.src = url;
  }
  function phZoom(f, cx, cy) {
    if (img.hidden) return;
    const ns = Math.min(12, Math.max(0.05, ph.scale * f));
    const r = stage.getBoundingClientRect();
    const px = (cx == null ? r.width / 2 : cx - r.left) - r.width / 2, py = (cy == null ? r.height / 2 : cy - r.top) - r.height / 2;
    ph.tx = px - (px - ph.tx) * (ns / ph.scale);
    ph.ty = py - (py - ph.ty) * (ns / ph.scale);
    ph.scale = ns;
    phApply();
  }
  $("#photo-input").addEventListener("change", (e) => phLoad(e.target.files[0]));
  $("#photo-input2").addEventListener("change", (e) => phLoad(e.target.files[0]));
  $("#ph-zoom-in").onclick = () => phZoom(1.2);
  $("#ph-zoom-out").onclick = () => phZoom(1 / 1.2);
  $("#ph-fit").onclick = () => phFit();
  $("#ph-rot-cw").onclick = () => { ph.rot += 90; phFit(); };
  $("#ph-rot-ccw").onclick = () => { ph.rot -= 90; phFit(); };
  $("#ph-guides").onclick = () => { ph.guides = !ph.guides; phApply(); };
  stage.addEventListener("wheel", (e) => { e.preventDefault(); phZoom(e.deltaY < 0 ? 1.1 : 1 / 1.1, e.clientX, e.clientY); }, { passive: false });
  let drag = null;
  stage.addEventListener("pointerdown", (e) => {
    if (img.hidden) return;
    if (e.target.closest(".measure-bar,.measure-result")) return;
    const g = e.target.closest(".guide");
    const mk = e.target.closest(".mk");
    drag = { x: e.clientX, y: e.clientY, tx: ph.tx, ty: ph.ty, guide: g ? g.id : null, marker: mk ? mk.dataset.key : null, moved: false };
    stage.setPointerCapture(e.pointerId);
    stage.classList.add("dragging");
  });
  stage.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const r = stage.getBoundingClientRect();
    if (Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) > 4) drag.moved = true;
    if (drag.marker) { pm.pts[drag.marker] = toImg(e.clientX, e.clientY); renderMarks(); return; }
    if (drag.guide === "guide-v") ph.gx = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
    else if (drag.guide === "guide-h") ph.gy = Math.min(1, Math.max(0, (e.clientY - r.top) / r.height));
    else { ph.tx = drag.tx + e.clientX - drag.x; ph.ty = drag.ty + e.clientY - drag.y; }
    phApply();
  });
  stage.addEventListener("pointerup", (e) => {
    if (drag && pm.on && !drag.moved && !drag.marker && !drag.guide) placePoint(e.clientX, e.clientY);
    drag = null; stage.classList.remove("dragging");
  });
  ["dragenter", "dragover"].forEach((ev) => stage.addEventListener(ev, (e) => { e.preventDefault(); stage.classList.add("dropping"); }));
  ["dragleave", "drop"].forEach((ev) => stage.addEventListener(ev, (e) => { e.preventDefault(); stage.classList.remove("dropping"); }));
  stage.addEventListener("drop", (e) => phLoad(e.dataTransfer.files[0]));
  window.addEventListener("resize", () => { if (!img.hidden) phApply(); });

  // ------------------------------------------------------------------ PD / HT from the photo
  // The staff mark 8 points on the photo of the patient wearing the chosen frame. The frame's
  // lens width A (from the frame data) sets the scale, the line between the pupils sets
  // "horizontal", and the bridge centre is half way between the two inner rim edges.
  const PM_STEPS = ["pR", "pL", "rN", "rT", "rB", "lN", "lT", "lB"];
  const PM_COLOR = { p: "#e3262f", r: "#1d6ad6", l: "#1d6ad6" };
  const pm = { on: false, pts: {}, a: null, result: null };
  function toImg(cx, cy) {
    const r = stage.getBoundingClientRect();
    const px = cx - r.left - r.width / 2 - ph.tx, py = cy - r.top - r.height / 2 - ph.ty;
    const th = (-ph.rot * Math.PI) / 180, c = Math.cos(th), s_ = Math.sin(th);
    return { x: (px * c - py * s_) / ph.scale + ph.w / 2, y: (px * s_ + py * c) / ph.scale + ph.h / 2 };
  }
  function toStage(p) {
    const r = stage.getBoundingClientRect();
    const x = (p.x - ph.w / 2) * ph.scale, y = (p.y - ph.h / 2) * ph.scale;
    const th = (ph.rot * Math.PI) / 180, c = Math.cos(th), s_ = Math.sin(th);
    return { x: x * c - y * s_ + ph.tx + r.width / 2, y: x * s_ + y * c + ph.ty + r.height / 2 };
  }
  function nextStep() { return PM_STEPS.find((k) => !pm.pts[k]); }
  function placePoint(cx, cy) {
    const k = nextStep();
    if (!k) return;
    pm.pts[k] = toImg(cx, cy);
    renderMarks();
  }
  function pmCompute() {
    const P = pm.pts;
    if (PM_STEPS.some((k) => !P[k]) || !pm.a) return null;
    const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y }), dot = (a, b) => a.x * b.x + a.y * b.y;
    const d = sub(P.pL, P.pR), len = Math.hypot(d.x, d.y);
    if (len < 5) return null;
    const u = { x: d.x / len, y: d.y / len }, v = { x: -u.y, y: u.x }; // u: patient's right eye -> left eye; v: down
    const aR = Math.abs(dot(sub(P.rT, P.rN), u)), aL = Math.abs(dot(sub(P.lT, P.lN), u));
    if (aR < 5 || aL < 5) return null;
    const k = (pm.a / aR + pm.a / aL) / 2; // mm per image pixel
    const c = { x: (P.rN.x + P.lN.x) / 2, y: (P.rN.y + P.lN.y) / 2 };
    return {
      pd_right: Math.abs(dot(sub(P.pR, c), u)) * k, pd_left: Math.abs(dot(sub(P.pL, c), u)) * k,
      height_right: Math.abs(dot(sub(P.rB, P.pR), v)) * k, height_left: Math.abs(dot(sub(P.lB, P.pL), v)) * k,
      dbl: Math.abs(dot(sub(P.lN, P.rN), u)) * k, scale: k, asym: Math.abs(aR - aL) / Math.max(aR, aL)
    };
  }
  function renderMarks() {
    const svg = $("#marks");
    if (!svg) return;
    if (img.hidden || (!pm.on && !Object.keys(pm.pts).length)) { svg.innerHTML = ""; $("#measure-bar").hidden = true; $("#measure-result").hidden = true; return; }
    let out = "";
    const S = {};
    Object.keys(pm.pts).forEach((k) => { S[k] = toStage(pm.pts[k]); });
    const line = (a, b, col, dash) => (S[a] && S[b] ? '<line x1="' + S[a].x + '" y1="' + S[a].y + '" x2="' + S[b].x + '" y2="' + S[b].y + '" stroke="' + col + '" stroke-width="1.5"' + (dash ? ' stroke-dasharray="4 3"' : "") + "/>" : "");
    out += line("pR", "pL", "#e3262f", true) + line("rN", "rT", "#1d6ad6", true) + line("lN", "lT", "#1d6ad6", true);
    PM_STEPS.forEach((k) => {
      const p = S[k];
      if (!p) return;
      const col = PM_COLOR[k[0]];
      const lab = { pR: "R", pL: "L", rN: "", rT: "", rB: "", lN: "", lT: "", lB: "" }[k];
      out += '<g class="mk" data-key="' + k + '"><circle cx="' + p.x + '" cy="' + p.y + '" r="11" fill="transparent"/>' +
        '<path d="M' + (p.x - 7) + "," + p.y + "h14M" + p.x + "," + (p.y - 7) + 'v14" stroke="' + col + '" stroke-width="2"/>' +
        '<circle cx="' + p.x + '" cy="' + p.y + '" r="4.5" fill="none" stroke="' + col + '" stroke-width="1.5"/>' +
        (lab ? '<text x="' + (p.x + 9) + '" y="' + (p.y - 8) + '" fill="' + col + '">' + lab + "</text>" : "") + "</g>";
    });
    svg.innerHTML = out;
    const k = nextStep();
    $("#measure-bar").hidden = !pm.on || !k;
    if (k) { $("#measure-step-no").textContent = PM_STEPS.indexOf(k) + 1 + " / 8"; $("#measure-step").textContent = t("pm.step." + k); }
    const r = pmCompute();
    pm.result = r;
    $("#measure-result").hidden = !r;
    if (r) {
      $("#pm-pdr").textContent = r.pd_right.toFixed(1); $("#pm-pdl").textContent = r.pd_left.toFixed(1);
      $("#pm-htr").textContent = r.height_right.toFixed(1); $("#pm-htl").textContent = r.height_left.toFixed(1);
      $("#pm-scale").textContent = t("pm.scale", { a: pm.a, dbl: r.dbl.toFixed(1) }) + (r.asym > 0.08 ? " " + t("pm.asym") : "");
    }
  }
  async function startMeasure() {
    if (img.hidden) { toast(t("pm.needPhoto"), "err"); return; }
    const src = source();
    if (!src) { toast(t("pm.needFrame"), "err"); return; }
    try {
      const f = await api("/api/frame-thumb", { source: src });
      pm.a = f.a;
    } catch (e) { toast(errText(e), "err"); return; }
    pm.on = true; pm.pts = {}; ph.guides = false;
    stage.classList.add("measuring");
    $("#ph-measure").classList.add("on");
    phApply();
  }
  function stopMeasure(keep) {
    pm.on = false; stage.classList.remove("measuring"); $("#ph-measure").classList.remove("on");
    if (!keep) pm.pts = {};
    renderMarks();
  }
  $("#ph-measure").onclick = () => (pm.on ? stopMeasure(false) : startMeasure());
  $("#measure-cancel").onclick = () => stopMeasure(false);
  $("#measure-undo").onclick = () => { const done = PM_STEPS.filter((k) => pm.pts[k]); if (done.length) delete pm.pts[done[done.length - 1]]; renderMarks(); };
  $("#pm-redo").onclick = () => { pm.pts = {}; pm.on = true; stage.classList.add("measuring"); renderMarks(); };
  $("#pm-apply").onclick = () => {
    const r = pm.result; if (!r) return;
    const half = (v) => Math.round(v * 2) / 2;
    state.eyeMode = "mono"; renderPairs();
    spins.pdR.set(half(r.pd_right)); spins.pdL.set(half(r.pd_left)); spins.htR.set(half(r.height_right)); spins.htL.set(half(r.height_left));
    onMeasChange();
    stopMeasure(true);
    toast(t("pm.applied"), "ok");
  };

  // ------------------------------------------------------------------ screens
  function show(name) {
    currentScreen = name;
    $$(".screen").forEach((s) => { s.hidden = s.id !== "screen-" + name; });
    $$(".navbtn").forEach((b) => b.classList.toggle("on", b.dataset.screen === name || (name === "cut" && b.dataset.screen === "fit")));
    if (name === "history") loadHistory();
    if (name === "settings") loadSettings();
  }
  $$(".navbtn").forEach((b) => b.addEventListener("click", () => show(b.dataset.screen)));

  // ------------------------------------------------------------------ preview & cut
  function sideName(s) { return t("side." + s); }
  function renderPreview(r) {
    state.lastPreview = r;
    $("#preview-wrap").innerHTML = r.preview_svg.replace(/<\?xml[^>]*>/, "");
    const svg = $("#preview-wrap svg");
    if (svg) { svg.removeAttribute("width"); svg.removeAttribute("height"); }
    const alert = $("#cut-alert");
    if (r.errors.length) {
      alert.hidden = false;
      $("#cut-alert-text").innerHTML = "";
      const head = document.createElement("div"); head.textContent = t("cut.locked"); $("#cut-alert-text").appendChild(head);
      r.errors.forEach((e) => {
        const d = document.createElement("div");
        d.textContent = t("err." + e.code, { side: sideName(e.side), value: e.value, limit: e.limit }) || e.message;
        $("#cut-alert-text").appendChild(d);
      });
    } else alert.hidden = true;
    const m = measurements();
    const L = {}; r.lenses.forEach((l) => { L[l.side] = l; });
    const rows = [
      [t("sum.frame"), r.frame.name],
      [t("sum.size"), r.frame.a + " × " + r.frame.b + " mm, " + r.frame.dbl + " mm"],
      [t("sum.framePd"), r.frame.frame_pd + " mm"],
      [t("sum.pd"), fmt(m.pd_right) + " / " + fmt(m.pd_left) + " mm"],
      [t("sum.ht"), fmt(m.height_right) + " / " + fmt(m.height_left) + " mm"],
      [t("sum.reach"), (L.R ? L.R.max_radius : "-") + " / " + (L.L ? L.L.max_radius : "-") + " mm (" + t("sum.radius", { r: r.film_radius }) + ")", !r.lenses.every((l) => l.fits)]
    ];
    const tb = $("#job-summary"); tb.innerHTML = "";
    rows.forEach(([k, v, bad]) => {
      const tr = document.createElement("tr");
      tr.innerHTML = "<td></td><td></td>";
      tr.children[0].textContent = k; tr.children[1].textContent = v;
      if (bad) tr.children[1].className = "bad";
      tb.appendChild(tr);
    });
    r.warnings.forEach((w) => toast(w.message));
    updateCutButtons();
  }
  function fmt(v) { return v == null || isNaN(v) ? "-" : (Math.round(v * 100) / 100).toString(); }

  let previewSeq = 0;
  async function refreshPreview() {
    const seq = ++previewSeq;
    try {
      const r = await api("/api/preview", job());
      if (seq === previewSeq) renderPreview(r);
      return r;
    } catch (e) {
      if (seq === previewSeq) { toast(errText(e), "err"); }
      throw e;
    }
  }
  let previewTimer = null;
  function schedulePreview() { clearTimeout(previewTimer); previewTimer = setTimeout(() => refreshPreview().catch(() => {}), 200); }

  async function goNext() {
    if (!measValid()) { toast(t("toast.fixValues"), "err"); return; }
    if (!source()) { toast(t("toast.noFrame"), "err"); return; }
    try {
      await refreshPreview();
      show("cut");
    } catch (e) { /* toast shown */ }
  }

  let sending = false;
  function updateCutButtons() {
    const can = state.lastPreview && state.lastPreview.can_cut;
    $("#cut-btn").disabled = !can || sending;
    $("#usb-btn").disabled = !can || sending;
    $("#dry-btn").disabled = !state.lastPreview || sending;
  }
  let sendInfo = null;
  function renderSendStatus() {
    const box = $("#send-status");
    if (!sendInfo) { box.hidden = true; return; }
    const p = sendInfo;
    box.hidden = false;
    box.className = "status" + (p.state === "sent" ? " ok" : p.state === "error" ? " err" : "");
    const pct = p.total ? Math.round((100 * p.sent) / p.total) : 0;
    let text;
    if (p.state === "sending") text = t(p.dry_run ? "cut.dryRunning" : "cut.sending", { pct });
    else if (p.state === "sent") text = t(p.dry_run ? "cut.drySent" : "cut.sent", { port: p.port });
    else if (p.state === "cancelled") text = t("cut.cancelled");
    else if (p.state === "error") text = t("cut.error", { msg: errText({ code: p.error_code, message: p.error }) });
    else text = "";
    $("#send-text").textContent = text;
    $("#send-bar").style.width = (p.state === "sent" ? 100 : pct) + "%";
    $("#cancel-btn").hidden = p.state !== "sending";
  }
  async function pollSend() {
    try {
      const p = await api("/api/cut/status");
      sendInfo = p; renderSendStatus();
      if (p.state === "sending") { setTimeout(pollSend, 250); return; }
    } catch (e) { /* keep last */ }
    sending = false; updateCutButtons();
  }
  async function startSend(mode) {
    if (sending) return;
    try {
      const r = await api("/api/cut", { job: job(), mode });
      sending = true; updateCutButtons();
      sendInfo = r.progress; renderSendStatus();
      pollSend();
    } catch (e) {
      sendInfo = { state: "error", error_code: e.code, error: e.message, total: 0, sent: 0 };
      renderSendStatus();
      if (e.code === "locked") refreshPreview().catch(() => {});
    }
  }
  $("#cut-btn").onclick = () => startSend("cut");
  $("#dry-btn").onclick = () => startSend("dry_run");
  $("#cancel-btn").onclick = () => api("/api/cut/cancel", {}).catch(() => {});
  $("#back-btn").onclick = () => show("fit");
  $("#new-btn").onclick = () => { resetAll(); show("fit"); };
  $("#next-btn").onclick = goNext;
  $("#order-no").addEventListener("input", () => {});

  // USB export
  async function loadDrives(onPick) {
    const list = $("#usb-list");
    list.innerHTML = '<p class="muted">…</p>';
    try {
      const r = await api("/api/usb");
      list.innerHTML = "";
      if (!r.drives.length) { list.innerHTML = '<p class="muted"></p>'; $("p", list).textContent = t("usb.none"); return; }
      r.drives.forEach((d) => {
        const row = document.createElement("div");
        row.className = "usb-item";
        row.innerHTML = '<span class="ico" data-icon="usb"></span><div class="grow"><div class="strong"></div><div class="muted small"></div></div><button class="btn btn-primary"></button>';
        paintIcons(row);
        $(".strong", row).textContent = d.label + " (" + d.path + ")";
        $(".small", row).textContent = d.free_bytes != null ? (d.free_bytes / 1e9).toFixed(1) + " GB free" : "";
        $("button", row).textContent = t("usb.write");
        $("button", row).onclick = () => onPick(d.path);
        list.appendChild(row);
      });
    } catch (e) { list.textContent = errText(e); }
  }
  let usbPick = null;
  function openUsb(onPick) { usbPick = onPick; $("#usb-modal").hidden = false; loadDrives(onPick); }
  $("#usb-refresh").onclick = () => loadDrives(usbPick);
  $("#usb-btn").onclick = () => openUsb(async (drive) => {
    try {
      const r = await api("/api/usb/export", { job: job(), drive });
      $("#usb-modal").hidden = true;
      toast(t("usb.done", { path: r.path }), "ok");
    } catch (e) { toast(errText(e), "err"); }
  });

  // ------------------------------------------------------------------ history
  let histTimer = null;
  async function loadHistory() {
    try {
      const r = await api("/api/history?q=" + encodeURIComponent($("#hist-q").value));
      const tb = $("#hist-table tbody"); tb.innerHTML = "";
      $("#hist-empty").hidden = r.jobs.length > 0;
      r.jobs.forEach((j) => {
        const tr = document.createElement("tr");
        tr.innerHTML = "<td></td><td></td><td></td><td></td><td></td><td></td><td><span class=pill></span></td><td><button class='btn btn-soft'></button></td>";
        const c = tr.children;
        c[0].textContent = new Date(j.created_at).toLocaleString(LANG === "zh" ? "zh-CN" : undefined);
        c[1].textContent = j.order_no || "-";
        c[2].textContent = j.frame_label;
        c[3].textContent = fmt(j.pd_right) + " / " + fmt(j.pd_left);
        c[4].textContent = fmt(j.ht_right) + " / " + fmt(j.ht_left);
        c[5].textContent = t("ch." + j.channel);
        const pill = $(".pill", c[6]); pill.textContent = t("st." + j.status); pill.classList.add(j.status);
        if (j.detail) pill.title = j.detail;
        const b = $("button", c[7]); b.textContent = t("hist.recut");
        b.onclick = () => recut(j.id);
        tb.appendChild(tr);
      });
    } catch (e) { toast(errText(e), "err"); }
  }
  $("#hist-q").addEventListener("input", () => { clearTimeout(histTimer); histTimer = setTimeout(loadHistory, 200); });
  async function recut(id) {
    try {
      const j = await api("/api/history/" + id);
      const req = j.request;
      state.eyeMode = "mono";
      renderPairs();
      spins.pdR.set(req.pd_right); spins.pdL.set(req.pd_left); spins.htR.set(req.height_right); spins.htL.set(req.height_left);
      const s = req.source || {};
      if (s.kind === "catalogue") { setSrc("catalogue"); chooseFrame(s.frame_id); }
      else if (s.kind === "file") { await loadShapeFile(s.name, s.text); }
      else if (s.kind === "shape") {
        setSrc("shape"); $("#std-shape").value = s.shape; spins.stdEye.set(s.eye); spins.stdBridge.set(s.bridge); spins.stdLh.set(s.lens_height);
      }
      $("#order-no").value = req.order_no || ""; $("#notes").value = req.notes || "";
      spins.cutOffset.set(req.cut_offset || 0);
      await refreshPreview();
      sendInfo = null; renderSendStatus();
      show("cut");
    } catch (e) { toast(errText(e), "err"); }
  }

  // ------------------------------------------------------------------ settings
  async function loadSettings() {
    try {
      const s = await api("/api/state");
      state.config = s.config;
      $("#app-version").textContent = "v" + s.version;
      $("#watch-folder").value = s.config.watch_folder || "";
      $("#watch-on").checked = !!s.config.watch_enabled;
      $("#watch-state").textContent = s.watch.running ? t("set.watchRunning", { folder: s.watch.folder }) : t("set.watchOff");
      await loadPorts(s.config.serial.port);
    } catch (e) { toast(errText(e), "err"); }
  }
  async function loadPorts(selected) {
    const sel = $("#port-select");
    const r = await api("/api/ports");
    sel.innerHTML = "";
    const add = (v, label) => { const o = document.createElement("option"); o.value = v; o.textContent = label; sel.appendChild(o); };
    add("auto", t("set.auto"));
    r.ports.forEach((p) => add(p.device, p.device + " – " + p.description + (p.is_cutter ? " ✓" : "")));
    if (selected && ![...sel.options].some((o) => o.value === selected)) add(selected, selected);
    sel.value = selected || "auto";
  }
  $("#port-refresh").onclick = () => loadPorts($("#port-select").value);
  $("#port-select").onchange = async () => {
    try { await api("/api/settings", { port: $("#port-select").value }); toast(t("set.saved"), "ok"); } catch (e) { toast(errText(e), "err"); }
  };
  $("#port-test").onclick = async () => {
    $("#port-result").textContent = "…";
    try { const r = await api("/api/serial/test", {}); $("#port-result").textContent = t("set.portOk", { port: r.port }); $("#port-result").style.color = "var(--green)"; }
    catch (e) { $("#port-result").textContent = errText(e); $("#port-result").style.color = "var(--red)"; }
  };
  $("#watch-browse").onclick = async () => {
    try { const r = await api("/api/dialog/folder", {}); if (r.path) $("#watch-folder").value = r.path; } catch (e) { toast(errText(e)); }
  };
  $("#watch-save").onclick = async () => {
    try {
      const s = await api("/api/settings", { watch_folder: $("#watch-folder").value.trim(), watch_enabled: $("#watch-on").checked });
      $("#watch-state").textContent = s.watch.running ? t("set.watchRunning", { folder: s.watch.folder }) : t("set.watchOff");
      $("#watch-badge").hidden = !s.watch.running;
      toast(t("set.saved"), "ok");
    } catch (e) { toast(errText(e), "err"); }
  };

  async function pollWatch() {
    try {
      const r = await api("/api/watch/events?since=" + state.watchSeq);
      for (const ev of r.events) {
        state.watchSeq = Math.max(state.watchSeq, ev.seq);
        const f = await api("/api/watch/file/" + ev.seq);
        await loadShapeFile(f.name, f.text, true);
        if (currentScreen !== "cut" || !sending) show("fit");
      }
    } catch (e) { /* ignore */ }
    setTimeout(pollWatch, 2000);
  }

  // ------------------------------------------------------------------ engineer panel
  let engToken = "";
  const eapi = (path, body) => api(path, body, { "X-Engineer-Token": engToken });
  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey && e.shiftKey && (e.key === "E" || e.key === "e")) {
      e.preventDefault();
      if (engToken) openEngineer(); else { $("#pin-modal").hidden = false; $("#pin-msg").textContent = ""; $("#pin-input").value = ""; setTimeout(() => $("#pin-input").focus(), 30); }
    }
    if (e.key === "Escape") $$(".modal").forEach((m) => { m.hidden = true; });
  });
  $("#pin-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      engToken = (await api("/api/engineer/unlock", { pin: $("#pin-input").value })).token;
      $("#pin-modal").hidden = true;
      openEngineer();
    } catch (err) { $("#pin-msg").textContent = t("eng.badPin"); }
  });
  let engRot = 0;
  async function openEngineer() {
    try {
      const d = await eapi("/api/engineer");
      fillEngineer(d);
      $("#eng-modal").hidden = false;
      $("#eng-msg").textContent = "";
    } catch (e) { engToken = ""; toast(errText(e), "err"); }
  }
  function fillEngineer(d) {
    const c = d.calibration;
    spins.eOffX.set(c.offset_x); spins.eOffY.set(c.offset_y); spins.eSx.set(c.scale_x); spins.eSy.set(c.scale_y);
    engRot = c.rotation; $$("#e-rot button").forEach((b) => b.classList.toggle("on", Number(b.dataset.v) === engRot));
    $("#e-mx").checked = c.mirror_x; $("#e-my").checked = c.mirror_y;
    $("#e-pattern").innerHTML = d.pattern_svg;
    $("#e-footprint").textContent = t("eng.footprint", { w: d.footprint.width, h: d.footprint.height, x: c.offset_x, y: c.offset_y });
    const s = d.serial;
    $("#e-baud").value = String(s.baudrate); $("#e-flow").value = s.flow_control; $("#e-parity").value = s.parity; $("#e-stop").value = String(s.stopbits);
    $("#e-chunk").value = s.chunk_size; $("#e-delay").value = s.chunk_delay_ms; $("#e-ppc").value = d.hpgl.points_per_command;
    $("#e-arm").value = d.hpgl.arm; $("#e-init").value = d.hpgl.init; $("#e-foot").value = d.hpgl.footer;
    $("#e-force").value = d.hpgl.force == null ? "" : d.hpgl.force;
    $("#e-speed").value = d.hpgl.speed == null ? "" : d.hpgl.speed;
    $("#e-feedout").checked = !!d.hpgl.feed_out;
    spins.eDefOff.set(d.default_cut_offset); $("#e-view").value = d.view;
    $("#e-paths").textContent = d.config_path;
    const ban = $("#e-cutter");
    const sn = d.cutter && d.cutter.serial_number;
    ban.className = "cutter-banner" + (sn ? "" : " none");
    ban.innerHTML = '<span class="ico" data-icon="usb"></span><span></span>';
    paintIcons(ban);
    $("span:last-child", ban).textContent = sn
      ? t(d.active_profile ? "eng.cutterProfile" : "eng.cutterNew", { sn, port: d.cutter.device })
      : (d.active_profile ? t("eng.noCutterOne", { sn: d.active_profile }) : t("eng.noCutter"));
    const tb = $("#e-profiles tbody"); tb.innerHTML = "";
    const keys = Object.keys(d.cutter_profiles || {});
    if (!keys.length) { tb.innerHTML = '<tr><td class="muted"></td></tr>'; $("td", tb).textContent = t("eng.noProfiles"); }
    keys.forEach((k) => {
      const pr = d.cutter_profiles[k], c2 = pr.calibration;
      const tr = document.createElement("tr");
      tr.innerHTML = "<td></td><td></td><td></td><td><button class='link'></button></td>";
      tr.children[0].textContent = pr.label + (k === d.active_profile ? " ✓" : "");
      tr.children[1].textContent = "X " + c2.offset_x + " / Y " + c2.offset_y + " mm, " + c2.rotation + "°" + (c2.mirror_x ? ", ↔" : "") + (c2.mirror_y ? ", ↕" : "");
      tr.children[2].textContent = (pr.updated_at || "").replace("T", " ").slice(0, 16);
      const btn = $("button", tr); btn.textContent = t("eng.delete");
      btn.onclick = async () => { try { fillEngineer(await eapi("/api/engineer/profile/delete", { key: k })); } catch (e) { $("#eng-msg").textContent = errText(e); } };
      tb.appendChild(tr);
    });
  }
  $$("#e-rot button").forEach((b) => b.addEventListener("click", () => { engRot = Number(b.dataset.v); $$("#e-rot button").forEach((x) => x.classList.toggle("on", x === b)); }));
  $$("#eng-tabs button").forEach((b) => b.addEventListener("click", () => {
    $$("#eng-tabs button").forEach((x) => x.classList.toggle("on", x === b));
    $$("[data-tabpane]").forEach((p) => { p.hidden = p.dataset.tabpane !== b.dataset.tab; });
  }));
  function engPayload() {
    return {
      calibration: { offset_x: spins.eOffX.get() || 0, offset_y: spins.eOffY.get() || 0, rotation: engRot,
        mirror_x: $("#e-mx").checked, mirror_y: $("#e-my").checked, scale_x: spins.eSx.get() || 1, scale_y: spins.eSy.get() || 1 },
      serial: { baudrate: Number($("#e-baud").value), flow_control: $("#e-flow").value, parity: $("#e-parity").value,
        stopbits: Number($("#e-stop").value), chunk_size: Number($("#e-chunk").value), chunk_delay_ms: Number($("#e-delay").value) },
      hpgl: { arm: $("#e-arm").value, init: $("#e-init").value, footer: $("#e-foot").value,
        force: $("#e-force").value === "" ? null : Number($("#e-force").value),
        speed: $("#e-speed").value === "" ? null : Number($("#e-speed").value),
        feed_out: $("#e-feedout").checked, points_per_command: Number($("#e-ppc").value), units_per_mm: 40 },
      default_cut_offset: spins.eDefOff.get() || 0,
      view: $("#e-view").value
    };
  }
  $("#eng-save").onclick = async () => {
    try {
      const d = await eapi("/api/engineer/config", engPayload());
      fillEngineer(d);
      $("#eng-msg").textContent = "";
      toast(t("eng.saved"), "ok");
      if (state.lastPreview) refreshPreview().catch(() => {});
    } catch (e) { $("#eng-msg").textContent = errText(e); }
  };
  async function runPattern(mode, drive) {
    try {
      const r = await eapi("/api/engineer/pattern", { mode, drive });
      if (mode === "usb") { $("#usb-modal").hidden = true; toast(t("usb.done", { path: r.path }), "ok"); return; }
      sending = true; sendInfo = r.progress; renderSendStatus(); pollSend();
      toast(t(mode === "dry_run" ? "cut.dryRunning" : "cut.sending", { pct: 0 }));
    } catch (e) { $("#eng-msg").textContent = errText(e); toast(errText(e), "err"); }
  }
  // find the cutter's serial settings by watching the head
  const probe = { seq: [], i: 0 };
  function flowName(f) { return { none: "no flow control", rtscts: "RTS/CTS", xonxoff: "XON/XOFF", dsrdtr: "DSR/DTR" }[f] || f; }
  async function probeSend() {
    const c = probe.seq[probe.i];
    if (!c) { $("#probe-text").textContent = t("probe.none"); $("#probe-status").textContent = ""; return; }
    $("#probe-text").textContent = t("probe.trying", { n: probe.i + 1, total: probe.seq.length, baud: c.baudrate, flow: flowName(c.flow_control) });
    $("#probe-status").textContent = "…";
    try {
      await eapi("/api/engineer/probe", c);
      for (let k = 0; k < 40; k++) {
        const p = await api("/api/cut/status");
        if (p.state !== "sending") { $("#probe-status").textContent = p.state === "sent" ? t("probe.sent") : errText({ code: p.error_code, message: p.error }); break; }
        await new Promise((r) => setTimeout(r, 250));
      }
    } catch (e) { $("#probe-status").textContent = errText(e); }
  }
  $("#e-probe").onclick = async () => {
    try { probe.seq = (await eapi("/api/engineer/probe")).sequence; } catch (e) { $("#eng-msg").textContent = errText(e); return; }
    probe.i = 0; $("#probe-box").hidden = false; probeSend();
  };
  $("#probe-no").onclick = () => { probe.i++; probeSend(); };
  $("#probe-again").onclick = () => probeSend();
  $("#probe-stop").onclick = () => { $("#probe-box").hidden = true; };
  $("#probe-yes").onclick = async () => {
    const c = probe.seq[probe.i]; if (!c) return;
    try {
      fillEngineer(await eapi("/api/engineer/config", { serial: c }));
      $("#probe-box").hidden = true;
      toast(t("probe.saved", { baud: c.baudrate, flow: flowName(c.flow_control) }), "ok");
    } catch (e) { $("#eng-msg").textContent = errText(e); }
  };
  $("#e-pat-dry").onclick = () => runPattern("dry_run");
  $("#e-pat-cut").onclick = () => runPattern("cut");
  $("#e-pat-usb").onclick = () => openUsb((drive) => runPattern("usb", drive));
  $("#e-export").onclick = async () => {
    try {
      const d = await eapi("/api/engineer/export");
      const blob = new Blob([JSON.stringify(d, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = "myopreva-cutter-config.json"; a.click();
    } catch (e) { toast(errText(e), "err"); }
  };
  $("#e-import").addEventListener("change", async (e) => {
    const f = e.target.files[0]; if (!f) return;
    try {
      const data = JSON.parse(await readFile(f));
      fillEngineer(await eapi("/api/engineer/import", { data }));
      toast(t("eng.imported"), "ok");
    } catch (err) { $("#eng-msg").textContent = errText(err); }
    e.target.value = "";
  });
  $("#e-pin-save").onclick = async () => {
    try { await eapi("/api/engineer/pin", { pin: $("#e-pin").value }); $("#e-pin").value = ""; toast(t("eng.pinChanged"), "ok"); }
    catch (e) { $("#eng-msg").textContent = errText(e); }
  };

  // ------------------------------------------------------------------ modals, combos, misc wiring
  $$("[data-close]").forEach((b) => b.addEventListener("click", () => { b.closest(".modal").hidden = true; }));
  $$(".modal").forEach((m) => m.addEventListener("mousedown", (e) => { if (e.target === m) m.hidden = true; }));
  $("#frame-combo-btn").onclick = () => {
    const pop = $("#frame-combo-pop");
    pop.hidden = !pop.hidden;
    if (!pop.hidden) { $("#frame-search").value = ""; renderOptions(""); setTimeout(() => $("#frame-search").focus(), 20); }
  };
  $("#frame-search").addEventListener("input", (e) => renderOptions(e.target.value));
  $("#frame-search").addEventListener("keydown", (e) => {
    if (e.key === "Enter") { const list = renderOptions(e.target.value); if (list.length) chooseFrame(list[0].id); }
  });
  document.addEventListener("mousedown", (e) => { if (!e.target.closest("#frame-combo")) $("#frame-combo-pop").hidden = true; });
  $("#browse-btn").onclick = () => { $("#browse-modal").hidden = false; $("#browse-q").value = ""; renderBrowse(""); };
  $("#browse-q").addEventListener("input", (e) => renderBrowse(e.target.value));
  $$('#src-radios input').forEach((r) => r.addEventListener("change", () => setSrc(r.value)));
  $$("#eye-mode button").forEach((b) => b.addEventListener("click", () => {
    if (state.eyeMode === b.dataset.mode) return;
    const m = measValid() ? measurements() : null;
    state.eyeMode = b.dataset.mode;
    renderPairs();
    if (m) {
      if (state.eyeMode === "bino") { spins.pdTotal.set(m.pd_right + m.pd_left); spins.htBoth.set((m.height_right + m.height_left) / 2); }
      else { spins.pdR.set(m.pd_right); spins.pdL.set(m.pd_left); spins.htR.set(m.height_right); spins.htL.set(m.height_left); }
    }
  }));
  const drop = $("#shape-drop");
  $("#shape-input").addEventListener("change", async (e) => { const f = e.target.files[0]; if (f) loadShapeFile(f.name, await readFile(f)); e.target.value = ""; });
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("dropping"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("dropping"); }));
  drop.addEventListener("drop", async (e) => { const f = e.dataTransfer.files[0]; if (f) loadShapeFile(f.name, await readFile(f)); });
  $$(".langswitch button").forEach((b) => b.addEventListener("click", async () => {
    LANG = b.dataset.lang; applyLang();
    try { await api("/api/settings", { language: LANG }); } catch (e) { /* not critical */ }
  }));

  function resetAll() {
    state.eyeMode = "mono";
    Object.keys(spins).filter((k) => /^(pd|ht)/.test(k)).forEach((k) => delete spins[k]);
    renderPairs();
    state.frameId = ""; state.file = null; updateFrameLabel();
    $("#file-name").textContent = ""; $("#file-size").textContent = ""; $("#file-thumb").innerHTML = '<span class="muted">' + t("frame.noFile") + "</span>";
    setSrc("catalogue");
    $("#order-no").value = ""; $("#notes").value = "";
    spins.cutOffset.set(state.config ? state.config.default_cut_offset : 0);
    state.lastPreview = null; sendInfo = null; renderSendStatus();
  }
  $("#reset-btn").onclick = () => {
    resetAll();
    img.hidden = true; img.removeAttribute("src"); $("#photo-empty").hidden = false; ph.w = 0; stopMeasure(false); phApply();
  };

  // ------------------------------------------------------------------ start
  async function init() {
    paintIcons(document);
    spins.stdEye = makeSpin($("#std-eye"), { min: 30, max: 70, step: 0.5, onChange: updateStdThumb });
    spins.stdBridge = makeSpin($("#std-bridge"), { min: 10, max: 30, step: 0.5, onChange: updateStdThumb });
    spins.stdLh = makeSpin($("#std-lh"), { min: 15, max: 60, step: 0.5, allowEmpty: true, onChange: updateStdThumb });
    spins.stdEye.set(50); spins.stdBridge.set(18); spins.stdLh.set(null);
    spins.cutOffset = makeSpin($("#cut-offset"), { min: -3, max: 3, step: 0.1, decimals: 1, onChange: schedulePreview });
    spins.eOffX = makeSpin($("#e-offx"), { min: -500, max: 500, step: 0.1, decimals: 2 });
    spins.eOffY = makeSpin($("#e-offy"), { min: -500, max: 500, step: 0.1, decimals: 2 });
    spins.eSx = makeSpin($("#e-sx"), { min: 0.8, max: 1.2, step: 0.001, decimals: 4, unit: "" });
    spins.eSy = makeSpin($("#e-sy"), { min: 0.8, max: 1.2, step: 0.001, decimals: 4, unit: "" });
    spins.eDefOff = makeSpin($("#e-defoff"), { min: -3, max: 3, step: 0.1 });
    try {
      const [s, fr] = await Promise.all([api("/api/state"), api("/api/frames")]);
      state.config = s.config; state.frames = fr.frames; state.shapes = fr.shapes;
      LANG = s.config.language || "en";
      spins.cutOffset.set(s.config.default_cut_offset || 0);
      $("#sheet-dims").textContent = s.sheet.width + " × " + s.sheet.height + " mm";
      $("#watch-badge").hidden = !s.watch.running;
      const sel = $("#std-shape");
      fr.shapes.forEach((n) => { const o = document.createElement("option"); o.value = n; o.textContent = n.charAt(0).toUpperCase() + n.slice(1); sel.appendChild(o); });
      sel.addEventListener("change", updateStdThumb);
      if (fr.frames.length) state.frameId = fr.frames[0].id;
    } catch (e) { toast(errText(e), "err"); }
    applyLang();
    show("fit");
    phApply();
    pollWatch();
    window.MYOPREVA = { state, spins, show, refreshPreview, loadShapeFile, phLoad: phLoad, pm, toStage, renderMarks, startMeasure }; // for automated UI checks
  }
  init();
})();
