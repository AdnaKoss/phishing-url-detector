# Phishing URL Detector

Aplikacija za detekciju phishing URL-ova u realnom vremenu — REST API (FastAPI) +
web frontend + Chrome/Edge browser extension — izgrađena na modelu iz bachelor rada
**"Primjena mašinskog učenja u detekciji phishing napada"** (originalni materijali:
[`thesis/`](thesis/)).

Originalni rad je trenirao i uporedio tri modela (Logistic Regression, Decision Tree,
Random Forest) na [UCI Phishing Websites Dataset-u](https://archive.ics.uci.edu/dataset/327/phishing+websites)
(11.055 uzoraka, 30 atributa) i pokazao da Random Forest daje najbolje rezultate.
Ovaj projekat tu analizu pretvara u funkcionalnu aplikaciju: umjesto predikcije nad
gotovim redovima dataseta, `features/extractor.py` iz **sirovog URL-a** u realnom
vremenu rekonstruiše ekvivalentnih 30 feature-a (SSL provjera, WHOIS, DNS, parsiranje
HTML-a...), a API i extension omogućavaju da se bilo koji URL provjeri odmah.

## Rezultati modela

Model je ponovo treniran po istoj metodologiji kao u radu (80/20 stratifikovana podjela,
`random_state=42`), uz dodatak **GridSearchCV** tuninga hiperparametara umjesto fiksnog
`n_estimators=100`:

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Logistic Regression | 92.76% | 93.43% | 90.00% | 91.68% | 97.84% |
| Decision Tree | 95.07% | 94.76% | 94.08% | 94.42% | 98.53% |
| **Random Forest (GridSearchCV)** | **97.65%** | **98.23%** | **96.43%** | **97.32%** | **99.75%** |

(Bachelor rad je sa fiksnim hiperparametrima dobio 97.06% accuracy / 96.66% F1 / 0.9961
AUC — GridSearchCV tuning (`max_depth=20, max_features=log2, n_estimators=300`) je
rezultate blago poboljšao.)

Najvažniji feature-i (`model/artifacts/metadata.json`) potvrđuju nalaz iz rada:
**`SSLfinal_State`** (30.1% važnosti) i **`URL_of_Anchor`** — udio spoljnih linkova u
`<a>` tagovima (24.5%) — su i dalje ubjedljivo najuticajniji.

Pun izvještaj poređenja modela: [`model/artifacts/model_comparison.csv`](model/artifacts/model_comparison.csv).
Grafici iz originalnog rada (matrice konfuzije, ROC krive, feature importance...):
[`thesis/results/`](thesis/results/).

## Arhitektura

Detaljan dijagram toka i objašnjenje koji su feature-i aproksimirani (i zašto) su u
[`ARCHITECTURE.md`](ARCHITECTURE.md).

```
URL  →  feature extraction (features/)  →  Random Forest (model/)  →  FastAPI (api/)  →  extension / API klijent
```

## Struktura projekta

```
api/            FastAPI aplikacija (main.py, schemas.py)
features/       Ekstrakcija feature-a iz sirovog URL-a
model/          Trening skripta (train.py) + serijalizovani model (artifacts/)
frontend/       Čist HTML/CSS/JS web UI (input + dugme "Provjeri" + rezultat)
extension/      Chrome/Edge Manifest V3 extension
tests/          pytest testovi (feature extraction + API)
data/           UCI Phishing Websites dataset (.arff)
thesis/         Originalni bachelor rad (PDF, prezentacija, stari skript, grafici)
```

## Pokretanje lokalno

Zahtijeva Python 3.10+.

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

pip install -r requirements.txt
```

Model je već istreniran i uključen u repo (`model/artifacts/random_forest_model.pkl`),
pa API radi odmah. Da ga ponovo istreniraš od nule (npr. nakon izmjene feature-a):

```bash
python -m model.train
```

Pokretanje API-ja:

```bash
python run.py
```

API je dostupan na `http://localhost:8000`, a interaktivna Swagger dokumentacija na
`http://localhost:8000/docs`. Web UI (`frontend/`) se servira sa iste adrese —
otvori `http://localhost:8000/` u browseru, unesi URL i klikni **Provjeri**.

### Primjer poziva

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d "{\"url\": \"https://www.example.com\"}"
```

```json
{
  "url": "https://www.example.com",
  "classification": "legitimate",
  "confidence": 0.9833,
  "phishing_probability": 0.0167,
  "legitimate_probability": 0.9833,
  "top_features": [
    {"feature": "SSLfinal_State", "value": 1, "importance": 0.30144, "approximated": false},
    {"feature": "URL_of_Anchor", "value": 1, "importance": 0.24459, "approximated": false}
  ],
  "notes": []
}
```

`notes` sadrži upozorenja kad neki live feature nije mogao biti provjeren (npr. sajt
nedostupan, WHOIS timeout) — u tom slučaju taj feature koristi neutralni/legitiman
default (vidi [ARCHITECTURE.md](ARCHITECTURE.md#poznato-ograničenje)).

## Web frontend

Jednostavan HTML/CSS/JS UI u [`frontend/`](frontend/) (bez build koraka, bez
framework-a) — FastAPI ga servira direktno na `/` pored API ruta (vidi
`app.mount("/", StaticFiles(...))` u [`api/main.py`](api/main.py)), pa je dovoljno
pokrenuti `python run.py` i otvoriti `http://localhost:8000/`.

Unosi se URL, klikne se **Provjeri**, i prikazuje se:

- vizuelni indikator (zeleno = legitimna stranica, crveno = phishing) sa confidence score-om,
- napomene kad neki live feature nije mogao biti provjeren (npr. sajt nedostupan),
- top 3 feature-a koji su najviše uticali na tu konkretnu odluku, sa oznakom
  da li trenutno ukazuju na rizik (crvena tačka), su neutralni (žuta) ili
  ukazuju na legitimnost (zelena).

## Browser extension (Chrome / Edge)

1. Pokreni API lokalno (`python run.py`) ili deployuj ga (vidi ispod) i po potrebi
   dodaj deployani URL u `extension/manifest.json` pod `host_permissions`.
2. Otvori `chrome://extensions` (ili `edge://extensions`).
3. Uključi **Developer mode**.
4. Klikni **Load unpacked** i izaberi folder `extension/`.
5. Klikni na ikonicu extension-a dok si na bilo kojoj stranici — automatski provjerava
   trenutni URL taba i prikazuje rezultat (zeleno = sigurno, crveno = sumnjivo) sa
   confidence score-om i najuticajnijim feature-ima.
6. Adresa API-ja se može promijeniti u polju na dnu popup-a (podrazumijevano
   `http://localhost:8000`) — korisno kad je API deployan na Render/Railway/Fly.io.

## Testovi

```bash
python -m pytest tests/ -v
```

`tests/test_features.py` testira ekstrakciju feature-a (offline režim, bez mrežnih
poziva, deterministički). `tests/test_api.py` testira `/health` i `/predict` kroz
FastAPI `TestClient`.

## Deployment

### Docker

```bash
docker build -t phishing-detector-api .
docker run -p 8000:8000 phishing-detector-api
```

Model je dio image-a (`model/artifacts/`), pa nije potreban trening pri pokretanju.

### Render / Railway / Fly.io (besplatni tier)

Sva tri servisa mogu direktno deployati ovaj `Dockerfile` iz GitHub repo-a:

- **Render**: New → Web Service → poveži repo → Render prepoznaje `Dockerfile`
  automatski → postavi port na `8000`.
- **Railway**: New Project → Deploy from GitHub repo → Railway automatski detektuje
  `Dockerfile`.
- **Fly.io**: `fly launch` u root-u projekta (detektuje `Dockerfile`), zatim `fly deploy`.

Nakon deploya, ažuriraj `extension/manifest.json` (`host_permissions`) i unesi novu
API adresu u popup extension-a.

## Napomena o performansama i ograničenjima

- Model je treniran isključivo na UCI Phishing Websites Dataset-u iz 2015. godine;
  distribucija savremenih phishing napada se mogla promijeniti.
- 5 od 30 feature-a (`web_traffic`, `Page_Rank`, `Google_Index`,
  `Links_pointing_to_page`, `Statistical_report`) se ne mogu pouzdano izračunati u
  realnom vremenu bez plaćenih API-ja i koriste aproksimaciju — vidi
  [ARCHITECTURE.md](ARCHITECTURE.md#zašto-su-neki-feature-i-aproksimirani).
- Ako stranica nije dostupna u trenutku provjere (blokira automatizovane zahtjeve,
  spora je, offline), HTML-bazirani feature-i (uključujući drugi najvažniji,
  `URL_of_Anchor`) padaju na neutralni default, što može sniziti tačnost detekcije
  baš na teže dostupnim phishing stranicama.
- Alat je namijenjen kao demonstracija/portfolio projekat, ne kao zamjena za
  produkcioni sigurnosni proizvod.

## Veza sa bachelor radom

Ovaj repo nadograđuje bachelor rad "Primjena mašinskog učenja u detekciji phishing
napada" (originalni PDF, prezentacija i skripta: [`thesis/`](thesis/)) iz statičke
analize u Jupyter/skript okruženju u funkcionalnu, deployabilnu aplikaciju sa realnim
API-jem i browser extension-om.
