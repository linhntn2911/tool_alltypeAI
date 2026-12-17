function showToast(msg, type = "success") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = `toast badge-${type}`;
  el.style.display = "block";
  setTimeout(() => { el.style.display = "none"; }, 3200);
}

function switchView(viewId) {
  document.querySelectorAll("video, audio").forEach((m) => { try { m.pause(); } catch { } });
  document.querySelectorAll(".view-panel").forEach((p) => p.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
  const panel = document.getElementById(`view-${viewId}`);
  if (panel) panel.classList.add("active");
  const btn = document.querySelector(`.nav-item[data-view="${viewId}"]`);
  if (btn) btn.classList.add("active");
  if (viewId === "video-ai-studio") initLumReelsStudio();
}

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

function updatePromptChars() {
  const val = document.getElementById("img-prompt").value || "";
  document.getElementById("prompt-chars").textContent = `${val.length} ký tự`;
}
document.getElementById("img-prompt")?.addEventListener("input", updatePromptChars);

const RATIO_LABELS = {
  "1:1": "1:1 • Vuông",
  "16:9": "16:9 • Ngang YouTube",
  "9:16": "9:16 • Dọc Reels/TikTok",
  "4:3": "4:3 • Cổ điển",
  "3:4": "3:4 • Dọc Portrait",
  "3:2": "3:2 • Ảnh máy cơ",
};

document.querySelectorAll(".ratio-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".ratio-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const r = btn.dataset.ratio;
    document.getElementById("ratio-label").textContent = RATIO_LABELS[r] || r;
    document.getElementById("preview-ratio-pill").textContent = `Khung ${r}`;
  });
});

async function apiJson(url, options = {}) {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(data.detail || `HTTP ${resp.status}`);
  return data;
}

async function refreshBootstrap() {
  try {
    const data = await apiJson("/studio/api/bootstrap");
    const { total, active } = data.accounts_summary;

    document.getElementById("sb-pool").textContent = `${active}/${total} sẵn sàng`;
    document.getElementById("top-pool-pill").textContent = `👤 Tài khoản (${active}/${total} bật)`;
    document.getElementById("nav-acc-count").textContent = String(total);
    document.getElementById("nav-muse-count").textContent = String(active);

    const drv = data.driver;
    document.getElementById("sb-driver").textContent = drv.ready ? "Ready" : "Missing Chrome";
    document.getElementById("sb-proxy").textContent = data.proxy.enabled ? "On" : "Direct";
    document.getElementById("sb-gemini").textContent = data.gemini.active ? "Active" : "Chưa bật";

    document.getElementById("gemini-model").value = data.gemini.default_model || "gemini-2.5-flash";
    document.getElementById("proxy-enabled").value = String(data.proxy.enabled);
    document.getElementById("proxy-scheme").value = data.proxy.scheme || "http";
    document.getElementById("proxy-host").value = data.proxy.host || "";
    document.getElementById("proxy-port").value = data.proxy.port || 8080;

    const logs = data.logs || [];
    document.getElementById("nav-logs-count").textContent = String(logs.length);
    await loadAccounts();
    await loadLibrary();
  } catch (err) {
    showToast(`Lỗi tải trạng thái: ${err.message}`, "danger");
  }
}

function renderHistory(logs) {
  const container = document.getElementById("history-list");
  if (!logs.length) {
    container.innerHTML = `<div style="color:var(--text-muted); font-size:12px;">Chưa có lịch sử tạo gần đây.</div>`;
    return;
  }
  container.innerHTML = logs.map((l) => `
    <div class="history-item">
      <div class="history-thumb">AI</div>
      <div style="min-width:0; flex:1;">
        <div style="font-weight:600; font-size:12px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${l.endpoint}</div>
        <div style="margin-top:3px; display:flex; gap:6px; align-items:center;">
          <span class="pill-green">${l.model || "muse"}</span>
          <span class="mono" style="color:var(--text-muted);">${l.latency_ms}ms</span>
        </div>
      </div>
    </div>
  `).join("");
}

let refImagesB64 = [];
document.getElementById("ref-files-input")?.addEventListener("change", async (e) => {
  const files = Array.from(e.target.files || []).slice(0, 4);
  refImagesB64 = await Promise.all(files.map((f) => new Promise((res) => {
    const r = new FileReader();
    r.onload = () => res(String(r.result || ""));
    r.readAsDataURL(f);
  })));
  document.getElementById("ref-count-pill").textContent = `${refImagesB64.length}/4 ảnh đã chọn`;
});

async function enhancePrompt() {
  const el = document.getElementById("img-prompt");
  const prompt = el.value.trim();
  if (!prompt) return showToast("Nhập prompt trước khi nâng cấp.", "warning");
  try {
    const res = await apiJson("/studio/api/prompt/enhance", { method: "POST", body: JSON.stringify({ prompt }) });
    el.value = res.prompt;
    updatePromptChars();
    showToast("Đã nâng cấp prompt.");
  } catch (err) { showToast(err.message, "danger"); }
}

let thumbCards = [];

