/**
 * routine.js — Daily Routine Generator & Family Profile
 */

let lastRoutineText = "";

function getFormFamilyValues() {
  return {
    city: document.getElementById("routine-city").value.trim() || "Delhi",
    children: Math.max(0, parseInt(document.getElementById("num-children").value, 10) || 0),
    adults: Math.max(0, parseInt(document.getElementById("num-adults").value, 10) || 0),
    elderly: Math.max(0, parseInt(document.getElementById("num-elderly").value, 10) || 0),
    has_respiratory: document.getElementById("has-respiratory").checked
  };
}

async function loadProfileAndLatest() {
  try {
    const sid = await getSessionId();
    const profRes = await apiGet(`/api/user/profile?session_id=${encodeURIComponent(sid)}`);
    if (profRes.success && profRes.profile) {
      const p = profRes.profile;
      const lastAqi = getLastAqi();
      document.getElementById("routine-city").value = (lastAqi && lastAqi.city) ? lastAqi.city : (p.city || "Delhi");
      document.getElementById("num-children").value = p.num_children ?? 0;
      document.getElementById("num-adults").value = p.num_adults ?? 1;
      document.getElementById("num-elderly").value = p.num_elderly ?? 0;
      document.getElementById("has-respiratory").checked = Boolean(p.has_respiratory);
      renderMembers(profRes.members || []);
    }
  } catch (err) {
    const lastAqi = getLastAqi();
    if (lastAqi && lastAqi.city) {
      document.getElementById("routine-city").value = lastAqi.city;
    }
  }

  await loadLatestRoutine();
  await loadRoutineHistory();
}

function renderMembers(members) {
  const list = document.getElementById("members-list");
  if (!list) return;
  if (!members || members.length === 0) {
    list.innerHTML = `<span style="font-size:0.8rem;color:var(--text-muted);">No individual members added yet.</span>`;
    return;
  }
  list.innerHTML = members.map(m => {
    const icon = m.age_group === "child" ? "👶" : m.age_group === "elderly" ? "👴" : "🧑";
    const sens = m.sensitivity === "respiratory_sensitive" ? " · 🫁 Sensitive" : "";
    return `
      <span class="member-pill">
        <span>${icon} ${escapeHtml(m.name)} (${escapeHtml(m.age_group)}${sens})</span>
        <button type="button" class="member-remove" data-id="${m.id}" title="Remove">✕</button>
      </span>`;
  }).join("");

  list.querySelectorAll(".member-remove").forEach(btn => {
    btn.addEventListener("click", () => removeMember(btn.dataset.id));
  });
}

async function addMember() {
  const name = document.getElementById("member-name").value.trim() || "Member";
  const age_group = document.getElementById("member-age").value;
  const sensitivity = document.getElementById("member-sens").value;
  try {
    const sid = await getSessionId();
    const res = await apiPost("/api/user/members", { session_id: sid, name, age_group, sensitivity });
    if (res.success) {
      document.getElementById("member-name").value = "";
      renderMembers(res.members || []);
      if (res.summary) {
        document.getElementById("num-children").value = res.summary.children;
        document.getElementById("num-adults").value = res.summary.adults;
        document.getElementById("num-elderly").value = res.summary.elderly;
        document.getElementById("has-respiratory").checked = res.summary.has_respiratory_sensitive;
      }
      showToast("Family member added.", "success");
    }
  } catch (err) {
    showToast(err.message || "Could not add member.", "error");
  }
}

async function removeMember(id) {
  try {
    await apiDelete(`/api/user/members/${id}`);
    const sid = await getSessionId();
    const profRes = await apiGet(`/api/user/profile?session_id=${encodeURIComponent(sid)}`);
    renderMembers(profRes.members || []);
    showToast("Member removed.", "info");
  } catch (err) {
    showToast(err.message || "Could not remove member.", "error");
  }
}

async function saveProfileOnly() {
  const vals = getFormFamilyValues();
  try {
    const sid = await getSessionId();
    await apiPost("/api/user/profile", { session_id: sid, ...vals });
    showToast("Family profile saved!", "success");
  } catch (err) {
    showToast(err.message || "Failed to save profile.", "error");
  }
}

