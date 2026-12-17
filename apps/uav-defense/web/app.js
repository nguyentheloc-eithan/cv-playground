// UAV defense detection console. Talks only to the app backend (uavsd_web): /api/health, /api/detect, /api/videos.
"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const el = {
    chip: $("detector-chip"), chipText: $("detector-text"), themeBtn: $("theme-btn"),
    openBtn: $("open-btn"), emptyOpenBtn: $("empty-open-btn"), fileInput: $("file-input"), stride: $("stride"),
    stopBtn: $("stop-btn"), saveBtn: $("save-btn"), clearBtn: $("clear-btn"),
    threat: $("threat"), threatText: $("threat-text"),
    stage: $("stage"), empty: $("empty"), image: $("image"), video: $("video"), overlay: $("overlay"),
    busy: $("busy"), busyText: $("busy-text"), stageError: $("stage-error"), stageErrorText: $("stage-error-text"),
    retryBtn: $("retry-btn"), dragmask: $("dragmask"),
    timelineWrap: $("timeline-wrap"), timeline: $("timeline"), prevDrone: $("prev-drone-btn"), nextDrone: $("next-drone-btn"),
    sourceInfo: $("source-info"), status: $("analysis-status"), progress: $("progress"), progressBar: $("progress-bar"),
    analysisInfo: $("analysis-info"), minConf: $("min-conf"), minConfValue: $("min-conf-value"),
    classToggles: $("class-toggles"), detCount: $("det-count"), detCaption: $("det-caption"), detList: $("det-list"),
    toast: $("toast"),
  };

  const KNOWN_CLASSES = ["drone", "bird", "airplane", "helicopter"];
  const THREATS = new Set(["drone", "uav"]);
  const VIDEO_EXT = /\.(mp4|m4v|mov|avi|mkv|webm)$/i;
  const IMAGE_EXT = /\.(jpe?g|png|bmp|webp|tiff?)$/i;

  const state = {
    token: 0, kind: null, file: null, url: null,
    image: null,        // { width, height, detections, elapsedMs }
    job: null,          // { id, status, error, fps, frameCount, width, height, stride, framesRead, avgMs, results }
    uploading: false, uploadXhr: null, pollTimer: 0,
    frameIndex: -1, hover: -1, visible: [],
    minConf: Number(el.minConf.value), hidden: new Set(), counts: new Map(),
    model: "", colors: {}, timelineBase: null, droneRuns: [],
  };

  // ---------- helpers ----------
  const isThreat = (name) => THREATS.has(String(name).toLowerCase());
  const pct = (v) => `${Math.round(v * 100)}%`;
  const fmtTime = (s) => {
    if (!Number.isFinite(s)) return "–";
    const m = Math.floor(s / 60);
    return `${String(m).padStart(2, "0")}:${(s - m * 60).toFixed(1).padStart(4, "0")}`;
  };
  const fmtBytes = (n) => (n >= 1e9 ? `${(n / 1e9).toFixed(2)} GB` : n >= 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${Math.ceil(n / 1e3)} KB`);
  const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

  function readColors() {
    const css = getComputedStyle(document.documentElement);
    const get = (n) => css.getPropertyValue(n).trim();
    state.colors = {
      drone: get("--cls-drone"), bird: get("--cls-bird"), airplane: get("--cls-airplane"), helicopter: get("--cls-helicopter"),
      other: get("--cls-other"), label: get("--label-fg"), fg: get("--fg-1"), pending: get("--track-pending"),
      analysed: get("--track-analysed"), stroke: get("--stroke-2"), font: get("--font-base"),
    };
  }
  const colorOf = (name) => state.colors[String(name).toLowerCase()] || (isThreat(name) ? state.colors.drone : state.colors.other);
  const passesConf = (d) => d.confidence >= state.minConf - 1e-9;
  const visibleOf = (dets) => (dets || []).filter((d) => passesConf(d) && !state.hidden.has(d.class_name));

  let toastTimer = 0;
  function toast(text, kind) {
    el.toast.textContent = text;
    el.toast.dataset.state = kind || "";
    el.toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.toast.hidden = true; }, kind === "error" ? 8000 : 4000);
  }
  function setBusy(text) { el.busy.hidden = !text; if (text) el.busyText.textContent = text; }
  function setStatus(text, kind) { el.status.textContent = text; el.status.dataset.state = kind || ""; }
  function setProgress(value) {
    el.progress.hidden = value === null;
    if (value === null) return;
    const v = Math.max(0, Math.min(100, value));
    el.progressBar.style.width = `${v}%`;
    el.progress.setAttribute("aria-valuenow", String(Math.round(v)));
  }
  function setProps(dl, rows) {
    dl.innerHTML = rows.filter(Boolean).map(([k, v]) => `<div><dt>${escapeHtml(k)}</dt><dd title="${escapeHtml(v)}">${escapeHtml(v)}</dd></div>`).join("");
  }
  function showStageError(text, retry) {
    el.stageErrorText.textContent = text;
    el.stageError.hidden = false;
    el.retryBtn.onclick = retry || null;
    el.retryBtn.hidden = !retry;
  }

  // ---------- detector status ----------
  async function checkHealth() {
    try {
      const r = await fetch("/api/health", { cache: "no-store" });
      const h = await r.json();
      if (h.detector && h.detector.reachable) {
        state.model = h.detector.model;
        el.chip.dataset.state = "ok";
        el.chipText.textContent = `Detector online · ${h.detector.model}`;
      } else {
        el.chip.dataset.state = "down";
        el.chipText.textContent = "Detector offline · start uavsd_detection_service";
      }
    } catch {
      el.chip.dataset.state = "down";
      el.chipText.textContent = "App backend offline · start uavsd_web";
    }
  }

  // ---------- open / clear ----------
  function kindOf(file) {
    if (file.type.startsWith("image/") || (!file.type && IMAGE_EXT.test(file.name))) return "image";
    if (file.type.startsWith("video/") || VIDEO_EXT.test(file.name)) return "video";
    return null;
  }

  async function openFile(file) {
    if (!file) return;
    const kind = kindOf(file);
    if (!kind) { toast("Choose an image or a video file.", "error"); return; }
    clearAll();
    const token = state.token;
    state.kind = kind;
    state.file = file;
    state.url = URL.createObjectURL(file);
    el.empty.hidden = true;
    el.clearBtn.disabled = false;
    if (kind === "image") await openImage(token); else openVideo(token);
  }

  function deleteJob(id) {
    fetch(`/api/videos/${id}`, { method: "DELETE", keepalive: true }).catch(() => {});
  }

  function clearAll() {
    state.token += 1;
    if (state.uploadXhr) state.uploadXhr.abort();
    if (state.job) deleteJob(state.job.id);  // frees the upload on the backend
    clearTimeout(state.pollTimer);
    if (state.url) URL.revokeObjectURL(state.url);
    Object.assign(state, {
      kind: null, file: null, url: null, image: null, job: null, uploading: false, uploadXhr: null,
      frameIndex: -1, hover: -1, visible: [], timelineBase: null, droneRuns: [],
    });
    state.counts = new Map();
    el.image.hidden = true; el.image.removeAttribute("src");
    el.video.pause(); el.video.hidden = true; el.video.removeAttribute("src"); el.video.load();
    for (const n of [el.timelineWrap, el.stopBtn, el.threat, el.stageError, el.busy]) n.hidden = true;
    el.empty.hidden = false;
    el.stride.disabled = false;
    el.saveBtn.disabled = true;
    el.clearBtn.disabled = true;
    setStatus("Open a file to start.");
    setProgress(null);
    setProps(el.sourceInfo, [["File", "None"]]);
    setProps(el.analysisInfo, []);
    renderClassToggles();
    renderFrame();
  }

  // ---------- image ----------
  async function openImage(token) {
    el.image.src = state.url;
    el.image.hidden = false;
    try { await el.image.decode(); } catch {
      if (token === state.token) showStageError("This image cannot be displayed. Try JPEG or PNG.");
      return;
    }
    if (token !== state.token) return;
    state.image = { width: el.image.naturalWidth, height: el.image.naturalHeight, detections: null, elapsedMs: 0 };
    renderSource();
    resizeOverlay();
    await detectImage();
  }

  async function detectImage() {
    const token = state.token;
    el.stageError.hidden = true;
    setBusy("Detecting…");
    setStatus("Detecting…");
    try {
      const r = await fetch("/api/detect", {
        method: "POST", body: state.file, headers: { "Content-Type": state.file.type || "application/octet-stream" },
      });
      const body = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(body.error || `HTTP ${r.status}`);
      if (token !== state.token) return;
      state.image.detections = body.detections || [];
      state.image.elapsedMs = body.elapsed_ms || 0;
      if (body.model) state.model = body.model;
      addCounts(state.image.detections);
      renderAnalysis();
      renderClassToggles();
      renderFrame();
      el.saveBtn.disabled = false;
    } catch (e) {
      if (token !== state.token) return;
      showStageError(`Detection failed: ${e.message}`, detectImage);
      setStatus(`Failed: ${e.message}`, "error");
    } finally {
      if (token === state.token) setBusy(null);
    }
  }

  // ---------- video ----------
  function openVideo(token) {
    el.video.src = state.url;
    el.video.hidden = false;
    state.frameIndex = 0;
    el.video.onloadedmetadata = () => { if (token === state.token) { renderSource(); resizeOverlay(); el.saveBtn.disabled = false; } };
    el.video.onerror = () => {
      if (token === state.token && state.url) {
        toast("This browser can't play this video. Detection still runs; convert it to MP4 (H.264) to watch it.", "error");
      }
    };
    el.timelineWrap.hidden = false;
    el.stopBtn.hidden = false;
    el.stride.disabled = true;
    renderSource();
    startFrameLoop(token);
    upload(token);
  }

  function upload(token) {
    const stride = Number(el.stride.value);
    const xhr = new XMLHttpRequest();
    state.uploadXhr = xhr;
    state.uploading = true;
    xhr.open("POST", `/api/videos?stride=${stride}&name=${encodeURIComponent(state.file.name)}`);
    xhr.setRequestHeader("Content-Type", state.file.type || "application/octet-stream");
    xhr.upload.onprogress = (e) => {
      if (token !== state.token || !e.lengthComputable) return;
      const p = (e.loaded / e.total) * 100;
      setBusy(`Uploading ${Math.round(p)}%`);
      setStatus(`Uploading ${fmtBytes(e.loaded)} of ${fmtBytes(e.total)}`);
      setProgress(p);
    };
    const done = () => { if (state.uploadXhr === xhr) { state.uploadXhr = null; state.uploading = false; } };
    xhr.onload = () => {
      done();
      let body = {};
      try { body = JSON.parse(xhr.responseText); } catch { /* not JSON */ }
      if (token !== state.token) { if (body.id) deleteJob(body.id); return; }
      setBusy(null);
      if (xhr.status !== 201) { failVideo(body.error || `Upload failed (HTTP ${xhr.status})`); return; }
      state.job = { id: body.id, results: [] };
      applySnapshot(body);
      schedulePoll(0);
    };
    xhr.onerror = () => { done(); if (token === state.token) { setBusy(null); failVideo("Upload failed: the app backend is not reachable."); } };
    xhr.onabort = done;
    setBusy("Uploading…");
    setStatus("Uploading…");
    setProgress(0);
    xhr.send(state.file);
  }

  function failVideo(message) {
    setStatus(`Failed: ${message}`, "error");
    setProgress(null);
    el.stopBtn.hidden = true;
    el.stride.disabled = false;
    toast(message, "error");
  }

  function applySnapshot(s) {
    const job = state.job;
    Object.assign(job, {
      status: s.status, error: s.error, stride: s.stride, framesRead: s.frames_read, avgMs: s.avg_detect_ms,
      fps: s.video.fps > 0 ? s.video.fps : 30, frameCount: s.video.frame_count, width: s.video.width, height: s.video.height,
    });
    if (s.since === job.results.length && s.results.length) {
      for (const r of s.results) job.results.push(r);
      addCounts(s.results.flatMap((r) => r.detections));
      buildTimeline();
      renderClassToggles();
      renderFrame();
    }
    renderAnalysis();
    drawTimeline();
  }

  function schedulePoll(delay) {
    clearTimeout(state.pollTimer);
    state.pollTimer = setTimeout(poll, delay ?? 400);
  }

  async function poll() {
    const job = state.job;
    const token = state.token;
    if (!job) return;
    try {
      const r = await fetch(`/api/videos/${job.id}?since=${job.results.length}`, { cache: "no-store" });
      if (token !== state.token) return;
      if (r.status === 404) { if (job.status === "running") job.status = "cancelled"; finishVideo(); return; }
      const s = await r.json();
      if (token !== state.token) return;
      applySnapshot(s);
      if (s.status === "running" || s.results.length) schedulePoll(s.status === "running" ? 400 : 0); else finishVideo();
    } catch {
      if (token !== state.token) return;
      setStatus("Lost contact with the app backend. Retrying…", "error");
      schedulePoll(2000);
    }
  }

  function finishVideo() {
    el.stopBtn.hidden = true;
    el.stride.disabled = false;
    renderAnalysis();
    const job = state.job;
    if (job && job.status === "done") {
      const droneFrames = job.results.filter(hasDrone).length;
      toast(`Analysis done: drones in ${droneFrames} of ${job.results.length} analysed frames.`);
    } else if (job && job.status === "failed") {
      toast(`Analysis failed: ${job.error}`, "error");
    }
  }

  async function stopAnalysis() {
    if (state.uploadXhr) { state.uploadXhr.abort(); setBusy(null); failVideo("Upload stopped."); return; }
    const job = state.job;
    if (!job || job.status !== "running") return;
    clearTimeout(state.pollTimer);
    await fetch(`/api/videos/${job.id}`, { method: "DELETE" }).catch(() => {});
    job.status = "cancelled";
    finishVideo();
  }

  function resultAt(frame) {
    const res = state.job && state.job.results;
    if (!res || !res.length || frame < 0) return null;
    let lo = 0, hi = res.length - 1, found = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (res[mid].index <= frame) { found = mid; lo = mid + 1; } else hi = mid - 1;
    }
    return found >= 0 && frame - res[found].index < state.job.stride ? res[found] : null;
  }
  const hasDrone = (r) => r.detections.some((d) => isThreat(d.class_name) && passesConf(d));

  function startFrameLoop(token) {
    const v = el.video;
    const onTime = (t) => {
      const fps = (state.job && state.job.fps) || 30;
      const frame = Math.max(0, Math.round(t * fps));
      if (frame !== state.frameIndex) { state.frameIndex = frame; renderFrame(); drawTimeline(); }
    };
    if ("requestVideoFrameCallback" in v) {
      const cb = (_now, meta) => { if (token === state.token) { onTime(meta.mediaTime); v.requestVideoFrameCallback(cb); } };
      v.requestVideoFrameCallback(cb);
    } else {
      const loop = () => { if (token === state.token) { onTime(v.currentTime); requestAnimationFrame(loop); } };
      requestAnimationFrame(loop);
    }
    v.onseeked = () => { if (token === state.token) onTime(v.currentTime); };
  }

  function seekFrame(frame) {
    const job = state.job;
    if (!job || !Number.isFinite(el.video.duration)) return;
    const f = Math.max(0, Math.min(frame, (job.frameCount || job.framesRead || 1) - 1));
    el.video.currentTime = Math.min((f + 0.25) / job.fps, el.video.duration);
  }

  // ---------- rendering ----------
  function currentDetections() {
    if (state.kind === "image") return state.image ? state.image.detections : null;
    if (state.kind === "video") { const r = resultAt(state.frameIndex); return r ? r.detections : null; }
    return null;
  }

  function renderFrame() {
    const all = currentDetections();
    state.visible = visibleOf(all).sort((a, b) => (isThreat(b.class_name) - isThreat(a.class_name)) || (b.confidence - a.confidence));
    if (state.hover >= state.visible.length) state.hover = -1;
    drawOverlay();
    renderList(all);
    renderThreat(all);
  }

  function renderThreat(all) {
    const drones = (all || []).filter((d) => isThreat(d.class_name) && passesConf(d));
    el.threat.hidden = drones.length === 0;
    if (!drones.length) return;
    const best = Math.max(...drones.map((d) => d.confidence));
    const where = state.kind === "video" ? ` at ${fmtTime(state.frameIndex / state.job.fps)}` : "";
    el.threatText.textContent = `Drone detected${where}: ${drones.length} in view, highest confidence ${pct(best)}`;
  }

  function renderList(all) {
    const list = state.visible;
    el.detCount.textContent = String(list.length);
    el.detCount.dataset.threat = String(list.some((d) => isThreat(d.class_name)));
    if (state.kind === "video") {
      const t = state.frameIndex >= 0 && state.job ? fmtTime(state.frameIndex / state.job.fps) : "–";
      el.detCaption.textContent = all === null
        ? `Frame ${Math.max(state.frameIndex, 0)} (${t}) is not analysed yet.`
        : `Frame ${state.frameIndex} · ${t}`;
    } else if (state.kind === "image") {
      el.detCaption.textContent = all === null ? "Detecting…" : "Whole image";
    } else {
      el.detCaption.textContent = "Nothing open.";
    }
    if (all !== null && all !== undefined && !list.length) {
      el.detList.innerHTML = `<li class="caption">No detections at ${pct(state.minConf)} or above${state.hidden.size ? " in the shown classes" : ""}.</li>`;
      return;
    }
    el.detList.innerHTML = list.map((d, i) => {
      const [x, y, w, h] = d.bbox.map(Math.round);
      return `<li class="det-row" data-i="${i}" data-hover="${i === state.hover}">
        <span class="swatch" style="--c:${colorOf(d.class_name)}" data-threat="${isThreat(d.class_name)}"></span>
        <span><span class="det-name">${escapeHtml(d.class_name)}</span><span class="det-meta">${w} × ${h} px at ${x}, ${y}</span></span>
        <span class="det-conf">${pct(d.confidence)}</span></li>`;
    }).join("");
  }

  function sourceSize() {
    if (state.kind === "image" && state.image) return [state.image.width, state.image.height];
    if (state.kind === "video") {
      const j = state.job;
      if (j && j.width) return [j.width, j.height];
      if (el.video.videoWidth) return [el.video.videoWidth, el.video.videoHeight];
    }
    return null;
  }

  function mediaRect() {
    const src = sourceSize();
    if (!src) return null;
    const shown = state.kind === "video" && el.video.videoWidth ? [el.video.videoWidth, el.video.videoHeight] : src;
    const W = el.stage.clientWidth, H = el.stage.clientHeight;
    const scale = Math.min(W / shown[0], H / shown[1]);
    const w = shown[0] * scale, h = shown[1] * scale;
    return { x: (W - w) / 2, y: (H - h) / 2, sx: w / src[0], sy: h / src[1], W, H, font: 12 };
  }

  function drawDetections(ctx, dets, r, hover) {
    ctx.font = `600 ${r.font}px ${state.colors.font}`;
    ctx.textBaseline = "top";
    dets.forEach((d, i) => {
      const color = colorOf(d.class_name);
      let x = r.x + d.bbox[0] * r.sx, y = r.y + d.bbox[1] * r.sy, w = d.bbox[2] * r.sx, h = d.bbox[3] * r.sy;
      const line = (r.font / 12) * (i === hover ? 3 : 2);
      ctx.lineWidth = line;
      ctx.strokeStyle = color;
      const min = 16 * (r.font / 12);
      if (w < min || h < min) {
        // tiny target: keep the true box and add corner brackets on a larger square so it stays visible
        ctx.lineWidth = Math.max(1, line / 2);
        ctx.strokeRect(x, y, Math.max(w, 1), Math.max(h, 1));
        ctx.lineWidth = line;
        const half = Math.max(14 * (r.font / 12), w / 2 + 6, h / 2 + 6);
        const cx = x + w / 2, cy = y + h / 2;
        x = cx - half; y = cy - half; w = h = half * 2;
        const arm = half * 0.6;
        ctx.beginPath();
        for (const [px, py, dx, dy] of [[x, y, 1, 1], [x + w, y, -1, 1], [x, y + h, 1, -1], [x + w, y + h, -1, -1]]) {
          ctx.moveTo(px + dx * arm, py); ctx.lineTo(px, py); ctx.lineTo(px, py + dy * arm);
        }
        ctx.stroke();
      } else {
        ctx.strokeRect(x, y, w, h);
      }
      const text = `${d.class_name} ${pct(d.confidence)}`;
      const pad = 4 * (r.font / 12), lh = r.font + pad;
      const tw = ctx.measureText(text).width + pad * 2;
      const lx = Math.min(Math.max(x, 0), r.W - tw);
      const ly = y - lh - 2 >= 0 ? y - lh - 2 : Math.min(y + h + 2, r.H - lh);
      ctx.fillStyle = color;
      ctx.fillRect(lx, ly, tw, lh);
      ctx.fillStyle = state.colors.label;
      ctx.fillText(text, lx + pad, ly + pad / 2 + 1);
    });
  }

  let overlayDpr = 1;
  function resizeOverlay() {
    overlayDpr = window.devicePixelRatio || 1;
    el.overlay.width = Math.round(el.stage.clientWidth * overlayDpr);
    el.overlay.height = Math.round(el.stage.clientHeight * overlayDpr);
    drawOverlay();
    buildTimeline();
    drawTimeline();
  }

  function drawOverlay() {
    const ctx = el.overlay.getContext("2d");
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, el.overlay.width, el.overlay.height);
    const r = mediaRect();
    if (!r || !state.visible.length) return;
    ctx.setTransform(overlayDpr, 0, 0, overlayDpr, 0, 0);
    drawDetections(ctx, state.visible, r, state.hover);
  }

  function renderSource() {
    const f = state.file;
    if (!f) return;
    const rows = [["File", f.name], ["Type", `${state.kind === "image" ? "Image" : "Video"}${f.type ? ` (${f.type})` : ""}`], ["Size", fmtBytes(f.size)]];
    const size = sourceSize();
    if (size) rows.push(["Resolution", `${size[0]} × ${size[1]} px`]);
    const job = state.job;
    if (state.kind === "video") {
      if (job && job.fps) rows.push(["Frame rate", `${job.fps.toFixed(2)} fps`]);
      if (job && job.frameCount) rows.push(["Frames", String(job.frameCount)]);
      if (Number.isFinite(el.video.duration)) rows.push(["Duration", fmtTime(el.video.duration)]);
    }
    setProps(el.sourceInfo, rows);
  }

  function renderAnalysis() {
    if (state.kind === "image" && state.image && state.image.detections) {
      const drones = state.image.detections.filter((d) => isThreat(d.class_name) && passesConf(d)).length;
      setStatus(`Done in ${Math.round(state.image.elapsedMs)} ms, including the network.`);
      setProgress(null);
      setProps(el.analysisInfo, [["Model", state.model || "–"], ["Detections", String(state.image.detections.length)], ["Drones", String(drones)]]);
      return;
    }
    const job = state.job;
    if (state.kind !== "video" || !job || !job.status) return;
    const total = job.frameCount || 0;
    const share = total ? (job.framesRead / total) * 100 : null;
    const label = {
      running: `Analysing frame ${job.framesRead}${total ? ` of ${total}` : ""}${share !== null ? ` (${Math.round(share)}%)` : ""}`,
      done: `Done. Analysed ${job.results.length} frames.`,
      cancelled: `Stopped after ${job.framesRead} frames.`,
      failed: `Failed: ${job.error}`,
    }[job.status] || job.status;
    setStatus(label, job.status === "failed" ? "error" : "");
    setProgress(job.status === "running" ? share ?? 0 : job.status === "done" ? 100 : null);
    const droneResults = job.results.filter(hasDrone);
    renderSource();
    setProps(el.analysisInfo, [
      ["Model", state.model || "–"],
      ["Analysed frames", `${job.results.length}${job.stride > 1 ? ` (every ${job.stride}${job.stride === 2 ? "nd" : "th"})` : ""}`],
      ["Detect time", job.avgMs ? `${Math.round(job.avgMs)} ms per frame` : "–"],
      ["Frames with a drone", String(droneResults.length)],
      ["First drone", droneResults.length ? fmtTime(droneResults[0].index / job.fps) : "None yet"],
    ]);
  }

  function addCounts(dets) {
    for (const d of dets) state.counts.set(d.class_name, (state.counts.get(d.class_name) || 0) + 1);
  }

  function renderClassToggles() {
    const names = [...new Set([...KNOWN_CLASSES, ...state.counts.keys()])];
    el.classToggles.innerHTML = names.map((n) => `
      <label class="class-toggle">
        <input type="checkbox" value="${escapeHtml(n)}" ${state.hidden.has(n) ? "" : "checked"}>
        <span class="swatch" style="--c:${colorOf(n)}" data-threat="${isThreat(n)}"></span>
        <span>${escapeHtml(n)}${isThreat(n) ? " (threat)" : ""}</span>
        <span class="count">${state.counts.get(n) || 0}</span>
      </label>`).join("");
  }

  // ---------- timeline ----------
  function timelineTotal() {
    const j = state.job;
    if (!j) return 1;
    const last = j.results.length ? j.results[j.results.length - 1].index + 1 : 0;
    return Math.max(j.frameCount || 0, j.framesRead || 0, last, 1);
  }

  function buildTimeline() {
    const job = state.job;
    const c = el.timeline;
    if (!job || el.timelineWrap.hidden) { state.timelineBase = null; return; }
    const dpr = window.devicePixelRatio || 1;
    const W = c.clientWidth, H = c.clientHeight;
    if (!W) return;
    const base = document.createElement("canvas");
    base.width = Math.round(W * dpr); base.height = Math.round(H * dpr);
    const ctx = base.getContext("2d");
    ctx.scale(dpr, dpr);
    const total = timelineTotal();
    ctx.fillStyle = state.colors.pending;
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = state.colors.analysed;
    ctx.fillRect(0, 0, (job.framesRead / total) * W, H);
    ctx.fillStyle = state.colors.drone;
    state.droneRuns = [];
    let runStart = -1, runEnd = -1;
    const flush = () => { if (runStart >= 0) ctx.fillRect((runStart / total) * W, 0, Math.max(1, ((runEnd - runStart) / total) * W), H); };
    for (const r of job.results) {
      if (hasDrone(r)) {
        if (runStart < 0 || r.index > runEnd) { flush(); runStart = r.index; state.droneRuns.push(r.index); }
        runEnd = r.index + job.stride;
      } else if (runStart >= 0 && r.index >= runEnd) { flush(); runStart = -1; }
    }
    flush();
    ctx.strokeStyle = state.colors.stroke;
    ctx.strokeRect(0.5, 0.5, W - 1, H - 1);
    state.timelineBase = base;
    el.prevDrone.disabled = el.nextDrone.disabled = state.droneRuns.length === 0;
  }

  function drawTimeline() {
    const c = el.timeline;
    if (el.timelineWrap.hidden) return;
    const dpr = window.devicePixelRatio || 1;
    const W = c.clientWidth, H = c.clientHeight;
    if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) {
      c.width = Math.round(W * dpr); c.height = Math.round(H * dpr);
      buildTimeline();
    }
    const ctx = c.getContext("2d");
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, c.width, c.height);
    if (state.timelineBase) ctx.drawImage(state.timelineBase, 0, 0);
    if (state.job && state.frameIndex >= 0) {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const x = (state.frameIndex / timelineTotal()) * W;
      ctx.fillStyle = state.colors.fg;
      ctx.fillRect(Math.min(Math.max(x - 1, 0), W - 2), 0, 2, H);
    }
  }

  function jumpDrone(direction) {
    const runs = state.droneRuns;
    if (!runs.length) return;
    const cur = state.frameIndex;
    const target = direction > 0 ? runs.find((f) => f > cur) : [...runs].reverse().find((f) => f < cur);
    if (target === undefined) { toast(direction > 0 ? "No later drone." : "No earlier drone."); return; }
    el.video.pause();
    seekFrame(target);
  }

  // ---------- save ----------
  function saveFrame() {
    const media = state.kind === "image" ? el.image : el.video;
    const w = state.kind === "image" ? el.image.naturalWidth : el.video.videoWidth;
    const h = state.kind === "image" ? el.image.naturalHeight : el.video.videoHeight;
    const src = sourceSize();
    if (!w || !h || !src) { toast("Nothing to save: the media is not shown.", "error"); return; }
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    const ctx = c.getContext("2d");
    ctx.drawImage(media, 0, 0, w, h);
    drawDetections(ctx, state.visible, { x: 0, y: 0, sx: w / src[0], sy: h / src[1], W: w, H: h, font: Math.max(12, Math.round(w / 90)) }, -1);
    const stem = state.file.name.replace(/\.[^.]+$/, "");
    const suffix = state.kind === "video" ? `-frame-${state.frameIndex}` : "";
    c.toBlob((blob) => {
      if (!blob) { toast("Could not save the frame.", "error"); return; }
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `${stem}${suffix}-detections.png`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    }, "image/png");
  }

  // ---------- theme ----------
  function applyThemeButton() {
    const dark = document.documentElement.dataset.theme !== "light";
    const label = dark ? "Switch to light theme" : "Switch to dark theme";
    el.themeBtn.setAttribute("aria-label", label);
    el.themeBtn.title = label;
    el.themeBtn.innerHTML = dark
      ? '<svg class="icon" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="3.5"/><path d="M10 2v2M10 16v2M2 10h2M16 10h2M4.3 4.3l1.4 1.4M14.3 14.3l1.4 1.4M4.3 15.7l1.4-1.4M14.3 5.7l1.4-1.4"/></svg>'
      : '<svg class="icon" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 3a7 7 0 1 0 7 7 5.5 5.5 0 0 1-7-7Z"/></svg>';
  }
  function toggleTheme() {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("uavsd.theme", next); } catch { /* private mode */ }
    applyThemeButton();
    readColors();
    renderClassToggles();
    renderFrame();
    buildTimeline();
    drawTimeline();
  }

  // ---------- events ----------
  el.openBtn.onclick = el.emptyOpenBtn.onclick = () => el.fileInput.click();
  el.fileInput.onchange = () => { openFile(el.fileInput.files[0]); el.fileInput.value = ""; };
  el.clearBtn.onclick = () => clearAll();
  el.stopBtn.onclick = () => stopAnalysis();
  el.saveBtn.onclick = () => saveFrame();
  el.themeBtn.onclick = () => toggleTheme();
  el.prevDrone.onclick = () => jumpDrone(-1);
  el.nextDrone.onclick = () => jumpDrone(1);

  el.minConf.oninput = () => {
    state.minConf = Number(el.minConf.value);
    el.minConfValue.textContent = pct(state.minConf);
    renderFrame();
    renderAnalysis();
    buildTimeline();
    drawTimeline();
  };
  el.classToggles.onchange = (e) => {
    const box = e.target;
    if (box.type !== "checkbox") return;
    if (box.checked) state.hidden.delete(box.value); else state.hidden.add(box.value);
    renderFrame();
  };
  el.detList.onmouseover = (e) => {
    const row = e.target.closest(".det-row");
    const i = row ? Number(row.dataset.i) : -1;
    if (i !== state.hover) { state.hover = i; drawOverlay(); for (const r of el.detList.children) r.dataset.hover = String(Number(r.dataset.i) === i); }
  };
  el.detList.onmouseleave = () => { state.hover = -1; drawOverlay(); for (const r of el.detList.children) r.dataset.hover = "false"; };

  const timelineSeek = (e) => {
    const rect = el.timeline.getBoundingClientRect();
    seekFrame(Math.floor(((e.clientX - rect.left) / rect.width) * timelineTotal()));
  };
  el.timeline.onpointerdown = (e) => { el.timeline.setPointerCapture(e.pointerId); timelineSeek(e); };
  el.timeline.onpointermove = (e) => { if (e.buttons & 1) timelineSeek(e); };
  el.timeline.onkeydown = (e) => {
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      const step = Math.max(1, Math.round(timelineTotal() / 100));
      seekFrame(state.frameIndex + (e.key === "ArrowRight" ? step : -step));
    }
  };

  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target;
    if (t instanceof HTMLInputElement || t instanceof HTMLSelectElement || t instanceof HTMLTextAreaElement) return;
    const video = state.kind === "video";
    if (e.key === "o" || e.key === "O") { e.preventDefault(); el.fileInput.click(); }
    else if (video && e.key === " " && t !== el.video && !(t instanceof HTMLButtonElement)) {
      e.preventDefault(); if (el.video.paused) el.video.play(); else el.video.pause();
    } else if (video && (e.key === "," || e.key === ".")) {
      e.preventDefault(); el.video.pause(); seekFrame(state.frameIndex + (e.key === "." ? 1 : -1));
    } else if (video && (e.key === "[" || e.key === "]")) { e.preventDefault(); jumpDrone(e.key === "]" ? 1 : -1); }
  });

  let dragDepth = 0;
  const hasFiles = (e) => e.dataTransfer && [...e.dataTransfer.types].includes("Files");
  window.addEventListener("dragenter", (e) => { if (hasFiles(e)) { dragDepth += 1; el.dragmask.hidden = false; } });
  window.addEventListener("dragleave", () => { dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth) el.dragmask.hidden = true; });
  window.addEventListener("dragover", (e) => { if (hasFiles(e)) e.preventDefault(); });
  window.addEventListener("drop", (e) => {
    if (!hasFiles(e)) return;
    e.preventDefault();
    dragDepth = 0;
    el.dragmask.hidden = true;
    openFile(e.dataTransfer.files[0]);
  });
  window.addEventListener("pagehide", () => { if (state.job) deleteJob(state.job.id); });

  new ResizeObserver(() => resizeOverlay()).observe(el.stage);
  new ResizeObserver(() => drawTimeline()).observe(el.timeline);

  readColors();
  applyThemeButton();
  clearAll();
  checkHealth();
  setInterval(checkHealth, 5000);
})();