function renderThumbStrip() {
  const strip = document.getElementById("thumb-strip");
  if (!strip) return;
  const slots = [];
  for (let i = 0; i < 4; i++) {
    const card = thumbCards[i];
    if (!card) {
      slots.push(`<div class="thumb-slot"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/></svg></div>`);
      continue;
    }
    if (card.pending) {
      slots.push(`
        <div class="thumb-slot" style="background:#EFF3F8;">
          <div style="flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; padding:8px; text-align:center;">
            <span class="badge badge-primary" style="margin-bottom:4px;">Khung ${card.aspect_ratio || "9:16"}</span>
            <div style="font-size:11.5px; font-weight:600; color:var(--primary);">Đang tạo (${card.progress || 5}%)...</div>
          </div>
          <div class="thumb-meta-bar">
            <span style="white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:110px;">${card.prompt || "..."}</span>
            <span>⏳</span>
          </div>
        </div>
      `);
      continue;
    }
    const safePrompt = (card.prompt || "").replace(/'/g, "\\'");
    const timeStr = card.created_at ? new Date(card.created_at).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" }) : "";
    slots.push(`
      <div class="thumb-slot">
        <div class="thumb-img-wrap">
          <img src="${card.url}" onclick="previewAsset('${card.url}', 'image', '${safePrompt}', '${card.aspect_ratio || ""}')">
          <span class="thumb-ratio-badge">🖼 ${card.aspect_ratio || "9:16"}</span>
          <div class="thumb-overlay-actions">
            <button class="thumb-pill-btn" onclick="sendToOutfit('${card.url}')">👕 Thay đồ</button>
            <button class="thumb-pill-btn" onclick="createVariation('${safePrompt}', '${card.url}')">⧉ Biến thể</button>
            <button class="thumb-pill-btn" onclick="sendToVideo('${safePrompt}')">🎥 Tạo video</button>
          </div>
        </div>
        <div class="thumb-meta-bar">
          <div class="thumb-meta-info">
            <div class="thumb-meta-title">img_${(card.asset_id || "").slice(0, 6)}</div>
            <div class="thumb-meta-sub">${timeStr ? timeStr + " • " : ""}${card.provider || "Muse AI"}</div>
          </div>
          <div class="thumb-action-group">
            <button class="thumb-sq-btn" title="Tạo lại" onclick="regeneratePrompt('${safePrompt}')">↻</button>
            <button class="thumb-sq-btn" title="Copy prompt" onclick="copyPromptText('${safePrompt}')">❐</button>
            <a class="thumb-sq-btn" href="${card.url}" download title="Tải xuống">↓</a>
            <button class="thumb-sq-btn danger" title="Xóa" onclick="deleteMedia('${card.asset_id}')">🗑</button>
          </div>
        </div>
      </div>
    `);
  }
  strip.innerHTML = slots.join("");
}

async function generateImages(overrideRefs = null, isVariation = false) {
  const prompt = document.getElementById("img-prompt").value.trim();
  if (!prompt) return showToast("Vui lòng nhập mô tả ảnh.", "warning");
  const aspect_ratio = document.querySelector(".ratio-btn.active")?.dataset.ratio || "9:16";
  const negative_prompt = document.getElementById("img-negative")?.value || "";
  const batch = Boolean(document.getElementById("img-batch")?.checked);
  const provider = document.getElementById("img-provider")?.value || "auto";
  const account_id = document.getElementById("pool-account-select")?.value || null;
  const count = Number(document.getElementById("img-count")?.value || 1);
  const remove_background = (document.getElementById("img-bg-mode")?.value || "default") === "remove";
  const canvas = document.getElementById("main-preview-canvas");

  let effectivePrompt = prompt;
  let effectiveBatch = batch;
  if (!batch && count > 1) {
    effectivePrompt = Array(count).fill(prompt).join("\n");
    effectiveBatch = true;
  }

  const pendingCard = { pending: true, progress: 5, aspect_ratio, prompt };
  // New prompt starts a fresh 4-slot strip; Biến thể appends to current strip
  thumbCards = isVariation ? [pendingCard, ...thumbCards].slice(0, 4) : [pendingCard];
  renderThumbStrip();

  const renderProgress = (pct, msg) => {
    pendingCard.progress = pct;
    renderThumbStrip();
    canvas.innerHTML = `
      <div style="width:100%; max-width:340px; text-align:center;">
        <div style="font-size:28px; font-weight:700; color:var(--primary); margin-bottom:6px;">${pct}%</div>
        <div style="height:10px; background:#E2E8F0; border-radius:999px; overflow:hidden; margin-bottom:10px;">
          <div style="height:100%; width:${pct}%; background:var(--primary); transition:width 250ms ease;"></div>
        </div>
        <div style="font-size:12.5px; color:var(--text-secondary);">${msg || "Đang tạo hình ảnh..."}</div>
      </div>
    `;
  };

  try {
    renderProgress(5, "Đang khởi tạo tác vụ...");
    const start = await apiJson("/v1/images/generations/async", {
      method: "POST",
      body: JSON.stringify({
        prompt: effectivePrompt,
        negative_prompt,
        aspect_ratio,
        batch: effectiveBatch,
        style: selectedStyleId,
        provider,
        account_id,
        reference_images: overrideRefs || refImagesB64,
        remove_background,
      }),
    });
    const taskId = start.task_id;
    let items = [];
    while (true) {
      await new Promise((r) => setTimeout(r, 450));
      const t = await apiJson(`/v1/tasks/${taskId}`);
      const msg = t.result?.message || "Đang xử lý...";
      renderProgress(t.progress ?? 10, msg);
      if (t.status === "completed") {
        items = t.result?.data || [];
        break;
      }
      if (t.status === "failed") {
        throw new Error(t.error_message || "Tạo ảnh thất bại");
      }
    }
    thumbCards = thumbCards.filter((c) => c !== pendingCard);
    if (items.length) {
      thumbCards = [...items, ...thumbCards].slice(0, 4);
      renderThumbStrip();
      const first = items[0];
      previewAsset(first.url, "image", first.prompt || "", first.aspect_ratio || aspect_ratio);
    }
    showToast(`Đã tạo ${items.length} ảnh thành công!`);
    await loadLibrary();
  } catch (err) {
    thumbCards = thumbCards.filter((c) => c !== pendingCard);
    renderThumbStrip();
    canvas.innerHTML = `<div class="empty-state-badge">LỖI TẠO ẢNH</div><div style="color:var(--danger); font-size:12.5px; text-align:center; max-width:340px;">${err.message}</div>`;
    showToast(err.message, "danger");
  }
}

function previewAsset(url, assetType = "image", promptText = "", ratio = "") {
  const canvas = document.getElementById("main-preview-canvas");
  if (!canvas) return;
  if (ratio) {
    const pill = document.getElementById("preview-ratio-pill");
    if (pill) pill.textContent = `Khung ${ratio}`;
  }
  const safePrompt = (promptText || "").replace(/'/g, "\\'");
  if (assetType === "video") {
    renderVideoPreview(url, promptText, ratio);
    return;
  }
  canvas.innerHTML = `
    <div class="preview-img-frame"><img src="${url}"></div>
    <div class="floating-tools" style="margin-top:0; flex-shrink:0;">
      <button class="thumb-pill-btn" onclick="sendToOutfit('${url}')">👕 Thay đồ</button>
      <button class="thumb-pill-btn" onclick="createVariation('${safePrompt}', '${url}')">⧉ Biến thể</button>
      <button class="thumb-pill-btn" onclick="sendToVideo('${safePrompt}')">🎥 Tạo video</button>
      <a class="thumb-pill-btn" href="${url}" download style="text-decoration:none;">↓ Tải</a>
    </div>
  `;
}

function sendToOutfit(url) {
  swapPersonSrc = url;
  renderSwapSlots();
  autoMatchSwapRatio();
  switchView("outfit-swap");
  showToast("Đã nạp ảnh vào ô #1 Người mẫu!", "primary");
}

let swapPersonSrc = "";
let swapGarmentSrc = "";
let swapLibTarget = "person";

async function loadTryonOptions() {
  try {
    const opts = await apiJson("/studio/api/tryon-options");
    const cntSel = document.getElementById("swap-count");
    if (cntSel && opts.counts) {
      cntSel.innerHTML = opts.counts.map((c) => `<option value="${c.value}">${c.label}</option>`).join("");
    }
    const bgSel = document.getElementById("swap-bg-mode");
    if (bgSel && opts.backgrounds) {
      bgSel.innerHTML = opts.backgrounds.map((b) => `<option value="${b.id}">${b.label}</option>`).join("");
    }
  } catch { }
}

function autoMatchSwapRatio() {
  const chk = document.getElementById("swap-auto-ratio");
  if (!chk?.checked || !swapPersonSrc) return;
  const img = new Image();
  img.onload = () => {
    if (!img.naturalWidth || !img.naturalHeight) return;
    const ratio = img.naturalWidth / img.naturalHeight;
    const choices = [["1:1", 1], ["16:9", 16 / 9], ["9:16", 9 / 16], ["4:3", 4 / 3], ["3:4", 3 / 4], ["3:2", 3 / 2]];
    let best = "9:16";
    let minDiff = Infinity;
    for (const [label, val] of choices) {
      const diff = Math.abs(ratio - val);
      if (diff < minDiff) { minDiff = diff; best = label; }
    }
    document.querySelectorAll("[data-swap-ratio]").forEach((b) => b.classList.toggle("active", b.dataset.swapRatio === best));
    document.getElementById("swap-ratio-pill").textContent = best;
    document.getElementById("swap-preview-ratio-pill").textContent = `Khung ${best}`;
  };
  img.src = swapPersonSrc;
}

async function openLibraryPickerForSwap(targetSlot) {
  swapLibTarget = targetSlot;
  document.getElementById("swap-lib-title").textContent =
    targetSlot === "person" ? "Chọn ảnh #1 Người mẫu từ Thư viện" : "Chọn ảnh #2 Trang phục từ Thư viện";
  const items = (await apiJson("/studio/api/media?asset_type=image")) || [];
  const body = document.getElementById("swap-lib-body");
  body.innerHTML = items.length
    ? items.map((m) => `
        <div style="cursor:pointer; border:1px solid var(--border-subtle); border-radius:8px; overflow:hidden;" onclick="pickSwapFromLibrary('${m.url}')">
          <img src="${m.url}" style="width:100%; height:130px; object-fit:cover; display:block;">
        </div>
      `).join("")
    : `<div style="color:var(--text-muted);">Chưa có ảnh nào trong Thư viện.</div>`;
  document.getElementById("swap-lib-modal")?.classList.add("open");
}

function closeSwapLibraryPicker() {
  document.getElementById("swap-lib-modal")?.classList.remove("open");
}

function pickSwapFromLibrary(url) {
  if (swapLibTarget === "person") {
    swapPersonSrc = url;
    autoMatchSwapRatio();
  } else {
    swapGarmentSrc = url;
  }
  renderSwapSlots();
  closeSwapLibraryPicker();
}

function renderSwapSlots() {
  const pBox = document.getElementById("swap-person-box");
  const gBox = document.getElementById("swap-garment-box");
  if (pBox) {
    pBox.innerHTML = swapPersonSrc
      ? `<img src="${swapPersonSrc}" style="max-width:100%; max-height:114px; object-fit:contain; border-radius:6px;">`
      : `<span style="font-size:11.5px;">+ Tải ảnh lên</span>`;
  }
  if (gBox) {
    gBox.innerHTML = swapGarmentSrc
      ? `<img src="${swapGarmentSrc}" style="max-width:100%; max-height:114px; object-fit:contain; border-radius:6px;">`
      : `<span style="font-size:11.5px;">+ Tải ảnh lên</span>`;
  }
}

function clearSwapSlot(which) {
  if (which === "person") swapPersonSrc = "";
  else swapGarmentSrc = "";
  renderSwapSlots();
}

function swapOutfitSlots() {
  const tmp = swapPersonSrc;
  swapPersonSrc = swapGarmentSrc;
  swapGarmentSrc = tmp;
  renderSwapSlots();
}

document.getElementById("swap-person")?.addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  swapPersonSrc = await new Promise((res) => { const r = new FileReader(); r.onload = () => res(String(r.result || "")); r.readAsDataURL(file); });
  renderSwapSlots();
  autoMatchSwapRatio();
});

document.getElementById("swap-garment")?.addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  swapGarmentSrc = await new Promise((res) => { const r = new FileReader(); r.onload = () => res(String(r.result || "")); r.readAsDataURL(file); });
  renderSwapSlots();
});

document.querySelectorAll("[data-swap-ratio]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-swap-ratio]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const r = btn.dataset.swapRatio;
    document.getElementById("swap-ratio-pill").textContent = r;
    document.getElementById("swap-preview-ratio-pill").textContent = `Khung ${r}`;
  });
});

async function srcToBase64(src) {
  if (!src) return "";
  if (src.startsWith("data:")) return src;
  const resp = await fetch(src);
  const blob = await resp.blob();
  return await new Promise((res) => { const r = new FileReader(); r.onload = () => res(String(r.result || "")); r.readAsDataURL(blob); });
}

async function createVariation(promptText, sourceUrl = "") {
  if (promptText) {
    document.getElementById("img-prompt").value = `${promptText} (biến thể mới)`;
    updatePromptChars();
  }
  let refs = null;
  if (sourceUrl) {
    try {
      const b64 = await srcToBase64(sourceUrl);
      if (b64) refs = [b64];
    } catch { }
  }
  await generateImages(refs, true);
}

let vidThumbCards = [];

