const DEFAULT_API_BASE = "http://localhost:8000";

const el = {
  urlBox: document.getElementById("url-box"),
  loading: document.getElementById("loading"),
  result: document.getElementById("result"),
  error: document.getElementById("error"),
  verdictBadge: document.getElementById("verdict-badge"),
  verdictIcon: document.getElementById("verdict-icon"),
  verdictText: document.getElementById("verdict-text"),
  confidenceValue: document.getElementById("confidence-value"),
  confidenceFill: document.getElementById("confidence-fill"),
  featuresList: document.getElementById("features-list"),
  notesList: document.getElementById("notes-list"),
  apiBaseInput: document.getElementById("api-base"),
  saveApiBaseBtn: document.getElementById("save-api-base"),
  recheckBtn: document.getElementById("recheck"),
};

let currentUrl = null;

function show(elm) { elm.classList.remove("hidden"); }
function hide(elm) { elm.classList.add("hidden"); }

async function getApiBase() {
  const { apiBase } = await chrome.storage.local.get("apiBase");
  return apiBase || DEFAULT_API_BASE;
}

async function getActiveTabUrl() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab?.url || "";
}

function flagClassFor(value) {
  if (value === -1) return "suspicious";
  if (value === 0) return "neutral";
  return "ok";
}

function renderResult(data) {
  hide(el.loading);
  hide(el.error);
  show(el.result);

  const isPhishing = data.classification === "phishing";
  el.verdictBadge.className = "verdict-badge " + (isPhishing ? "danger" : "safe");
  el.verdictIcon.textContent = isPhishing ? "⚠️" : "✅";
  el.verdictText.textContent = isPhishing
    ? "Sumnjivo — moguć phishing"
    : "Izgleda sigurno";

  const pct = Math.round(data.confidence * 100);
  el.confidenceValue.textContent = pct + "%";
  el.confidenceFill.style.width = pct + "%";
  el.confidenceFill.className = "confidence-fill " + (isPhishing ? "danger" : "safe");

  el.featuresList.innerHTML = "";
  for (const feat of data.top_features) {
    const li = document.createElement("li");
    const label = document.createElement("span");
    label.textContent = feat.feature;
    const right = document.createElement("span");

    const flag = document.createElement("span");
    flag.className = "flag " + flagClassFor(feat.value);
    flag.textContent = feat.value;
    right.appendChild(flag);

    if (feat.approximated) {
      const approx = document.createElement("span");
      approx.className = "flag approx";
      approx.textContent = "approx.";
      right.appendChild(approx);
    }

    li.appendChild(label);
    li.appendChild(right);
    el.featuresList.appendChild(li);
  }

  el.notesList.innerHTML = "";
  if (data.notes && data.notes.length) {
    show(el.notesList);
    for (const note of data.notes) {
      const li = document.createElement("li");
      li.textContent = note;
      el.notesList.appendChild(li);
    }
  } else {
    hide(el.notesList);
  }
}

function renderError(message) {
  hide(el.loading);
  hide(el.result);
  show(el.error);
  el.error.textContent = message;
}

async function checkUrl() {
  if (!currentUrl || !/^https?:\/\//i.test(currentUrl)) {
    renderError("Ova stranica nema http(s) URL koji se može provjeriti.");
    return;
  }

  hide(el.result);
  hide(el.error);
  show(el.loading);

  const apiBase = await getApiBase();

  try {
    const resp = await fetch(`${apiBase}/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: currentUrl }),
    });

    if (!resp.ok) {
      const body = await resp.json().catch(() => ({}));
      throw new Error(body.detail || `API greška (HTTP ${resp.status})`);
    }

    const data = await resp.json();
    renderResult(data);
  } catch (err) {
    renderError(
      `Ne mogu kontaktirati API na ${apiBase}. Provjerite da li backend radi ` +
      `(python run.py) i da je adresa ispravna. (${err.message})`
    );
  }
}

async function init() {
  el.apiBaseInput.value = await getApiBase();

  currentUrl = await getActiveTabUrl();
  el.urlBox.textContent = currentUrl || "(nema URL-a)";

  el.saveApiBaseBtn.addEventListener("click", async () => {
    const value = el.apiBaseInput.value.trim().replace(/\/$/, "");
    await chrome.storage.local.set({ apiBase: value || DEFAULT_API_BASE });
    checkUrl();
  });

  el.recheckBtn.addEventListener("click", checkUrl);

  await checkUrl();
}

init();
