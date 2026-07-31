# Arhitektura

## Tok podataka

```mermaid
flowchart LR
    A[Korisnik unosi URL\n(web UI, extension popup ili API klijent)] --> B[POST /predict\nFastAPI]
    B --> C[URLFeatureExtractor\nfeatures/extractor.py]
    C --> C1[URL-only parsing\nbez mreže]
    C --> C2[Live provjere\nSSL / WHOIS / DNS / HTML]
    C --> C3[Approximated\nweb_traffic, PageRank, ...]
    C1 --> D[Vektor od 30 feature-a\nisti redoslijed kao trening skup]
    C2 --> D
    C3 --> D
    D --> E[RandomForestClassifier\nmodel/artifacts/random_forest_model.pkl]
    E --> F[predict_proba\nphishing vs legitimate]
    F --> G[PredictResponse\nklasifikacija, confidence,\ntop_features, notes]
    G --> H[Chrome/Edge extension popup\nzeleno = sigurno, crveno = sumnjivo]
    G --> I[Swagger UI / bilo koji API klijent]
    G --> J[frontend/ web UI\nservira ga FastAPI na /]
```

## Komponente

| Sloj | Fajl(ovi) | Odgovornost |
|---|---|---|
| Feature extraction | `features/extractor.py` | Iz sirovog URL-a rekonstruiše 30 feature-a ekvivalentnih UCI Phishing Websites Dataset-u |
| Model | `model/train.py`, `model/artifacts/*.pkl` | GridSearchCV trening Random Forest-a na UCI datasetu, serijalizacija modela |
| API | `api/main.py`, `api/schemas.py` | FastAPI aplikacija: `/predict`, `/health`, validacija, CORS, servira `frontend/` na `/` |
| Web UI | `frontend/` | Čist HTML/CSS/JS — unos URL-a, dugme "Provjeri", prikaz rezultata i top 3 feature-a |
| Extension | `extension/` | Manifest V3 popup koji poziva API i prikazuje rezultat |
| Testovi | `tests/` | pytest testovi za feature extraction i API |

## Zašto su neki feature-i aproksimirani

Originalni UCI dataset (2015) koristi nekoliko izvora koji više ne postoje kao besplatni javni servisi:

- **Alexa Web Traffic Rank** — Alexa je ugašena 2022.
- **Google Toolbar PageRank API** — ugašen 2016.
- **Google Index count** — zahtijeva scraping Google pretrage, što krši ToS.
- **Backlink count (Links_pointing_to_page)** — dostupno samo kroz plaćene SEO API-je (Ahrefs, Moz, Majestic).
- **Statistical_report** — originalno poređenje sa PhishTank/StopBadware crnim listama, koje zahtijevaju registrovan feed.

Za ovih 5 feature-a (`APPROXIMATED_FEATURES` u `features/extractor.py`) koristi se neutralna/konzervativna zamjenska vrijednost ili laka lokalna heuristika (npr. sumnjivi TLD-ovi za `Statistical_report`). API ih eksplicitno označava sa `"approximated": true` u odgovoru, tako da korisnik zna kojim feature-ima manje vjerovati.

Ostalih 25 feature-a se računaju u realnom vremenu: dio direktno iz stringa URL-a (IP adresa, dužina, `@`, broj poddomena...), a dio kroz stvarne mrežne provjere (TLS handshake za SSL status, WHOIS za starost domene, DNS rezolucija, HTTP GET + parsiranje HTML-a za anchor/iframe/formu feature-e).

**Poznato ograničenje:** ako se stranica ne može dohvatiti (offline, blokira scraping, timeout), HTML-bazirani feature-i (npr. `URL_of_Anchor`, drugi po važnosti feature u modelu) padaju na neutralni/"legitiman" default umjesto stvarne vrijednosti — što može dovesti do false negative na phishing stranicama koje su trenutno nedostupne ili blokiraju automatizovane zahtjeve. API o tome obavještava kroz `notes` polje u odgovoru.