function renderVidThumbStrip() {
  const strip = document.getElementById("vid-thumb-strip");
  if (!strip) return;
  strip.innerHTML = [0, 1, 2, 3].map((i) => {
    const it = vidThumbCards[i];
    if (!it) return `<div class="thumb-slot">🎬</div>`;
    if (it.pending) {
      return `
        <div class="thumb-slot" style="background:#EFF3F8;">
          <div style="flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; padding:8px; text-align:center;">
            <span class="badge badge-primary" style="margin-bottom:4px;">Khung ${it.aspect_ratio || "9:16"}</span>
            <div style="font-size:11.5px; font-weight:600; color:var(--primary);">Đang tạo (${it.progress || 5}%)...</div>
          </div>
          <div class="thumb-meta-bar"><span>${it.prompt || "..."}</span><span>⏳</span></div>
        </div>
      `;
    }
    const sp = (it.prompt || "").replace(/'/g, "\\'");
    const ts = it.created_at ? new Date(it.created_at).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" }) : "";
    return `
      <div class="thumb-slot">
        <div class="thumb-img-wrap" style="cursor:pointer;" onclick="renderVideoPreview('${it.url}', '${sp}', '${it.aspect_ratio || "9:16"}', '${it.asset_id}')">
          <video src="${it.url}#t=0.1" preload="metadata" muted playsinline style="width:100%;height:100%;object-fit:cover;"></video>
          <span class="thumb-ratio-badge">🎥 ${it.aspect_ratio || "9:16"} • ${it.duration_s || vidDurationS}s</span>
        </div>
        <div class="thumb-meta-bar">
          <div class="thumb-meta-info">
            <div class="thumb-meta-title">vid_${(it.asset_id || "").slice(0, 6)}</div>
            <div class="thumb-meta-sub">${ts ? ts + " • " : ""}${it.provider || "Muse AI"}</div>
          </div>
          <div class="thumb-action-group">
            <button class="thumb-sq-btn" title="Tạo lại" onclick="regenerateVideo('${sp}')">↻</button>
            <button class="thumb-sq-btn" title="Copy prompt" onclick="copyPromptText('${sp}')">❐</button>
            <a class="thumb-sq-btn" href="${it.url}" download title="Tải xuống">↓</a>
            <button class="thumb-sq-btn danger" title="Xóa" onclick="deleteVideoAsset('${it.asset_id}')">🗑</button>
          </div>
        </div>
      </div>
    `;
  }).join("");
}

let allMediaCache = [];

function formatRelativeTime(iso) {
  if (!iso) return "";
  const diffS = Math.max(0, Math.floor((Date.now() - new Date(iso).getTime()) / 1000));
  if (diffS < 60) return "Vừa xong";
  if (diffS < 3600) return `${Math.floor(diffS / 60)} phút trước`;
  if (diffS < 86400) return `${Math.floor(diffS / 3600)} giờ trước`;
  return `${Math.floor(diffS / 86400)} ngày trước`;
}

function openHistoryItem(url, assetType, promptText, ratio, provider, assetId, durationS = 8) {
  const basePrompt = (promptText || "").replace(/\s*\(biến thể mới\)\s*$/i, "").trim();
  const groupItems = allMediaCache
    .filter((m) => m.asset_type === assetType && (m.prompt || "").replace(/\s*\(biến thể mới\)\s*$/i, "").trim() === basePrompt)
    .slice(0, 4);

  if (assetType === "video") {
    switchView("video-gen");
    vidThumbCards = groupItems.length
      ? groupItems
      : [{ url, asset_type: assetType, prompt: promptText, aspect_ratio: ratio || "9:16", provider, asset_id: assetId, duration_s: durationS }];
    renderVidThumbStrip();
    if (promptText) document.getElementById("vid-prompt").value = promptText;
    renderVideoPreview(url, promptText, ratio || "9:16", assetId);
    return;
  }
  if (assetType === "image") {
    switchView("image-gen");
    thumbCards = groupItems.length
      ? groupItems
      : [{ url, asset_type: assetType, prompt: promptText, aspect_ratio: ratio, provider, asset_id: assetId }];
    renderThumbStrip();
    if (promptText) {
      document.getElementById("img-prompt").value = promptText;
      updatePromptChars();
    }
  }
  previewAsset(url, assetType, promptText, ratio);
}

function sendToVideo(promptText) {
  switchView("video-gen");
  if (promptText) document.getElementById("vid-prompt").value = promptText;
  showToast("Đã chuyển sang Tạo video!", "primary");
}

function readFileB64(inputEl) {
  const file = inputEl?.files?.[0];
  if (!file) return Promise.resolve("");
  return new Promise((res) => { const r = new FileReader(); r.onload = () => res(String(r.result || "")); r.readAsDataURL(file); });
}

async function runOutfitSwap() {
  const person_image = await srcToBase64(swapPersonSrc);
  const garment_image = await srcToBase64(swapGarmentSrc);
  if (!person_image || !garment_image) return showToast("Chọn đủ ảnh #1 Người mẫu và #2 Trang phục.", "warning");
  const prompt = (document.getElementById("swap-prompt").value || "").trim() || "Thay đổi trang phục giữ nguyên khuôn mặt và dáng người";
  const aspect_ratio = document.querySelector("[data-swap-ratio].active")?.dataset.swapRatio || "9:16";
  const count = Number(document.getElementById("swap-count")?.value || 1);
  const background_mode = document.getElementById("swap-bg-mode")?.value || "keep_original";
  const account_id = document.getElementById("swap-account-select")?.value || null;
  const stage = document.getElementById("swap-result");
  const strip = document.getElementById("swap-thumb-strip");

  const renderProgress = (pct, msg) => {
    stage.innerHTML = `
      <div style="width:100%; max-width:340px; text-align:center;">
        <div style="font-size:28px; font-weight:700; color:var(--primary); margin-bottom:6px;">${pct}%</div>
        <div style="height:10px; background:#E2E8F0; border-radius:999px; overflow:hidden; margin-bottom:10px;">
          <div style="height:100%; width:${pct}%; background:var(--primary); transition:width 250ms ease;"></div>
        </div>
        <div style="font-size:12.5px; color:var(--text-secondary);">${msg || "Đang thay đổi trang phục..."}</div>
      </div>
    `;
  };

  try {
    renderProgress(5, "Đang khởi tạo tác vụ...");
    const start = await apiJson("/v1/images/edits/async", {
      method: "POST",
      body: JSON.stringify({ person_image, garment_image, prompt, aspect_ratio, count, background_mode, account_id }),
    });
    let items = [];
    while (true) {
      await new Promise((r) => setTimeout(r, 450));
      const t = await apiJson(`/v1/tasks/${start.task_id}`);
      renderProgress(t.progress ?? 10, t.result?.message || "Đang xử lý...");
      if (t.status === "completed") { items = t.result?.data || []; break; }
      if (t.status === "failed") throw new Error(t.error_message || "Thay trang phục thất bại");
    }
    if (items.length) {
      stage.innerHTML = `<div class="preview-img-frame"><img src="${items[0].url}"></div>`;
      if (strip) {
        const slots = [];
        for (let i = 0; i < 4; i++) {
          const it = items[i];
          if (!it) { slots.push(`<div class="thumb-slot">🖼</div>`); continue; }
          const sp = (it.prompt || "").replace(/'/g, "\\'");
          const ts = it.created_at ? new Date(it.created_at).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" }) : "";
          slots.push(`
            <div class="thumb-slot">
              <div class="thumb-img-wrap">
                <img src="${it.url}" onclick="document.getElementById('swap-result').innerHTML='<div class=\\'preview-img-frame\\'><img src=\\'${it.url}\\'></div>'">
                <span class="thumb-ratio-badge">🖼 ${it.aspect_ratio || aspect_ratio}</span>
              </div>
              <div class="thumb-meta-bar">
                <div class="thumb-meta-info">
                  <div class="thumb-meta-title">tryon_${(it.asset_id || "").slice(0, 5)}</div>
                  <div class="thumb-meta-sub">${ts ? ts + " • " : ""}${it.provider || "Muse AI"}</div>
                </div>
                <div class="thumb-action-group">
                  <button class="thumb-sq-btn" title="Chạy lại" onclick="runOutfitSwap()">↻</button>
                  <button class="thumb-sq-btn" title="Copy prompt" onclick="copyPromptText('${sp}')">❐</button>
                  <a class="thumb-sq-btn" href="${it.url}" download title="Tải xuống">↓</a>
                  <button class="thumb-sq-btn danger" title="Xóa" onclick="deleteMedia('${it.asset_id}')">🗑</button>
                </div>
              </div>
            </div>
          `);
        }
        strip.innerHTML = slots.join("");
      }
    }
    showToast(`Đã tạo ${items.length} ảnh thay trang phục!`);
    await loadLibrary();
  } catch (err) {
    stage.innerHTML = `<div class="empty-state-badge">LỖI THAY TRANG PHỤC</div><div style="color:var(--danger); font-size:12.5px;">${err.message}</div>`;
    showToast(err.message, "danger");
  }
}

let videoOptions = null;
let vidRefsB64 = [];
let vidDurationS = 8;
let vidMode = "ref";

async function loadVideoOptions() {
  try {
    videoOptions = await apiJson("/studio/api/video-options");
    const durGrid = document.getElementById("vid-dur-grid");
    if (durGrid && videoOptions.durations) {
      durGrid.innerHTML = videoOptions.durations.map((d) => `
        <button type="button" class="ratio-btn ${d.seconds === vidDurationS ? "active" : ""}" style="height:auto; padding:5px 2px;" onclick="selectVideoDuration(${d.seconds})">
          <div>${d.label}</div><div style="font-size:9.5px; font-weight:400; opacity:0.8;">${d.sub}</div>
        </button>
      `).join("");
    }
    const cntSel = document.getElementById("vid-count");
    if (cntSel && videoOptions.clip_counts) {
      cntSel.innerHTML = videoOptions.clip_counts.map((n) => `<option value="${n}">${n}</option>`).join("");
    }
  } catch { }
}

function setVideoMode(mode) {
  vidMode = mode;
  document.getElementById("vid-mode-text")?.classList.toggle("active", mode === "text");
  document.getElementById("vid-mode-ref")?.classList.toggle("active", mode === "ref");
  const box = document.getElementById("vid-ref-box");
  if (box) box.style.display = mode === "ref" ? "block" : "none";
}

function selectVideoDuration(sec) {
  vidDurationS = sec;
  document.getElementById("vid-dur-pill").textContent = `${sec} giây`;
  const r = document.querySelector("[data-vid-ratio].active")?.dataset.vidRatio || "9:16";
  document.getElementById("vid-preview-pill").textContent = `Khung ${r} • ${sec}s`;
  loadVideoOptions();
}

document.querySelectorAll("[data-vid-ratio]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-vid-ratio]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const r = btn.dataset.vidRatio;
    document.getElementById("vid-ratio-pill").textContent = r;
    document.getElementById("vid-preview-pill").textContent = `Khung ${r} • ${vidDurationS}s`;
  });
});

document.getElementById("vid-ref-input")?.addEventListener("change", async (e) => {
  const files = Array.from(e.target.files || []).slice(0, 6);
  vidRefsB64 = await Promise.all(files.map((f) => new Promise((res) => { const r = new FileReader(); r.onload = () => res(String(r.result || "")); r.readAsDataURL(f); })));
  document.getElementById("vid-ref-pill").textContent = `${vidRefsB64.length}/6 ảnh`;
});

async function openVideoTemplates() {
  if (!videoOptions) await loadVideoOptions();
  const body = document.getElementById("prompt-templates-body");
  if (body && videoOptions?.prompt_templates) {
    body.innerHTML = videoOptions.prompt_templates.map((grp) => `
      <div>
        <div class="tpl-category-title">${grp.category}</div>
        ${(grp.items || []).map((txt) => `
          <button type="button" class="tpl-item-btn" onclick="document.getElementById('vid-prompt').value='${txt.replace(/'/g, "\\'")}'; closePromptTemplates();">${txt}</button>
        `).join("")}
      </div>
    `).join("");
  }
  document.getElementById("prompt-templates-modal")?.classList.add("open");
}

