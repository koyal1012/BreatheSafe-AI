/**
 * main.js — BreatheSafe AI Global Utilities
 * Complete MVP implementation
 */
const API_BASE = window.location.origin;
/*const API_BASE = (
  window.location.protocol.startsWith("http") && window.location.port === "5000"
) ? window.location.origin : "http://localhost:5000";
*/

// ===================== SESSION MANAGEMENT =====================
let _sessionId = localStorage.getItem("bs_session_id");

async function getSessionId() {
  if (_sessionId) return _sessionId;
  try {
    const r = await fetch(`${API_BASE}/api/user/session`, { credentials: "include" });
    const d = await r.json();
    _sessionId = d.session_id;
    localStorage.setItem("bs_session_id", _sessionId);
  } catch {
    _sessionId = "local_" + Math.random().toString(36).slice(2);
    localStorage.setItem("bs_session_id", _sessionId);
  }
  return _sessionId;
}

// ===================== HTML ESCAPING & FORMATTING =====================
function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function formatRichText(text) {
  let safe = escapeHtml(text || "");
  safe = safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  safe = safe.replace(/`([^`]+)`/g, "<code>$1</code>");
  return safe;
}

// ===================== AQI UTILITIES =====================
function getAqiColor(aqi) {
  if (aqi <= 50)  return "#22c55e";
  if (aqi <= 100) return "#eab308";
  if (aqi <= 150) return "#f97316";
  if (aqi <= 200) return "#ef4444";
  if (aqi <= 300) return "#a855f7";
  return "#991b1b";
}

function getAqiCategory(aqi) {
  if (aqi <= 50)  return "Good";
  if (aqi <= 100) return "Moderate";
  if (aqi <= 150) return "Unhealthy for Sensitive Groups";
  if (aqi <= 200) return "Unhealthy";
  if (aqi <= 300) return "Very Unhealthy";
  return "Hazardous";
}

function getAqiEmoji(aqi) {
  if (aqi <= 50)  return "😊";
  if (aqi <= 100) return "😐";
  if (aqi <= 150) return "😷";
  if (aqi <= 200) return "🚨";
  if (aqi <= 300) return "⚠️";
  return "☠️";
}

window.BREATHESAFE = window.BREATHESAFE || {};

function storeLastAqi(data) {
  if (data && data.success) {
    window.BREATHESAFE.lastAqi = data;
    localStorage.setItem("bs_last_aqi", JSON.stringify(data));
  }
}

function getLastAqi() {
  if (window.BREATHESAFE.lastAqi) return window.BREATHESAFE.lastAqi;
  try {
    return JSON.parse(localStorage.getItem("bs_last_aqi") || "null");
  } catch { return null; }
}

// ===================== TOAST NOTIFICATIONS =====================
function showToast(message, type = "info", duration = 3500) {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    document.body.appendChild(container);
  }

  const icons = { success: "✅", error: "❌", warning: "⚠️", info: "ℹ️" };
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${icons[type] || "ℹ️"}</span><span>${escapeHtml(message)}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transition = "opacity 0.3s";
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

// ===================== NAVBAR UTILS =====================
function highlightActiveNav() {
  const path = window.location.pathname;
  const links = document.querySelectorAll(".nav-links a");
  links.forEach(link => {
    link.classList.remove("active");
    const href = link.getAttribute("href");
    if (href === "/" && (path === "/" || path === "/index.html")) {
      link.classList.add("active");
    } else if (href !== "/" && path.includes(href.replace("/", ""))) {
      link.classList.add("active");
    }
  });
}

function initMobileNav() {
  const navbar = document.querySelector(".navbar");
  const navLinks = document.querySelector(".nav-links");
  if (!navbar || !navLinks) return;

  let toggle = navbar.querySelector(".nav-toggle");
  if (!toggle) {
    toggle = document.createElement("button");
    toggle.className = "nav-toggle";
    toggle.type = "button";
    toggle.setAttribute("aria-label", "Toggle navigation menu");
    toggle.textContent = "☰";
    navbar.appendChild(toggle);
  }

  toggle.addEventListener("click", () => {
    navLinks.classList.toggle("open");
    toggle.textContent = navLinks.classList.contains("open") ? "✕" : "☰";
  });

  navLinks.querySelectorAll("a").forEach(a => {
    a.addEventListener("click", () => {
      navLinks.classList.remove("open");
      toggle.textContent = "☰";
    });
  });
}

function updateNavAqi(aqi) {
  const dot = document.querySelector(".nav-aqi-dot");
  const text = document.querySelector(".nav-aqi-text");
  if (dot) dot.style.background = getAqiColor(aqi);
  if (text) text.textContent = `AQI ${aqi}`;
}

// ===================== HEALTH CHECK =====================
async function checkBackendHealth() {
  try {
    const r = await fetch(`${API_BASE}/api/health`);
    const d = await r.json();
    console.log("[BreatheSafe] Backend connected:", d.message);
    window.BREATHESAFE.health = d;
    return d;
  } catch (err) {
    console.warn("[BreatheSafe] Backend not reachable. Start: python app.py");
    return null;
  }
}

// ===================== API HELPERS =====================
async function apiFetch(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    credentials: "include",
    ...options
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error((payload && (payload.error || payload.message)) || `HTTP ${response.status}`);
  }
  return payload;
}

async function apiGet(path) { return apiFetch(path); }
async function apiPost(path, body) {
  return apiFetch(path, {
    method: "POST",
    body: JSON.stringify(body)
  });
}
async function apiDelete(path) {
  return apiFetch(path, { method: "DELETE" });
}

// ===================== SPINNER UTILS =====================
function showSpinner(containerId, message = "Loading...") {
  const el = document.getElementById(containerId);
  if (el) el.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>${escapeHtml(message)}</p></div>`;
}

function showEmpty(containerId, icon = "📭", message = "No data yet.") {
  const el = document.getElementById(containerId);
  if (el) el.innerHTML = `<div class="empty-state"><div class="empty-icon">${icon}</div><p>${escapeHtml(message)}</p></div>`;
}

// ===================== FORMAT HELPERS =====================
function formatPollutant(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "N/A";
  return typeof val === "number" ? val.toFixed(1) : val;
}

function formatTime(isoStr) {
  if (!isoStr) return "—";
  try {
    const normalized = isoStr.includes("T") ? isoStr : isoStr.replace(" ", "T") + "Z";
    return new Date(normalized).toLocaleString("en-IN", {
      day: "numeric", month: "short",
      hour: "2-digit", minute: "2-digit"
    });
  } catch { return isoStr; }
}

// ===================== INIT =====================
document.addEventListener("DOMContentLoaded", () => {
  checkBackendHealth();
  highlightActiveNav();
  initMobileNav();
  getSessionId();

  const lastAqi = getLastAqi();
  if (lastAqi && typeof lastAqi.aqi === "number") updateNavAqi(lastAqi.aqi);
});