function renderRoutineResult(data) {
  const container = document.getElementById("routine-output-container");
  const subtitle = document.getElementById("routine-subtitle");
  const badge = document.getElementById("routine-aqi-badge");
  const demoBox = document.getElementById("routine-demo-notice");
  const copyBtn = document.getElementById("copy-routine-btn");
  const printBtn = document.getElementById("print-routine-btn");

  const aqi = data.aqi_value;
  const cat = data.aqi_category;
  const city = data.city;

  lastRoutineText = data.routine_text || "";
  subtitle.textContent = `${city} — Generated for AQI ${aqi} (${cat})`;

  badge.style.display = "inline-flex";
  badge.style.background = getAqiColor(aqi) + "22";
  badge.style.color = getAqiColor(aqi);
  badge.style.borderColor = getAqiColor(aqi) + "55";
  badge.textContent = `${getAqiEmoji(aqi)} AQI ${aqi} · ${cat}`;

  const notices = [];
  if (data.aqi_info && data.aqi_info.demo) notices.push(data.aqi_info.demo_notice || "Sample AQI used.");
  if (data.demo && data.demo_notice) notices.push(data.demo_notice);

  if (notices.length > 0) {
    demoBox.style.display = "flex";
    demoBox.textContent = "⚠️ " + notices.join(" ");
  } else {
    demoBox.style.display = "none";
  }

  container.innerHTML = `<div class="routine-output">${formatRichText(lastRoutineText)}</div>`;
  copyBtn.style.display = "inline-flex";
  printBtn.style.display = "inline-flex";
}

async function generateDailyRoutine(e) {
  e.preventDefault();
  const vals = getFormFamilyValues();
  if (!vals.city) {
    showToast("Please enter a city name.", "warning");
    return;
  }

  const btn = document.getElementById("generate-btn");
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Generating...';
  showSpinner("routine-output-container", `Creating personalized schedule for ${vals.city}...`);

  try {
    const sid = await getSessionId();
    const res = await apiPost("/api/routine/generate", { session_id: sid, ...vals });
    if (res.routine_text) {
      renderRoutineResult(res);
      if (res.aqi_info && res.aqi_info.success) {
        storeLastAqi(res.aqi_info);
        updateNavAqi(res.aqi_info.aqi);
      }
      await loadRoutineHistory();
      if (res.demo || !res.live) {
        showToast("Generated schedule (check notice for demo/fallback mode).", "warning");
      } else {
        showToast("Personalized routine generated!", "success");
      }
    } else {
      showEmpty("routine-output-container", "⚠️", res.error || "Failed to generate routine.");
      showToast(res.error || "Generation failed.", "error");
    }
  } catch (err) {
    showEmpty("routine-output-container", "❌", "Unable to reach backend. Please check Flask server.");
    showToast(err.message || "Request failed.", "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "✨ Generate Daily Routine";
  }
}

async function loadLatestRoutine() {
  try {
    const sid = await getSessionId();
    const res = await apiGet(`/api/routine/latest?session_id=${encodeURIComponent(sid)}`);
    if (res.success && res.routine) {
      renderRoutineResult(res.routine);
    }
  } catch {
    // 404 when no routine exists yet — keep empty state
  }
}

async function loadRoutineHistory() {
  const card = document.getElementById("routine-history-card");
  const list = document.getElementById("routine-history-list");
  try {
    const sid = await getSessionId();
    const res = await apiGet(`/api/routine/history?session_id=${encodeURIComponent(sid)}&limit=5`);
    if (res.history && res.history.length > 0) {
      card.style.display = "block";
      list.innerHTML = `
        <table class="history-table">
          <thead><tr><th>City</th><th>AQI</th><th>Created</th><th>Action</th></tr></thead>
          <tbody>
            ${res.history.map((item, idx) => `
              <tr>
                <td>${escapeHtml(item.city)}</td>
                <td style="color:${getAqiColor(item.aqi_value)};font-weight:600">${item.aqi_value} (${escapeHtml(item.aqi_category)})</td>
                <td>${escapeHtml(formatTime(item.generated_at))}</td>
                <td><button type="button" class="btn btn-secondary btn-sm view-routine-btn" data-index="${idx}">View</button></td>
              </tr>
            `).join("")}
          </tbody>
        </table>`;
      list.querySelectorAll(".view-routine-btn").forEach(btn => {
        btn.addEventListener("click", () => {
          const item = res.history[parseInt(btn.dataset.index, 10)];
          if (item) renderRoutineResult(item);
        });
      });
    } else {
      card.style.display = "none";
    }
  } catch {
    card.style.display = "none";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadProfileAndLatest();

  document.getElementById("routine-form").addEventListener("submit", generateDailyRoutine);
  document.getElementById("save-profile-btn").addEventListener("click", saveProfileOnly);
  document.getElementById("add-member-btn").addEventListener("click", addMember);

  document.getElementById("copy-routine-btn").addEventListener("click", async () => {
    if (!lastRoutineText) return;
    try {
      await navigator.clipboard.writeText(lastRoutineText);
      showToast("Routine copied to clipboard!", "success");
    } catch {
      showToast("Copy failed. Please select and copy manually.", "warning");
    }
  });

  document.getElementById("print-routine-btn").addEventListener("click", () => window.print());
});
