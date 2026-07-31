const FEATURE_LABELS = {
  having_IP_Address: "IP adresa umjesto domena",
  URL_Length: "Dužina URL-a",
  Shortining_Service: "URL shortener servis",
  having_At_Symbol: "'@' simbol u URL-u",
  double_slash_redirecting: "'//' redirekcija u putanji",
  Prefix_Suffix: "Crtica ('-') u domenu",
  having_Sub_Domain: "Broj poddomena",
  SSLfinal_State: "SSL sertifikat",
  Domain_registeration_length: "Dužina registracije domena",
  Favicon: "Favicon sa drugog domena",
  port: "Nestandardni port",
  HTTPS_token: "'https' kao trik u domenu",
  Request_URL: "Eksterni resursi (slike/skripte)",
  URL_of_Anchor: "Eksterni linkovi u <a> tagovima",
  Links_in_tags: "Eksterni linkovi u <meta>/<script>/<link>",
  SFH: "Obrada forme (Server Form Handler)",
  Submitting_to_email: "Slanje forme na email",
  Abnormal_URL: "Neusklađenost URL-a sa WHOIS podacima",
  Redirect: "Broj redirekcija",
  on_mouseover: "onMouseOver mijenja status bar",
  RightClick: "Blokiran desni klik",
  popUpWidnow: "Pop-up prozori sa formama",
  Iframe: "Skriveni iframe",
  age_of_domain: "Starost domena",
  DNSRecord: "DNS zapis postoji",
  web_traffic: "Web saobraćaj (rang)",
  Page_Rank: "Page rank",
  Google_Index: "Indeksiranost na Google-u",
  Links_pointing_to_page: "Broj linkova koji pokazuju na stranicu",
  Statistical_report: "Poznate phishing crne liste",
};

const API_BASE = "";
const form = document.getElementById("predict-form");
const input = document.getElementById("url-input");
const submitBtn = document.getElementById("submit-btn");
const errorBox = document.getElementById("error-box");
const result = document.getElementById("result");
const banner = document.getElementById("result-banner");
const icon = document.getElementById("result-icon");
const label = document.getElementById("result-label");
const confidence = document.getElementById("result-confidence");
const notesBox = document.getElementById("notes");
const featureList = document.getElementById("feature-list");

function verdictFromValue(value) {
  if (value === -1) return { cls: "suspicious", text: "sumnjivo" };
  if (value === 1) return { cls: "safe", text: "sigurno" };
  return { cls: "neutral", text: "neutralno" };
}

function renderResult(data) {
  result.classList.remove("hidden");
  errorBox.classList.add("hidden");

  const isPhishing = data.classification === "phishing";
  banner.className = "banner " + (isPhishing ? "phishing" : "legitimate");
  icon.textContent = isPhishing ? "⚠️" : "✅";
  label.textContent = isPhishing ? "Phishing" : "Legitimna stranica";
  confidence.textContent = `Pouzdanost: ${(data.confidence * 100).toFixed(1)}%`;

  if (data.notes && data.notes.length > 0) {
    notesBox.textContent = data.notes.join(" ");
    notesBox.classList.remove("hidden");
  } else {
    notesBox.classList.add("hidden");
  }

  featureList.innerHTML = "";
  const topThree = (data.top_features || []).slice(0, 3);
  for (const f of topThree) {
    const verdict = verdictFromValue(f.value);
    const li = document.createElement("li");
    li.className = "feature-item";

    const dot = document.createElement("span");
    dot.className = "dot " + verdict.cls;

    const name = document.createElement("span");
    name.className = "feature-name";
    name.textContent = FEATURE_LABELS[f.feature] || f.feature;

    const verdictText = document.createElement("span");
    verdictText.className = "feature-verdict";
    verdictText.textContent = verdict.text;

    li.append(dot, name, verdictText);
    featureList.appendChild(li);
  }
}

function showError(message) {
  result.classList.add("hidden");
  errorBox.textContent = message;
  errorBox.classList.remove("hidden");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const url = input.value.trim();
  if (!url) return;

  submitBtn.disabled = true;
  submitBtn.textContent = "Provjera...";

  try {
    const response = await fetch(`${API_BASE}/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Greška pri provjeri URL-a.");
    }

    renderResult(data);
  } catch (err) {
    showError(
      err.message === "Failed to fetch"
        ? "Ne mogu da se povežem sa API-jem. Provjeri da je backend pokrenut (python run.py)."
        : err.message
    );
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Provjeri";
  }
});
