/**
 * alerts.js — Indoor Safety & Pollution Alerts
 */

function getIndoorParams(includeAi = false) {
  const aqi = Math.max(0, Math.min(500, parseInt(document.getElementById("indoor-aqi-input").value, 10) || 150));
  const children = document.getElementById("filter-children").checked ? 1 : 0;
  const elderly  = document.getElementById("filter-elderly").checked ? 1 : 0;
  const hasResp  = document.getElementById("filter-resp").checked;

  const qs = new URLSearchParams({
    aqi: String(aqi),
    children: String(children),
    adults: "1",
    elderly: String(elderly),
    has_respiratory: hasResp ? "true" : "false",
    ai: includeAi ? "true" : "false"
  });
  return { aqi, qs: qs.toString() };
}

async function loadIndoorSafety(includeAi = false) {
  const { aqi, qs } = getIndoorParams(includeAi);
  const aiBtn = document.getElementById("ai-indoor-btn");

  if (includeAi) {
    aiBtn.disabled = true;
    aiBtn.innerHTML = '<span class="spinner"></span> Thinking...';
  }

  try {
    const data = await apiGet(`/api/indoor/tips?${qs}`);
    if (!data.success) {
      showToast(data.error || "Could not fetch indoor tips.", "error");
      return;
    }

    // Update alert banner
    const banner = document.getElementById("indoor-alert-banner");
    const level = (data.alert && data.alert.level) || "medium";
    const msg = (data.alert && data.alert.message) || "";
    banner.className = `alert-banner ${level}`;
    banner.innerHTML = `<div><strong>${getAqiEmoji(data.aqi)} AQI ${data.aqi} (${escapeHtml(data.category)})</strong> — ${escapeHtml(msg)}</div>`;

    document.getElementById("tips-category-label").textContent = `${data.category} · AQI ${data.aqi}`;

    // Family safety cards
    const famContainer = document.getElementById("family-tips-container");
    famContainer.innerHTML = (data.family_tips || []).map(t => `
      <div class="tip-card">
        <div class="tip-icon">${t.icon}</div>
        <div>
          <div class="tip-title">${escapeHtml(t.group)}</div>
          <div class="tip-text">${escapeHtml(t.tip)}</div>
        </div>
      </div>
    `).join("");

    // Indoor tips grid
    const tipsContainer = document.getElementById("indoor-tips-container");
    tipsContainer.innerHTML = (data.tips || []).map(t => `
      <div class="tip-card">
        <div class="tip-icon">${t.icon}</div>
        <div>
          <div class="tip-title">${escapeHtml(t.title)}</div>
          <div class="tip-text">${escapeHtml(t.tip)}</div>
        </div>
      </div>
    `).join("");

    // AI personalized advice
    const aiSection = document.getElementById("ai-advice-section");
    const aiBox = document.getElementById("ai-advice-container");
    if (includeAi) {
      if (data.ai_generated && data.ai_advice) {
        aiSection.style.display = "block";
        aiBox.innerHTML = formatRichText(data.ai_advice);
        showToast("Generated personalized Gemini indoor advice!", "success");
      } else {
        aiSection.style.display = "block";
        aiBox.textContent = "⚠️ Gemini AI advice is currently unavailable. Please review the evidence-based safety recommendations below.";
        showToast("Showing standard tips (Gemini AI unavailable).", "warning");
      }
    }
  } catch (err) {
    showToast(err.message || "Could not load indoor safety recommendations.", "error");
  } finally {
    if (includeAi) {
      aiBtn.disabled = false;
      aiBtn.textContent = "✨ AI Advice";
    }
  }
}

async function initIndoorPage() {
  // Sync AQI from last searched city
  const last = getLastAqi();
  if (last && typeof last.aqi === "number") {
    document.getElementById("indoor-aqi-input").value = last.aqi;
  }

  // Sync household filters from saved profile
  try {
    const sid = await getSessionId();
    const profRes = await apiGet(`/api/user/profile?session_id=${encodeURIComponent(sid)}`);
    if (profRes.success && profRes.profile) {
      document.getElementById("filter-children").checked = (profRes.profile.num_children || 0) > 0;
      document.getElementById("filter-elderly").checked = (profRes.profile.num_elderly || 0) > 0;
      document.getElementById("filter-resp").checked = Boolean(profRes.profile.has_respiratory);
    }
  } catch {}

  await loadIndoorSafety(false);
}

document.addEventListener("DOMContentLoaded", () => {
  initIndoorPage();

  document.getElementById("apply-aqi-btn").addEventListener("click", () => loadIndoorSafety(false));
  document.getElementById("ai-indoor-btn").addEventListener("click", () => loadIndoorSafety(true));

  document.getElementById("indoor-aqi-input").addEventListener("keypress", e => {
    if (e.key === "Enter") loadIndoorSafety(false);
  });

  ["filter-children", "filter-elderly", "filter-resp"].forEach(id => {
    document.getElementById(id).addEventListener("change", () => loadIndoorSafety(false));
  });

  document.querySelectorAll(".preset-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.getElementById("indoor-aqi-input").value = btn.dataset.aqi;
      loadIndoorSafety(false);
    });
  });
});
