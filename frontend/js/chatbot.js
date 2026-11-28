/**
 * chatbot.js — AI Chatbot Interface
 */

let isSending = false;

function updateContextPill() {
  const pillText = document.getElementById("chat-context-text");
  const lastAqi = getLastAqi();
  if (!pillText) return;
  if (lastAqi && lastAqi.city) {
    const label = lastAqi.demo ? "DEMO" : "LIVE";
    pillText.textContent = `${lastAqi.city}: AQI ${lastAqi.aqi} (${lastAqi.category}) [${label}]`;
  } else {
    pillText.textContent = "Search a city on Dashboard for live AQI context";
  }
}

function renderWelcomeIfEmpty(messages) {
  const container = document.getElementById("chat-messages");
  if (!messages || messages.length === 0) {
    container.innerHTML = `
      <div class="chat-empty-welcome">
        <div style="font-size:2.5rem;margin-bottom:0.5rem;">🌿🤖</div>
        <h3>Ask BreatheSafe AI Anything About Air Quality</h3>
        <p style="font-size:0.88rem;margin-top:0.4rem;">
          Get tailored advice for winter smog, PM2.5 health risks, safer outdoor timings,
          and indoor air protection for children, adults, and elderly family members.
        </p>
      </div>`;
    return true;
  }
  return false;
}

function appendMessage(role, text, timestamp = null, isDemo = false) {
  const container = document.getElementById("chat-messages");
  const welcome = container.querySelector(".chat-empty-welcome");
  if (welcome) welcome.remove();

  const row = document.createElement("div");
  row.className = `chat-message ${role}`;

  const avatar = role === "user" ? "👤" : "🌿";
  const timeLabel = timestamp ? formatTime(timestamp) : new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
  const badgeHtml = isDemo ? `<span class="demo-badge" style="margin-bottom:0.35rem;">⚠️ Fallback Reply</span><br>` : "";

  row.innerHTML = `
    <div class="chat-avatar">${avatar}</div>
    <div class="chat-bubble">
      ${badgeHtml}<div>${formatRichText(text)}</div>
      <div class="chat-meta">${escapeHtml(timeLabel)}</div>
    </div>`;

  container.appendChild(row);
  container.scrollTop = container.scrollHeight;
}

function showTyping() {
  const container = document.getElementById("chat-messages");
  removeTyping();
  const row = document.createElement("div");
  row.className = "chat-message assistant";
  row.id = "typing-row";
  row.innerHTML = `
    <div class="chat-avatar">🌿</div>
    <div class="typing-indicator">
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
    </div>`;
  container.appendChild(row);
  container.scrollTop = container.scrollHeight;
}

function removeTyping() {
  const el = document.getElementById("typing-row");
  if (el) el.remove();
}

async function loadChatHistory() {
  const container = document.getElementById("chat-messages");
  try {
    const sid = await getSessionId();
    const data = await apiGet(`/api/chat/history?session_id=${encodeURIComponent(sid)}&limit=30`);
    container.innerHTML = "";
    if (!renderWelcomeIfEmpty(data.messages)) {
      data.messages.forEach(m => appendMessage(m.role, m.message, m.created_at));
    }
  } catch (err) {
    renderWelcomeIfEmpty([]);
    showToast("Could not load chat history. Is Flask running?", "warning");
  }
}

async function sendChatMessage(overrideMessage = null) {
  if (isSending) return;
  const input = document.getElementById("chat-input");
  const sendBtn = document.getElementById("send-btn");
  const message = (overrideMessage !== null ? overrideMessage : input.value).trim();

  if (!message) {
    showToast("Please type a question first.", "warning");
    return;
  }

  isSending = true;
  sendBtn.disabled = true;
  if (overrideMessage === null) input.value = "";
  input.style.height = "auto";

  appendMessage("user", message);
  showTyping();

  try {
    const sid = await getSessionId();
    const aqiContext = getLastAqi();
    const data = await apiPost("/api/chat/message", {
      session_id: sid,
      message,
      aqi_context: aqiContext
    });

    removeTyping();

    if (data.success) {
      appendMessage("assistant", data.reply);
    } else if (data.demo_reply) {
      appendMessage("assistant", data.demo_reply, null, true);
      showToast(data.error || "Using fallback response.", "warning");
    } else {
      appendMessage("assistant", "Sorry, I couldn't process your request right now.", null, true);
      showToast(data.error || "Chat request failed.", "error");
    }
  } catch (err) {
    removeTyping();
    appendMessage("assistant", "Unable to reach BreatheSafe AI server. Please check that the Flask backend is running.", null, true);
    showToast(err.message || "Connection failed.", "error");
  } finally {
    isSending = false;
    sendBtn.disabled = false;
    input.focus();
  }
}

async function clearConversation() {
  try {
    const sid = await getSessionId();
    await apiPost("/api/chat/clear", { session_id: sid });
    renderWelcomeIfEmpty([]);
    showToast("Chat history cleared.", "success");
  } catch (err) {
    showToast(err.message || "Could not clear chat.", "error");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  updateContextPill();
  loadChatHistory();

  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const clearBtn = document.getElementById("clear-chat-btn");

  form.addEventListener("submit", e => {
    e.preventDefault();
    sendChatMessage();
  });

  input.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendChatMessage();
    }
  });

  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 120) + "px";
  });

  clearBtn.addEventListener("click", clearConversation);

  document.querySelectorAll(".quick-prompt-btn").forEach(btn => {
    btn.addEventListener("click", () => sendChatMessage(btn.dataset.prompt));
  });
});
