/**
 * dashboard.js — Live AQI Dashboard Logic
 */

let currentAqiData = null;

async function searchCity(cityOverride) {
  const inputEl = document.getElementById("city-input");
  const city = (cityOverride || inputEl.value).trim();
  if (!city) {
    showToast("Please enter a city name.", "warning");
    return;
  }
  inputEl.value = city;

  const btn = document.getElementById("search-btn");
  const btnText = document.getElementById("search-btn-text");
  btn.disabled = true;
  btnText.innerHTML = '<span class="spinner"></span>';

  try {
    const data = await apiGet(`/api/aqi/city?city=${encodeURIComponent(city)}`);
    if (data.success) {
      currentAqiData = data;
      storeLastAqi(data);
      renderAqi(data);
      await loadHistory(city);
      if (data.demo) {
        showToast(`Loaded sample AQI for ${data.city} (WAQI token missing)`, "warning");
      } else {
        showToast(`Live AQI loaded for ${data.city}`, "success");
      }
    } else {
      showToast(data.error || "City not found.", "error");
    }
  } catch (err) {
    showToast(err.message || "Could not connect to backend. Is Flask running?", "error");
  } finally {
    btn.disabled = false;
    btnText.textContent = "🔍 Check AQI";
  }
}

function renderAqi(d) {
  const color = d.color || getAqiColor(d.aqi);

  document.getElementById("display-city").textContent = d.city || "Unknown City";
  document.getElementById("last-updated").textContent = "Updated: " + new Date().toLocaleTimeString("en-IN");

  const numEl = document.getElementById("aqi-number");
  numEl.textContent = d.aqi;
  numEl.style.color = color;

  const badge = document.getElementById("aqi-category-badge");
  badge.textContent = `${getAqiEmoji(d.aqi)} ${d.category}`;
  badge.style.background = color + "22";
  badge.style.color = color;

  document.getElementById("aqi-description").textContent = d.description || "";

  document.getElementById("live-badge").style.display = d.live ? "inline-flex" : "none";
  document.getElementById("demo-badge").style.display = d.demo ? "inline-flex" : "none";

  const demoNoticeEl = document.getElementById("demo-notice-box");
  if (demoNoticeEl) {
    if (d.demo) {
      demoNoticeEl.style.display = "block";
      demoNoticeEl.textContent = d.demo_notice || "DEMO DATA — Configure WAQI_API_TOKEN in .env for live readings.";
    } else {
      demoNoticeEl.style.display = "none";
    }
  }

  document.getElementById("aqi-meter-bar").style.display = "block";
  document.getElementById("aqi-scale-labels").style.display = "flex";
  const pct = Math.min(Math.max((d.aqi / 500) * 100, 0), 100);
  document.getElementById("aqi-cursor").style.left = pct + "%";

  updateNavAqi(d.aqi);
  renderAlert(d.aqi);
  renderPollutants(d);

  const weatherRow = document.getElementById("weather-row");
  if (d.temperature !== null && d.temperature !== undefined || d.humidity !== null && d.humidity !== undefined) {
    weatherRow.style.display = "block";
    document.getElementById("stat-temp").textContent =
      d.temperature !== null && d.temperature !== undefined ? Number(d.temperature).toFixed(1) : "N/A";
    document.getElementById("stat-humidity").textContent =
      d.humidity !== null && d.humidity !== undefined ? Number(d.humidity).toFixed(0) : "N/A";
  } else {
    weatherRow.style.display = "none";
  }
}

function renderAlert(aqi) {
  const alertEl = document.getElementById("aqi-alert");
  let level, msg, cls;
  if (aqi <= 50)       { level = "😊 Good"; msg = "Air quality is good. Outdoor activities are safe for everyone."; cls = "none"; }
  else if (aqi <= 100) { level = "😐 Moderate"; msg = "Acceptable air quality. Sensitive individuals should limit prolonged outdoor exertion."; cls = "low"; }
  else if (aqi <= 150) { level = "😷 Sensitive Groups"; msg = "Children, elderly, and respiratory-sensitive users should reduce outdoor time."; cls = "medium"; }
  else if (aqi <= 200) { level = "🚨 Unhealthy"; msg = "Everyone may experience health effects. Move exercise indoors and wear N95 masks outdoors."; cls = "high"; }
  else if (aqi <= 300) { level = "⚠️ Very Unhealthy"; msg = "Severe smog alert! Avoid outdoor exposure, seal windows, and run indoor air purification."; cls = "very_high"; }
  else                 { level = "☠️ Hazardous"; msg = "Emergency conditions! Stay indoors, keep windows sealed, and monitor vulnerable family members."; cls = "emergency"; }

  alertEl.style.display = "flex";
  alertEl.className = `alert-banner ${cls}`;
  alertEl.innerHTML = `<div><strong>${level}</strong> — ${escapeHtml(msg)}</div>`;
}

function renderPollutants(d) {
  const container = document.getElementById("pollutants-container");
  const pollutants = [
    { label: "PM2.5", value: d.pm25, unit: "µg/m³" },
    { label: "PM10",  value: d.pm10, unit: "µg/m³" },
    { label: "NO₂",   value: d.no2,  unit: "ppb" },
    { label: "O₃",    value: d.o3,   unit: "ppb" },
    { label: "CO",    value: d.co,   unit: "ppm" }
  ];

  container.innerHTML = `<div class="pollutants-grid">
    ${pollutants.map(p => `
      <div class="pollutant-card">
        <div class="pollutant-label">${p.label}</div>
        <div class="pollutant-value">${formatPollutant(p.value)}</div>
        <div class="pollutant-unit">${p.unit}</div>
      </div>
    `).join("")}
  </div>`;
}

async function loadHistory(city) {
  const section = document.getElementById("history-section");
  const container = document.getElementById("history-container");
  try {
    const data = await apiGet(`/api/aqi/history?city=${encodeURIComponent(city)}&limit=8`);
    if (data.history && data.history.length > 0) {
      section.style.display = "block";
      container.innerHTML = `
        <div style="overflow-x:auto;">
          <table class="history-table">
            <thead>
              <tr>
                <th>Recorded At</th><th>AQI</th><th>Category</th><th>PM2.5</th><th>PM10</th>
              </tr>
            </thead>
            <tbody>
              ${data.history.map(r => `
                <tr>
                  <td>${escapeHtml(formatTime(r.fetched_at))}</td>
                  <td style="color:${getAqiColor(r.aqi_value)};font-weight:600">${escapeHtml(r.aqi_value)}</td>
                  <td>${escapeHtml(r.category)}</td>
                  <td>${formatPollutant(r.pm25)}</td>
                  <td>${formatPollutant(r.pm10)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>`;
    } else {
      section.style.display = "none";
    }
  } catch {
    section.style.display = "none";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("city-input");
  const btn = document.getElementById("search-btn");
  if (input) {
    input.addEventListener("keypress", e => {
      if (e.key === "Enter") searchCity();
    });
  }
  if (btn) {
    btn.addEventListener("click", () => searchCity());
  }

  document.querySelectorAll(".city-chip").forEach(chip => {
    chip.addEventListener("click", () => searchCity(chip.dataset.city));
  });

  const last = getLastAqi();
  if (last && last.city) {
    if (input) input.value = last.city;
    renderAqi(last);
    loadHistory(last.city);
  }
});