function renderVideoPreview(url, promptText = "", ratio = "9:16", assetId = "") {
  const stage = document.getElementById("vid-result");
  if (!stage) return;
  const sp = (promptText || "").replace(/'/g, "\\'");
  stage.innerHTML = `
    <div class="preview-img-frame"><video id="active-preview-video" src="${url}" controls autoplay style="max-width:100%; max-height:100%; border-radius:10px;"></video></div>
    <div class="floating-tools" style="margin-top:0; flex-shrink:0;">
      <button class="icon-btn" title="Tạo lại" onclick="regenerateVideo('${sp}')">↻</button>
      <button class="icon-btn" title="Copy prompt" onclick="copyPromptText('${sp}')">❐</button>
      <button class="icon-btn" title="Phát / Dừng" onclick="togglePreviewVideoPlay()">▶</button>
      <button class="icon-btn" title="Xem toàn màn hình" onclick="fullscreenPreviewVideo()">👁</button>
      <a class="icon-btn" href="${url}" download title="Tải xuống" style="text-decoration:none;">↓</a>
      ${assetId ? `<button class="icon-btn" title="Xóa" onclick="deleteVideoAsset('${assetId}')">🗑</button>` : ""}
    </div>
  `;
}

function togglePreviewVideoPlay() {
  const v = document.getElementById("active-preview-video");
  if (!v) return;
  if (v.paused) v.play();
  else v.pause();
}

function fullscreenPreviewVideo() {
  const v = document.getElementById("active-preview-video");
  if (!v) return;
  if (v.requestFullscreen) v.requestFullscreen();
}

function regenerateVideo(promptText) {
  if (promptText) document.getElementById("vid-prompt").value = promptText;
  generateVideo(true);
}

async function deleteVideoAsset(assetId) {
  await deleteMedia(assetId);
  vidThumbCards = vidThumbCards.filter((c) => c.asset_id !== assetId);
  renderVidThumbStrip();
  const stage = document.getElementById("vid-result");
  if (stage) stage.innerHTML = `<div class="empty-state-badge">ĐÃ XÓA VIDEO</div>`;
}

async function generateVideo(isRegenerate = false) {
  const prompt = document.getElementById("vid-prompt").value.trim();
  if (!prompt) return showToast("Nhập prompt cảnh quay.", "warning");
  const aspect_ratio = document.querySelector("[data-vid-ratio].active")?.dataset.vidRatio || "9:16";
  const provider = document.getElementById("vid-provider")?.value || "auto";
  const count = Number(document.getElementById("vid-count")?.value || 1);
  const character_lock = Boolean(document.getElementById("vid-char-lock")?.checked);
  const color_lock = Boolean(document.getElementById("vid-color-lock")?.checked);
  const account_id = document.getElementById("vid-account-select")?.value || null;
  const reference_images = vidMode === "ref" ? vidRefsB64 : [];
  const stage = document.getElementById("vid-result");

  const samePrompt = vidThumbCards.length && vidThumbCards[0]?.prompt === prompt;
  const pendingCard = { pending: true, progress: 5, aspect_ratio, prompt };
  vidThumbCards = (isRegenerate || samePrompt) ? [pendingCard, ...vidThumbCards].slice(0, 4) : [pendingCard];
  renderVidThumbStrip();

  const renderProgress = (pct, msg) => {
    pendingCard.progress = pct;
    renderVidThumbStrip();
    stage.innerHTML = `
      <div style="width:100%; max-width:340px; text-align:center;">
        <div style="font-size:28px; font-weight:700; color:var(--primary); margin-bottom:6px;">${pct}%</div>
        <div style="height:10px; background:#E2E8F0; border-radius:999px; overflow:hidden; margin-bottom:10px;">
          <div style="height:100%; width:${pct}%; background:var(--primary); transition:width 250ms ease;"></div>
        </div>
        <div style="font-size:12.5px; color:var(--text-secondary);">${msg || "Đang tạo video..."}</div>
      </div>
    `;
  };

  try {
    renderProgress(5, "Đang khởi tạo tạo video...");
    const start = await apiJson("/v1/videos/async", {
      method: "POST",
      body: JSON.stringify({ prompt, aspect_ratio, provider, duration_s: vidDurationS, count, character_lock, color_lock, reference_images, account_id }),
    });
    let items = [];
    while (true) {
      await new Promise((r) => setTimeout(r, 500));
      const t = await apiJson(`/v1/tasks/${start.task_id}`);
      renderProgress(t.progress ?? 10, t.result?.message || "Đang tạo video...");
      if (t.status === "completed") { items = t.result?.data || (t.result?.asset ? [t.result.asset] : []); break; }
      if (t.status === "failed") throw new Error(t.error_message || "Tạo video thất bại");
    }
    vidThumbCards = vidThumbCards.filter((c) => c !== pendingCard);
    if (items.length) {
      vidThumbCards = [...items, ...vidThumbCards].slice(0, 4);
      renderVidThumbStrip();
      const first = items[0];
      renderVideoPreview(first.url, first.prompt || prompt, first.aspect_ratio || aspect_ratio, first.asset_id);
    }
    showToast(`Đã tạo ${items.length} video thành công!`);
    await loadLibrary();
  } catch (err) {
    vidThumbCards = vidThumbCards.filter((c) => c !== pendingCard);
    renderVidThumbStrip();
    stage.innerHTML = `<div class="empty-state-badge">LỖI TẠO VIDEO</div><div style="color:var(--danger); font-size:12.5px;">${err.message}</div>`;
    showToast(err.message, "danger");
  }
}

// Feature 003: Review Affiliate
let prProjectId = null;
let prScenes = [];
let prAnalysisSummary = "";

async function loadProductReviewOptions() {
  try {
    const opts = await apiJson("/studio/api/product/options");
    document.getElementById("pr-category").innerHTML = opts.categories.map((c) => `<option value="${c.id}">${c.label}</option>`).join("");
    document.getElementById("pr-interaction").innerHTML = opts.interaction_modes.map((m) => `<option value="${m.id}">${m.label}</option>`).join("");
    document.getElementById("pr-region").innerHTML = opts.dialogue_regions.map((r) => `<option value="${r.id}">${r.label}</option>`).join("");
    document.getElementById("pr-style").innerHTML = opts.styles.map((s) => `<option value="${s.id}">${s.name}</option>`).join("");
  } catch { }
}

async function analyzeProduct() {
  const image_b64 = await readFileB64(document.getElementById("pr-img-product"));
  const prod_name = document.getElementById("pr-name").value.trim();
  const category_id = document.getElementById("pr-category").value;
  try {
    const res = await apiJson("/studio/api/gemini/product/analyze-image", {
      method: "POST",
      body: JSON.stringify({ image_b64, category_id, prod_name }),
    });
    prProjectId = res.project_id;
    prAnalysisSummary = res.summary || "";
    if (!prod_name && res.prod_name) document.getElementById("pr-name").value = res.prod_name;
    const box = document.getElementById("pr-analysis-box");
    box.style.display = "block";
    box.textContent = res.summary;
    showToast("Đã phân tích sản phẩm!");
  } catch (err) { showToast(err.message, "danger"); }
}

async function generateProductScript() {
  const prod_name = document.getElementById("pr-name").value.trim() || "Sản phẩm";
  const category_id = document.getElementById("pr-category").value;
  const category_label = document.getElementById("pr-category").selectedOptions[0]?.textContent || "Đồ gia dụng";
  const style_id = document.getElementById("pr-style").value;
  const dialogue_region = document.getElementById("pr-region").value;
  const interaction_mode = document.getElementById("pr-interaction").value;
  const preserve_packaging_labels = document.getElementById("pr-preserve-labels").checked;
  const pov_hands_only = document.getElementById("pr-pov-hands").checked;
  try {
    const res = await apiJson("/studio/api/gemini/product/generate-script", {
      method: "POST",
      body: JSON.stringify({
        project_id: prProjectId, category_id, category_label, prod_name, style_id,
        dialogue_region, interaction_mode, preserve_packaging_labels, pov_hands_only, scene_count: 4,
      }),
    });
    prScenes = res.scenes || [];
    renderProductScenes();
    showToast(`Đã sinh ${prScenes.length} phân cảnh review!`);
  } catch (err) { showToast(err.message, "danger"); }
}

function renderProductScenes() {
  document.getElementById("pr-scenes-count").textContent = `${prScenes.length} cảnh`;
  const list = document.getElementById("pr-scenes-list");
  list.innerHTML = prScenes.map((s, idx) => `
    <div class="navy-card" style="padding:12px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <strong>Cảnh ${s.scene_id || idx + 1}: ${s.title || ""}</strong>
        <span class="pill-green">${s.duration || 6}s</span>
      </div>
      <label>Prompt hình ảnh</label>
      <textarea id="pr-vp-${idx}" rows="2" style="margin-bottom:8px;">${s.visual_prompt || ""}</textarea>
      <label>Lời thoại</label>
      <textarea id="pr-dlg-${idx}" rows="2" onchange="prScenes[${idx}].dialogue=this.value">${s.dialogue || ""}</textarea>
      <div style="display:flex; gap:6px; margin-top:8px; align-items:center;">
        <button class="btn btn-secondary btn-sm" onclick="rewriteProductScene(${idx}, 'fit')">Căn độ dài</button>
        <button class="btn btn-secondary btn-sm" onclick="rewriteProductScene(${idx}, 'fresh')">Viết mới thoại</button>
        <button class="btn btn-primary btn-sm" onclick="generateProductSceneImg(${idx})">Tạo ảnh cảnh</button>
      </div>
      <div id="pr-img-res-${idx}" style="margin-top:8px;"></div>
    </div>
  `).join("");
}

async function rewriteProductScene(idx, mode) {
  const prod_name = document.getElementById("pr-name").value.trim() || "Sản phẩm";
  const current_dialogue = document.getElementById(`pr-dlg-${idx}`).value;
  const dialogue_region = document.getElementById("pr-region").value;
  const res = await apiJson("/studio/api/gemini/product/rewrite-dialogue", {
    method: "POST",
    body: JSON.stringify({ prod_name, current_dialogue, duration: prScenes[idx].duration || 6, dialogue_region, mode }),
  });
  prScenes[idx].dialogue = res.dialogue;
  document.getElementById(`pr-dlg-${idx}`).value = res.dialogue;
  showToast("Đã cập nhật lời thoại!");
}

async function generateProductSceneImg(idx) {
  const image_prompt = document.getElementById(`pr-vp-${idx}`).value;
  const product_b64 = await readFileB64(document.getElementById("pr-img-product"));
  const model_b64 = await readFileB64(document.getElementById("pr-img-model"));
  const preserve_packaging_labels = document.getElementById("pr-preserve-labels").checked;
  const pov_hands_only = document.getElementById("pr-pov-hands").checked;
  try {
    showToast(`Đang tạo ảnh cảnh ${idx + 1}...`, "primary");
    const asset = await apiJson("/studio/api/gemini/product/generate-image", {
      method: "POST",
      body: JSON.stringify({ image_prompt, product_b64, model_b64, preserve_packaging_labels, pov_hands_only }),
    });
    document.getElementById(`pr-img-res-${idx}`).innerHTML = `<img src="${asset.url}" style="max-height:160px; border-radius:8px;">`;
    await loadLibrary();
  } catch (err) { showToast(err.message, "danger"); }
}

async function mergeProductReview() {
  const dialogues = prScenes.map((_, idx) => document.getElementById(`pr-dlg-${idx}`)?.value || "").filter(Boolean);
  if (!dialogues.length) return showToast("Hãy sinh kịch bản trước khi ghép video.", "warning");
  const voice_id = document.getElementById("pr-voice-id")?.value || "ngoc_north";
  try {
    showToast("Đang tổng hợp giọng đọc & ghép video FFmpeg...", "primary");
    const res = await apiJson("/studio/api/product/merge-videos", {
      method: "POST",
      body: JSON.stringify({ project_id: prProjectId, dialogues, voice_id, dub_mode: "vieneu", ratio: "9:16" }),
    });
    document.getElementById("pr-final-video").innerHTML = `<video src="${res.video.url}" controls style="width:100%; border-radius:8px;"></video>`;
    showToast("Ghép video Review Affiliate thành công!");
    await loadLibrary();
  } catch (err) { showToast(err.message, "danger"); }
}

async function loadVoices() {
  try {
    const voices = await apiJson("/studio/api/voices");
    const optsHtml = voices.map((v) => {
      const label = v.name && v.name.includes("(") ? v.name : `${v.name} (${v.region || "VN"})`;
      return `<option value="${escapeHtml(v.voice_id)}">${escapeHtml(label)}</option>`;
    }).join("");
    const sel = document.getElementById("voice-id");
    if (sel) sel.innerHTML = optsHtml;
    const prSel = document.getElementById("pr-voice-id");
    if (prSel) prSel.innerHTML = optsHtml;
    const lumSel = document.getElementById("lum-voice");
    if (lumSel) lumSel.innerHTML = optsHtml;
  } catch { }
}

async function generateVoice() {
  const text = document.getElementById("voice-text").value.trim();
  if (!text) return showToast("Nhập văn bản cần đọc.", "warning");
  const voice_id = document.getElementById("voice-id").value || "ngoc_north";
  const engine = document.getElementById("voice-engine").value || "vieneu";
  try {
    const res = await apiJson("/v1/voice/generate", { method: "POST", body: JSON.stringify({ text, voice_id, engine }) });
    document.getElementById("voice-result").innerHTML = `<audio src="${res.url}" controls autoplay style="width:100%;"></audio><div class="mono" style="margin-top:8px;">Thời lượng: ${res.duration_s || "-"}s</div>`;
    showToast("Tổng hợp giọng nói thành công!");
    await loadLibrary();
  } catch (err) { showToast(err.message, "danger"); }
}

async function loadLibrary() {
  try {
    const items = await apiJson("/studio/api/media");
    allMediaCache = items;
    const countEl = document.getElementById("nav-media-count");
    if (countEl) countEl.textContent = String(items.length);

    // Sync Right History Panel with actual generated media assets + relative timestamps
    const histHtml = !items.length
      ? `<div style="color:var(--text-muted); font-size:12px;">Chưa có lịch sử tạo gần đây.</div>`
      : items.slice(0, 15).map((m) => {
        const safePrompt = (m.prompt || "").replace(/'/g, "\\'");
        const rel = formatRelativeTime(m.created_at);
        const thumbHtml = m.asset_type === "image"
          ? `<img src="${m.url}" class="history-thumb" style="object-fit:cover;">`
          : m.asset_type === "video"
            ? `<video src="${m.url}#t=0.1" preload="metadata" muted playsinline class="history-thumb" style="object-fit:cover;"></video>`
            : `<div class="history-thumb">AUDIO</div>`;
        return `
          <div class="history-item" style="cursor:pointer;" onclick="openHistoryItem('${m.url}', '${m.asset_type}', '${safePrompt}', '${m.aspect_ratio || ""}', '${m.provider || ""}', '${m.asset_id}')">
            ${thumbHtml}
            <div style="min-width:0; flex:1;">
              <div style="font-weight:600; font-size:12px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${m.prompt || m.asset_type}</div>
              <div style="margin-top:3px; display:flex; gap:6px; align-items:center;">
                <span class="pill-green">${m.aspect_ratio || m.provider}</span>
                <span style="font-size:11px; color:var(--text-muted);">${rel ? `• ${rel}` : m.provider}</span>
              </div>
            </div>
          </div>
        `;
      }).join("");
    const histEl = document.getElementById("history-list");
    if (histEl) histEl.innerHTML = histHtml;
    const swapHistEl = document.getElementById("swap-history-list");
    if (swapHistEl) swapHistEl.innerHTML = histHtml;
    const vidHistEl = document.getElementById("vid-history-list");
    if (vidHistEl) vidHistEl.innerHTML = histHtml;

    const grid = document.getElementById("library-grid");
    if (!grid) return;
    if (!items.length) {
      grid.innerHTML = `<div style="color:var(--text-muted);">Thư viện trống.</div>`;
      return;
    }
    grid.innerHTML = items.map((m) => {
      const sp = (m.prompt || "").replace(/'/g, "\\'");
      const ts = m.created_at ? new Date(m.created_at).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" }) : "";
      return `
      <div class="navy-card" style="display:flex; flex-direction:column;">
        <div style="position:relative;">
          ${m.asset_type === "image" ? `<img src="${m.url}" style="width:100%; height:150px; object-fit:cover; display:block; cursor:pointer;" onclick="openHistoryItem('${m.url}', '${m.asset_type}', '${sp}', '${m.aspect_ratio || ""}', '${m.provider || ""}', '${m.asset_id}'); switchView('image-gen');">` :
          m.asset_type === "video" ? `<video src="${m.url}" controls style="width:100%; height:150px; display:block;"></video>` :
            `<audio src="${m.url}" controls style="width:100%; margin:24px 0;"></audio>`}
          ${m.aspect_ratio ? `<span class="thumb-ratio-badge">🖼 ${m.aspect_ratio}</span>` : ""}
        </div>
        <div class="thumb-meta-bar">
          <div class="thumb-meta-info">
            <div class="thumb-meta-title">${m.prompt || m.asset_type}</div>
            <div class="thumb-meta-sub">${ts ? ts + " • " : ""}${m.provider}</div>
          </div>
          <div class="thumb-action-group">
            ${m.asset_type === "image" ? `<button class="thumb-sq-btn" title="Tạo lại" onclick="regeneratePrompt('${sp}'); switchView('image-gen');">↻</button>` : ""}
            <button class="thumb-sq-btn" title="Copy prompt" onclick="copyPromptText('${sp}')">❐</button>
            <a class="thumb-sq-btn" href="${m.url}" download title="Tải xuống">↓</a>
            <button class="thumb-sq-btn danger" title="Xóa" onclick="deleteMedia('${m.asset_id}')">🗑</button>
          </div>
        </div>
      </div>
    `;
    }).join("");
  } catch { }
}

async function deleteMedia(id) {
  await apiJson(`/studio/api/media/${id}`, { method: "DELETE" });
  thumbCards = thumbCards.filter((c) => c.asset_id !== id);
  renderThumbStrip();
  showToast("Đã xóa khỏi Thư viện.");
  await loadLibrary();
}

function copyPromptText(text) {
  navigator.clipboard?.writeText(text || "");
  showToast("Đã copy prompt!", "primary");
}

function regeneratePrompt(text) {
  if (text) {
    document.getElementById("img-prompt").value = text;
    updatePromptChars();
  }
  generateImages();
}

let studioOptions = null;

async function loadStudioOptions() {
  try {
    studioOptions = await apiJson("/studio/api/studio-options");
    const cntSel = document.getElementById("img-count");
    if (cntSel && studioOptions.image_counts) {
      cntSel.innerHTML = studioOptions.image_counts.map((c) => `<option value="${c.value}">${c.label}</option>`).join("");
    }
    const bgSel = document.getElementById("img-bg-mode");
    if (bgSel && studioOptions.image_backgrounds) {
      bgSel.innerHTML = studioOptions.image_backgrounds.map((b) => `<option value="${b.id}">${b.label}</option>`).join("");
    }
    const vidProv = document.getElementById("vid-provider");
    if (vidProv && studioOptions.video_providers) {
      vidProv.innerHTML = studioOptions.video_providers.map((p) => `<option value="${p.id}">${p.label}</option>`).join("");
    }
    if (studioOptions.aspect_ratios) {
      studioOptions.aspect_ratios.forEach((ar) => { RATIO_LABELS[ar.id] = ar.description; });
    }
  } catch { }
}

loadStudioOptions();
loadArtStyles();
loadTryonOptions();
loadVideoOptions();
loadProductReviewOptions();
loadVoices();
loadLibrary();

let artStyles = [];
let selectedStyleId = "default";
let promptTemplates = [];

async function openPromptTemplates() {
  if (!promptTemplates.length) {
    try { promptTemplates = await apiJson("/studio/api/prompt-templates"); } catch { }
  }
  const body = document.getElementById("prompt-templates-body");
  if (body) {
    body.innerHTML = promptTemplates.map((grp) => `
      <div>
        <div class="tpl-category-title">${grp.category}</div>
        ${(grp.items || []).map((txt) => `
          <button type="button" class="tpl-item-btn" onclick="applyPromptTemplate('${txt.replace(/'/g, "\\'")}')">${txt}</button>
        `).join("")}
      </div>
    `).join("");
  }
  document.getElementById("prompt-templates-modal")?.classList.add("open");
}

function closePromptTemplates() {
  document.getElementById("prompt-templates-modal")?.classList.remove("open");
}

function applyPromptTemplate(text) {
  const el = document.getElementById("img-prompt");
  if (el) {
    el.value = text;
    updatePromptChars();
  }
  closePromptTemplates();
}

async function loadArtStyles() {
  try {
    artStyles = await apiJson("/studio/api/styles");
    renderStyleDropdown();
  } catch { }
}

function toggleStyleDropdown() {
  document.getElementById("style-dropdown")?.classList.toggle("open");
}

function selectArtStyle(styleId) {
  selectedStyleId = styleId;
  const s = artStyles.find((x) => x.id === styleId) || artStyles[0];
  if (s) {
    document.getElementById("selected-style-name").textContent = s.name;
    document.getElementById("selected-style-sub").textContent = s.subtitle;
    document.getElementById("selected-style-pill").textContent = `${s.name} • ${s.subtitle}`;
  }
  renderStyleDropdown();
  document.getElementById("style-dropdown")?.classList.remove("open");
}

function renderStyleDropdown() {
  const el = document.getElementById("style-dropdown");
  if (!el) return;
  el.innerHTML = artStyles.map((s) => {
    const active = s.id === selectedStyleId;
    return `
      <button type="button" class="style-option ${active ? "active" : ""}" onclick="selectArtStyle('${s.id}')" title="${s.prompt_suffix || "Không thêm hậu tố"}">
        <span style="display:flex; align-items:center; gap:7px;">
          <span class="style-dot" style="background:${s.color || "#F97316"};"></span>
          <span>
            <div style="font-weight:600; font-size:12px; color:var(--text-primary);">${s.name}</div>
            <div style="font-size:10.5px; color:var(--text-muted);">${s.subtitle}</div>
          </span>
        </span>
        ${active ? `<span style="color:#F97316; font-weight:700;">✓</span>` : ""}
      </button>
    `;
  }).join("");
}

async function loadAccounts() {
  const accounts = await apiJson("/studio/api/accounts");
  const activeCount = accounts.filter((a) => a.enabled && a.status === "active").length;
  const readyEl = document.getElementById("cfg-pool-ready");
  if (readyEl) readyEl.textContent = `● ${activeCount}/${accounts.length} TK sẵn sàng ✓`;
  const swapReadyEl = document.getElementById("swap-pool-ready");
  if (swapReadyEl) swapReadyEl.textContent = `● ${activeCount}/${accounts.length} TK sẵn sàng ✓`;

  const poolSel = document.getElementById("pool-account-select");
  const swapSel = document.getElementById("swap-account-select");
  const vidSel = document.getElementById("vid-account-select");
  const optionsHtml = `<option value="">🔄 Tự động xoay vòng tài khoản (${activeCount} active)</option>` +
    accounts.map((a) => `<option value="${a.id}">${a.label} • #${a.id} • ${a.status}</option>`).join("");
  if (poolSel) { const prev = poolSel.value; poolSel.innerHTML = optionsHtml; if (prev) poolSel.value = prev; }
  if (swapSel) { const prev2 = swapSel.value; swapSel.innerHTML = optionsHtml; if (prev2) swapSel.value = prev2; }
  if (vidSel) { const prev3 = vidSel.value; vidSel.innerHTML = optionsHtml; if (prev3) vidSel.value = prev3; }
  const vidReadyEl = document.getElementById("vid-pool-ready");
  if (vidReadyEl) vidReadyEl.textContent = `● ${activeCount}/${accounts.length} TK sẵn sàng ✓`;

  const tbody = document.getElementById("accounts-tbody");
  if (!accounts.length) {
    tbody.innerHTML = `<tr><td colspan="5" style="color:var(--text-muted)">Chưa có tài khoản nào.</td></tr>`;
    return;
  }
  tbody.innerHTML = accounts.map((a) => {
    const isLimit = a.status === "cooldown" || a.quota_remaining === 0 || (a.last_error || "").toLowerCase().includes("limit");
    const cls = a.status === "active" && !isLimit ? "badge-success" : (a.status === "cooldown" || isLimit ? "badge-warning" : "badge-danger");
    const limitTag = isLimit
      ? `<span class="badge badge-danger" style="margin-left:6px; font-size:10.5px;" title="${escapeHtml(a.last_error || "Tài khoản hết hạn mức")}">LIMIT</span>`
      : "";
    return `
      <tr>
        <td><strong>${escapeHtml(a.label)}</strong>${limitTag}</td>
        <td><span class="badge ${cls}">${isLimit ? "limit" : escapeHtml(a.status)}</span></td>
        <td class="mono">${a.cookie_count}</td>
        <td class="mono">${a.quota_remaining ?? "-"}</td>
        <td style="display:flex; gap:6px;">
          <button class="btn btn-secondary btn-sm" onclick="accountAction('${a.id}', 'check')">Check</button>
          <button class="btn btn-secondary btn-sm" onclick="accountAction('${a.id}', 'toggle')">${a.enabled ? "Tắt" : "Bật"}</button>
          <button class="btn btn-danger btn-sm" onclick="deleteAccount('${a.id}')">Xóa</button>
        </td>
      </tr>
    `;
  }).join("");
}

async function addAccount() {
  try {
    const label = document.getElementById("acc-label").value.trim();
    const cookies = document.getElementById("acc-cookies").value.trim();
    if (!label || !cookies) return showToast("Vui lòng nhập tên và cookie.", "warning");
    await apiJson("/studio/api/accounts", { method: "POST", body: JSON.stringify({ label, cookies }) });
    document.getElementById("acc-label").value = "";
    document.getElementById("acc-cookies").value = "";
    showToast("Đã thêm tài khoản vào Pool.");
    await refreshBootstrap();
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function accountAction(id, action) {
  try {
    await apiJson(`/studio/api/accounts/${id}/${action}`, { method: "POST" });
    showToast(`Đã ${action} tài khoản.`);
    await refreshBootstrap();
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function deleteAccount(id) {
  try {
    await apiJson(`/studio/api/accounts/${id}`, { method: "DELETE" });
    showToast("Đã xóa tài khoản.");
    await refreshBootstrap();
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function saveGemini() {
  try {
    const api_key = document.getElementById("gemini-key").value;
    const default_model = document.getElementById("gemini-model").value;
    await apiJson("/studio/api/gemini/config", { method: "POST", body: JSON.stringify({ api_key, default_model }) });
    const check = await apiJson("/studio/api/gemini/test", { method: "POST" });
    showToast(
      check.ok ? `✅ Đã lưu & xác nhận: ${check.message}` : `⚠️ Đã lưu key nhưng kiểm tra lỗi: ${check.message}`,
      check.ok ? "success" : "danger"
    );
    await refreshBootstrap();
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function testGemini() {
  try {
    const res = await apiJson("/studio/api/gemini/test", { method: "POST" });
    showToast(res.message, res.ok ? "success" : "danger");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function saveProxy() {
  try {
    const payload = {
      enabled: document.getElementById("proxy-enabled").value === "true",
      scheme: document.getElementById("proxy-scheme").value,
      host: document.getElementById("proxy-host").value,
      port: Number(document.getElementById("proxy-port").value || 8080),
    };
    await apiJson("/studio/api/proxy/config", { method: "POST", body: JSON.stringify(payload) });
    showToast("Đã lưu cấu hình Proxy.");
    await refreshBootstrap();
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function testProxy() {
  try {
    const res = await apiJson("/studio/api/proxy/test", { method: "POST" });
    showToast(res.ok ? `Proxy OK (${res.latency_ms}ms)` : (res.message || "Proxy lỗi"), res.ok ? "success" : "danger");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function sendChatTest() {
  try {
    const model = document.getElementById("chat-model").value;
    const content = document.getElementById("chat-prompt").value.trim();
    if (!content) return showToast("Nhập prompt trước.", "warning");
    const res = await apiJson("/v1/chat/completions", {
      method: "POST",
      body: JSON.stringify({ model, messages: [{ role: "user", content }] }),
    });
    document.getElementById("chat-output").textContent = JSON.stringify(res, null, 2);
    await refreshBootstrap();
  } catch (err) {
    document.getElementById("chat-output").textContent = `Lỗi: ${err.message}`;
    showToast(err.message, "danger");
  }
}

refreshBootstrap();

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

// ==================== Video AI Studio (LumReels) ====================
let _lumOptions = null;
let _lumJobs = [];
let _lumActiveJobId = null;
let _lumPollTimer = null;

async function initLumReelsStudio() {
  const hostInput = document.getElementById("lum-host");
  if (hostInput && !hostInput.value) {
    try { hostInput.value = localStorage.getItem("lum_host") || ""; } catch { }
  }
  if (!_lumOptions) {
    try {
      const [opts, status] = await Promise.all([
        apiJson("/studio/api/lumreels/options"),
        apiJson("/studio/api/lumreels/status"),
      ]);
      _lumOptions = opts;
      renderLumOptions(opts);
      renderLumToolchain(status);
    } catch (err) {
      showToast(`Không tải được cấu hình Video AI Studio: ${err.message}`, "danger");
    }
  }
  await loadLumJobs();
}

function renderLumToolchain(status) {
  const pill = document.getElementById("lum-toolchain-pill");
  if (!pill || !status) return;
  if (status.ready) {
    pill.textContent = "● Sẵn sàng hoạt động";
    pill.style.color = "#5EEAD4";
  } else {
    pill.textContent = "● Thiếu FFmpeg cục bộ";
    pill.style.color = "#FCD34D";
  }
}

function renderLumOptions(opts) {
  const badgeTotal = document.getElementById("lum-total-styles-badge");
  if (badgeTotal) badgeTotal.textContent = `${opts.total_styles || opts.templates.length} Style`;

  const badgeCat = document.getElementById("lum-cat-count-badge");
  if (badgeCat) badgeCat.textContent = `${opts.total_categories || opts.categories.length} thư mục`;

  const catSel = document.getElementById("lum-category");
  if (catSel) {
    const counts = {};
    (opts.templates || []).forEach((t) => {
      counts[t.category] = (counts[t.category] || 0) + 1;
    });
    const catHtml = [
      `<option value="__ALL__">Tất cả danh mục (${opts.templates.length})</option>`,
      ...(opts.categories || []).map(
        (c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)} (${counts[c] || 0})</option>`
      ),
    ].join("");
    catSel.innerHTML = catHtml;
  }

  const durSel = document.getElementById("lum-duration");
  if (durSel) {
    durSel.innerHTML = (opts.durations || [])
      .map((d) => `<option value="${d.seconds ?? d.value}">${escapeHtml(d.label)}</option>`)
      .join("");
  }

  const ratioSel = document.getElementById("lum-ratio");
  if (ratioSel) {
    ratioSel.innerHTML = (opts.aspect_ratios || [])
      .map((r) => `<option value="${escapeHtml(r.id ?? r.value)}">${escapeHtml(r.label)}</option>`)
      .join("");
  }

  const audioSel = document.getElementById("lum-audio-mode");
  if (audioSel) {
    audioSel.innerHTML = (opts.audio_modes || [])
      .map((m) => `<option value="${escapeHtml(m.id ?? m.value)}">${escapeHtml(m.label)}</option>`)
      .join("");
  }

  onLumCategoryChange();
  updateLumResultMeta();
}

function toggleLumStyleMenu(forceState) {
  const menu = document.getElementById("lum-style-menu");
  if (!menu) return;
  const show = typeof forceState === "boolean" ? forceState : menu.style.display === "none";
  menu.style.display = show ? "block" : "none";
}

document.addEventListener("click", (e) => {
  const picker = document.getElementById("lum-style-picker");
  if (picker && !picker.contains(e.target)) {
    toggleLumStyleMenu(false);
  }
});

function selectLumStyle(styleId) {
  const hidden = document.getElementById("lum-style");
  if (hidden) hidden.value = styleId;
  toggleLumStyleMenu(false);
  onLumStyleChange();
  onLumCategoryChange(true);
}

function onLumCategoryChange(keepSelection = false) {
  if (!_lumOptions) return;
  const cat = document.getElementById("lum-category")?.value || "__ALL__";
  const hidden = document.getElementById("lum-style");
  const menu = document.getElementById("lum-style-menu");
  if (!hidden || !menu) return;

  const list = cat === "__ALL__"
    ? _lumOptions.templates
    : _lumOptions.templates.filter((t) => t.category === cat);

  if (!keepSelection) {
    if (cat === "__ALL__" && list.some((t) => t.id === "201")) {
      hidden.value = "201";
    } else if (list.length) {
      hidden.value = list[0].id;
    }
  }
  const activeId = hidden.value;

  const renderItem = (t) => {
    const isSelected = t.id === activeId;
    return `<div onclick="selectLumStyle('${t.id}')" style="padding:7px 9px; border-radius:8px; cursor:pointer; background:${isSelected ? "#FFF7ED" : "transparent"}; color:${isSelected ? "#C2410C" : "#0F172A"}; font-size:12.5px; line-height:1.4; white-space:normal; word-break:break-word; margin-bottom:2px;" onmouseover="if('${t.id}'!=='${activeId}')this.style.background='#F8FAFC'" onmouseout="if('${t.id}'!=='${activeId}')this.style.background='transparent'">
      <div style="font-weight:700;">${t.id} — ${escapeHtml(t.name)}</div>
      <div style="font-size:11.5px; color:#64748B;">${escapeHtml(t.description)}</div>
    </div>`;
  };

  if (cat === "__ALL__") {
    const grouped = new Map();
    (_lumOptions.categories || []).forEach((c) => grouped.set(c, []));
    list.forEach((t) => {
      if (!grouped.has(t.category)) grouped.set(t.category, []);
      grouped.get(t.category).push(t);
    });
    let html = "";
    grouped.forEach((items, groupName) => {
      if (!items.length) return;
      html += `<div style="font-size:11px; font-weight:700; color:#C2410C; background:#FFF7ED; padding:4px 8px; border-radius:6px; margin:6px 0 4px;">${escapeHtml(groupName)} (${items.length})</div>`;
      items.forEach((t) => { html += renderItem(t); });
    });
    menu.innerHTML = html;
  } else {
    menu.innerHTML = list.map(renderItem).join("");
  }

  onLumStyleChange();
}

function onLumStyleChange() {
  if (!_lumOptions) return;
  const styleId = document.getElementById("lum-style")?.value;
  const tpl = (_lumOptions.templates || []).find((t) => t.id === styleId) || _lumOptions.templates[0];
  if (!tpl) return;
  const btnLabel = document.getElementById("lum-style-btn-label");
  if (btnLabel) btnLabel.textContent = `${tpl.id} — ${tpl.name}`;
  const titleEl = document.getElementById("lum-style-preview-title");
  const catEl = document.getElementById("lum-style-preview-cat");
  const descEl = document.getElementById("lum-style-preview-desc");
  if (titleEl) titleEl.textContent = `${tpl.id} — ${tpl.name}`;
  if (catEl) catEl.textContent = tpl.category;
  if (descEl) descEl.textContent = tpl.description;
}

function updateLumResultMeta() {
  const dur = document.getElementById("lum-duration")?.value || "30";
  const ratio = document.getElementById("lum-ratio")?.value || "9:16";
  const meta = document.getElementById("lum-result-meta");
  if (meta) meta.textContent = `${ratio} · ${dur}s`;
}

async function previewLumVoice() {
  const btn = document.getElementById("lum-voice-preview-btn");
  const voiceSel = document.getElementById("lum-voice");
  const voiceId = voiceSel?.value || "Thiện Minh";
  const voiceLabel = voiceSel?.options?.[voiceSel.selectedIndex]?.text || voiceId;
  const audioEl = document.getElementById("lum-preview-audio");
  const prevText = btn ? btn.textContent : "🔊 Nghe thử";
  try {
    if (btn) {
      btn.disabled = true;
      btn.textContent = "⏳ Đang tạo...";
    }
    const res = await apiJson("/studio/api/lumreels/voice-preview", {
      method: "POST",
      body: JSON.stringify({ voice_id: voiceId }),
    });
    if (audioEl && res.audio_b64) {
      audioEl.pause();
      audioEl.currentTime = 0;
      audioEl.src = `data:${res.mime_type || "audio/wav"};base64,${res.audio_b64}`;
      audioEl.load();
      await audioEl.play();
    } else {
      showToast("Không nhận được dữ liệu âm thanh từ server.", "warning");
      return;
    }
    showToast(`Đang phát thử: ${voiceLabel} (${res.backend || "vieneu"})`);
  } catch (err) {
    showToast(`Lỗi nghe thử: ${err.message}`, "danger");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = prevText;
    }
  }
}

let _lumDraftScenes = null;

function updateLumScriptWordCount() {
  const txt = (document.getElementById("lum-script-narration")?.value || "").trim();
  const meta = document.getElementById("lum-script-meta");
  if (!meta) return;
  if (!txt) {
    meta.textContent = "Chưa viết";
    return;
  }
  const words = txt.split(/\s+/).filter(Boolean).length;
  meta.textContent = `${words} từ`;
}

function clearLumScriptDraft() {
  const el = document.getElementById("lum-script-narration");
  const scenesEl = document.getElementById("lum-script-scenes");
  if (el) el.value = "";
  if (scenesEl) scenesEl.innerHTML = "";
  _lumDraftScenes = null;
  updateLumScriptWordCount();
}

function renderLumScriptDraft(script) {
  const el = document.getElementById("lum-script-narration");
  const scenesEl = document.getElementById("lum-script-scenes");
  if (el && script?.narration) {
    el.value = script.narration;
  }
  _lumDraftScenes = script?.scenes || null;
  if (scenesEl) {
    const scenes = script?.scenes || [];
    const warnHtml = script?.warning
      ? `<div style="background:#FEF3C7; border:1px solid #FCD34D; color:#92400E; border-radius:8px; padding:8px 10px; font-size:11.5px; line-height:1.45;">
          <strong>⚠️ Đang dùng mẫu cục bộ:</strong> ${escapeHtml(script.warning)}
          <button type="button" onclick="switchView('settings')" style="margin-left:6px; background:#0B1E36; color:#FFFFFF; border:none; border-radius:6px; padding:2px 8px; font-size:11px; font-weight:700; cursor:pointer;">Mở Cài đặt nhập Gemini Key →</button>
        </div>`
      : "";
    scenesEl.innerHTML = warnHtml + scenes.map((s) =>
      `<div style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:8px; padding:7px 9px;">
        <div><strong>Cảnh ${s.index}:</strong> ${escapeHtml(s.visual || "")}</div>
        ${s.media_prompt ? `<div style="font-size:11px; color:#0F766E; margin-top:3px;">🎨 Prompt nhân vật/cảnh: ${escapeHtml(s.media_prompt)}</div>` : ""}
      </div>`
    ).join("");
  }
  updateLumScriptWordCount();
}

async function previewLumScript() {
  const topic = (document.getElementById("lum-topic")?.value || "").trim();
  if (!topic) {
    showToast("Vui lòng nhập chủ đề hoặc nội dung video trước!", "warning");
    document.getElementById("lum-topic")?.focus();
    return;
  }
  const btn = document.getElementById("lum-script-btn");
  const prevText = btn ? btn.textContent : "📝 Viết Kịch Bản Trước (Xem & Sửa)";
  const hostName = (document.getElementById("lum-host")?.value || "").trim();
  const styleId = document.getElementById("lum-style")?.value || "201";
  const durationS = Number(document.getElementById("lum-duration")?.value || 30);
  try {
    if (btn) {
      btn.disabled = true;
      btn.textContent = "⏳ Đang viết kịch bản...";
    }
    const res = await apiJson("/studio/api/lumreels/script-preview", {
      method: "POST",
      body: JSON.stringify({
        topic,
        host_name: hostName,
        style_id: styleId,
        duration_s: durationS,
      }),
    });
    renderLumScriptDraft(res);
    const meta = document.getElementById("lum-script-meta");
    if (res.warning) {
      if (meta) meta.textContent = `${res.word_count || 0} từ · Mẫu cục bộ`;
      showToast(res.warning, "warning");
    } else {
      if (meta) meta.textContent = `${res.word_count || 0} từ · Gemini (${res.model_used || "AI"})`;
      showToast(`✅ Gemini (${res.model_used || "AI"}) đã viết kịch bản (${res.word_count || 0} từ cho ${res.target_duration_s || durationS}s). Bạn có thể sửa rồi bấm Render!`);
    }
  } catch (err) {
    showToast(`Lỗi viết kịch bản: ${err.message}`, "danger");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = prevText;
    }
  }
}

async function submitLumReelsJob() {
  const topic = (document.getElementById("lum-topic")?.value || "").trim();
  if (!topic) {
    showToast("Vui lòng nhập chủ đề hoặc nội dung video!", "warning");
    document.getElementById("lum-topic")?.focus();
    return;
  }
  const hostName = (document.getElementById("lum-host")?.value || "").trim();
  const category = document.getElementById("lum-category")?.value || "";
  const styleId = document.getElementById("lum-style")?.value || "201";
  const durationS = Number(document.getElementById("lum-duration")?.value || 30);
  const aspectRatio = document.getElementById("lum-ratio")?.value || "9:16";
  const voiceId = document.getElementById("lum-voice")?.value || "Thiện Minh";
  const audioMode = document.getElementById("lum-audio-mode")?.value || "voice_bgm_sfx";
  const customNarration = (document.getElementById("lum-script-narration")?.value || "").trim();

  const btn = document.getElementById("lum-submit-btn");
  try {
    if (btn) btn.disabled = true;
    const job = await apiJson("/studio/api/lumreels/jobs", {
      method: "POST",
      body: JSON.stringify({
        topic,
        host_name: hostName,
        category: category === "__ALL__" ? "" : category,
        style_id: styleId,
        duration_s: durationS,
        aspect_ratio: aspectRatio,
        voice_id: voiceId,
        audio_mode: audioMode,
        custom_narration: customNarration || null,
        custom_scenes: _lumDraftScenes || null,
      }),
    });
    _lumActiveJobId = job.job_id;
    renderLumActiveJob(job);
    await loadLumJobs();
    startLumPolling();
    showToast("Đã khởi tạo job Video AI Studio!");
  } catch (err) {
    showToast(`Lỗi tạo job: ${err.message}`, "danger");
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function loadLumJobs() {
  try {
    const res = await apiJson("/studio/api/lumreels/jobs");
    _lumJobs = res.items || [];
    renderLumHistory(_lumJobs);
    if (_lumActiveJobId) {
      const current = _lumJobs.find((j) => j.job_id === _lumActiveJobId);
      if (current) renderLumActiveJob(current);
    } else if (_lumJobs.length > 0) {
      _lumActiveJobId = _lumJobs[0].job_id;
      renderLumActiveJob(_lumJobs[0]);
    }
    if (_lumJobs.some((j) => j.status === "running" || j.status === "queued")) {
      startLumPolling();
    } else {
      stopLumPolling();
      loadAccounts();
    }
  } catch { }
}

function startLumPolling() {
  if (_lumPollTimer) return;
  _lumPollTimer = setInterval(loadLumJobs, 1200);
}

function stopLumPolling() {
  if (_lumPollTimer) {
    clearInterval(_lumPollTimer);
    _lumPollTimer = null;
  }
}

function selectLumJob(jobId) {
  _lumActiveJobId = jobId;
  const job = _lumJobs.find((j) => j.job_id === jobId);
  if (job) {
    renderLumActiveJob(job);
    renderLumHistory(_lumJobs);
  }
}

function renderLumActiveJob(job) {
  if (!job) return;
  const pill = document.getElementById("lum-step-pill");
  const bar = document.getElementById("lum-progress-bar");
  const stepText = document.getElementById("lum-step-text");
  const logList = document.getElementById("lum-log-list");
  const stage = document.getElementById("lum-video-stage");
  const meta = document.getElementById("lum-result-meta");

  if (meta) meta.textContent = `${job.aspect_ratio} · ${job.duration_s}s`;
  if (pill) pill.textContent = `${job.style_id} · ${job.step}`;
  if (bar) bar.style.width = `${job.progress || 0}%`;
  if (stepText) {
    if (job.status === "completed") stepText.textContent = "Hoàn tất 4/4: Video MP4 đã sẵn sàng!";
    else if (job.status === "failed") stepText.textContent = `Thất bại: ${job.error_message || "Lỗi không xác định"}`;
    else stepText.textContent = `Bước ${job.step_index || 1}/4: ${job.step} (${job.progress || 0}%)`;
  }
  if (logList) {
    const logs = job.logs || [];
    logList.innerHTML = logs.length
      ? logs.map((l) => `<div>• ${escapeHtml(l)}</div>`).join("")
      : "<div>Chưa có nhật ký chạy.</div>";
    logList.scrollTop = logList.scrollHeight;
  }
  if (stage) {
    if (job.status === "completed" && job.output_url) {
      const warnBanner = job.error_message
        ? `<div style="width:100%; background:#FEF3C7; border:1px solid #FCD34D; color:#92400E; border-radius:8px; padding:7px 10px; font-size:11.5px; margin-bottom:8px; text-align:left;">${escapeHtml(job.error_message)}</div>`
        : "";
      stage.innerHTML = `
        ${warnBanner}
        <video src="${job.output_url}" controls style="width:100%; max-height:360px; border-radius:10px; background:#000;"></video>
        <div style="display:flex; gap:8px; margin-top:10px; justify-content:center; width:100%;">
          <a href="${job.output_url}" download="lumreels_${job.job_id}.mp4" style="text-decoration:none; background:#0B1E36; color:#fff; padding:7px 14px; border-radius:8px; font-size:12px; font-weight:700;">⬇ Tải MP4</a>
          <button type="button" onclick="window.open('${job.output_url}','_blank')" style="border:1px solid #E2E8F0; background:#fff; color:#0B1E36; padding:7px 14px; border-radius:8px; font-size:12px; font-weight:700; cursor:pointer;">👁 Toàn màn hình</button>
        </div>`;
    } else if (job.status === "failed") {
      stage.innerHTML = `<div style="color:#DC2626; font-weight:600;">❌ ${escapeHtml(job.error_message || "Tạo video thất bại")}</div>`;
    } else {
      stage.innerHTML = `<div style="font-size:26px; margin-bottom:6px;">⏳</div><div>Đang xử lý bước ${job.step_index || 1}/4 (${job.progress || 0}%)...</div>`;
    }
  }
}

function renderLumHistory(jobs) {
  const countEl = document.getElementById("lum-history-count");
  const listEl = document.getElementById("lum-history-list");
  if (countEl) countEl.textContent = `${jobs.length} video`;
  if (!listEl) return;
  if (!jobs.length) {
    listEl.innerHTML = `<div style="font-size:12px; color:var(--text-secondary); text-align:center; padding:12px;">Chưa có video nào trong lịch sử.</div>`;
    return;
  }
  listEl.innerHTML = jobs.map((j) => {
    const active = j.job_id === _lumActiveJobId;
    const badgeColor = j.status === "completed" ? "#0D9488;background:#CCFBF1" : j.status === "failed" ? "#DC2626;background:#FEE2E2" : "#C2410C;background:#FFEDD5";
    const badgeText = j.status === "completed" ? "100%" : j.status === "failed" ? "✕ Lỗi" : `${j.progress || 0}%`;
    return `
      <div onclick="selectLumJob('${j.job_id}')" style="display:flex; align-items:center; justify-content:space-between; gap:8px; padding:8px 10px; border-radius:10px; border:1px solid ${active ? "#FDBA74" : "#E2E8F0"}; background:${active ? "#FFF7ED" : "#FFFFFF"}; cursor:pointer;">
        <div style="display:flex; align-items:center; gap:8px; min-width:0; flex:1;">
          <span style="background:#0B1E36; color:#fff; font-size:11px; font-weight:700; padding:3px 7px; border-radius:7px; flex-shrink:0;">#${escapeHtml(j.style_id)}</span>
          <div style="min-width:0; flex:1;">
            <div style="font-size:12.5px; font-weight:700; color:#0B1E36; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(j.topic)}</div>
            <div style="font-size:11px; color:var(--text-secondary); margin-top:2px;">
              <span style="background:#CCFBF1; color:#0F766E; padding:1px 5px; border-radius:4px; font-weight:600;">${escapeHtml(j.aspect_ratio)}</span>
              ${j.duration_s}s · ${escapeHtml(j.voice_id)}
            </div>
          </div>
        </div>
        <div style="display:flex; align-items:center; gap:6px; flex-shrink:0;">
          <span style="color:${badgeColor}; font-size:11px; font-weight:700; padding:2px 7px; border-radius:999px;">${badgeText}</span>
          <button type="button" onclick="event.stopPropagation(); deleteLumJob('${j.job_id}')" style="border:none; background:transparent; color:var(--text-secondary); cursor:pointer; font-size:14px; padding:2px 4px;" title="Xóa">×</button>
        </div>
      </div>`;
  }).join("");
}

async function deleteLumJob(jobId) {
  try {
    await apiJson(`/studio/api/lumreels/jobs/${jobId}`, { method: "DELETE" });
    if (_lumActiveJobId === jobId) _lumActiveJobId = null;
    await loadLumJobs();
    showToast("Đã xóa job khỏi lịch sử.");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function clearLumHistory() {
  try {
    await apiJson("/studio/api/lumreels/jobs", { method: "DELETE" });
    _lumActiveJobId = null;
    await loadLumJobs();
    showToast("Đã xóa toàn bộ lịch sử Video AI.");
  } catch (err) {
    showToast(err.message, "danger");
  }
}
