from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

def naslov(tekst, nivo=1):
    doc.add_heading(tekst, level=nivo)

def paragraf(tekst):
    p = doc.add_paragraph(tekst)
    p.paragraph_format.space_after = Pt(6)

def kod_linija(linija, objasnjenje):
    p = doc.add_paragraph()
    run_kod = p.add_run(f">>> {linija}\n")
    run_kod.font.name = "Courier New"
    run_kod.font.size = Pt(10)
    run_kod.font.color.rgb = RGBColor(0x20, 0x60, 0xA0)
    run_obj = p.add_run(objasnjenje)
    run_obj.font.size = Pt(11)
    p.paragraph_format.space_after = Pt(8)

# ─── NASLOV ───────────────────────────────────────────────────────────────────
naslov("Detaljna dokumentacija koda: Detekcija phishing napada pomoću mašinskog učenja", 1)
paragraf(
    "Ovaj dokument objašnjava svaku liniju Python koda koji je korišten u praktičnom dijelu "
    "diplomskog rada 'Primjena mašinskog učenja u detekciji phishing napada'. "
    "Objašnjenja su pisana tako da ih može razumjeti svako ko ima osnovno poznavanje Pythona."
)

# ─── 1. ŠTA JE DATASET ────────────────────────────────────────────────────────
naslov("1. Odakle dolazi dataset i šta je u njemu", 2)
paragraf(
    "Dataset koji se koristi u ovom projektu zove se 'UCI Phishing Websites Dataset'. "
    "Kreiran je od strane istraživača Mohammada, Thabtaha i McCluskeya i javno je dostupan "
    "na UCI Machine Learning Repository (sveučilišna baza datasetova koja se koristi u "
    "akademskim istraživanjima širom svijeta)."
)
paragraf(
    "Dataset se nalazi u fajlu: data/phishing_dataset.arff"
)
paragraf(
    "ARFF (Attribute-Relation File Format) je format koji je razvio Weka alat za mašinsko učenje. "
    "Funkcioniše slično kao CSV, ali na početku fajla opisuje svaki atribut (kolonu)."
)
paragraf(
    "Šta dataset sadrži:\n"
    "• Ukupno ~11.000 web stranica (redova)\n"
    "• Svaka web stranica ima 30 atributa (features/karakteristika)\n"
    "• Svaki atribut ima vrijednost -1, 0 ili 1 (kodirane kategorije)\n"
    "• Zadnji stupac 'Result' govori je li stranica phishing (-1) ili legitimna (1)"
)
paragraf(
    "Primjeri atributa (features) u datasetu:\n"
    "• having_IP_Address — Da li URL sadrži IP adresu umjesto naziva domene (npr. http://192.168.1.1/login)\n"
    "• URL_Length — Dužina URL-a (kratki=1, srednji=0, dugi=-1)\n"
    "• having_At_Symbol — Da li URL sadrži @ znak (phishing trik: http://legitimna.com@zlonamjerna.com)\n"
    "• SSLfinal_State — Da li stranica koristi HTTPS i ima validan SSL certifikat\n"
    "• age_of_domain — Starost domene (phishing domene su obično nove, < 6 mjeseci)\n"
    "• DNSRecord — Da li domena postoji u DNS zapisima\n"
    "• Google_Index — Da li je stranica indeksirana na Googleu\n"
    "• Redirect — Koliko puta URL preusmjerava korisnika\n"
    "• Iframe — Da li stranica koristi skriveni iframe (čest phishing trik)"
)

# ─── 2. ŠTA JE URAĐENO KORAK PO KORAK ────────────────────────────────────────
naslov("2. Šta je urađeno u projektu (ukratko)", 2)
paragraf(
    "1. Preuzet je javni UCI Phishing dataset i stavljen u folder data/\n"
    "2. Napisan je Python kod (phishing_detection.py) koji:\n"
    "   a) Učita dataset\n"
    "   b) Obradi podatke\n"
    "   c) Podijeli ih na trening i test skup\n"
    "   d) Trenira 3 ML modela\n"
    "   e) Izmjeri i ispiše rezultate\n"
    "   f) Nacrta grafički prikaz rezultata\n"
    "3. Rezultati (grafovi i tabela) su snimljeni u folder results/"
)

# ─── 3. OBJAŠNJENJE KODA LINIJU PO LINIJU ─────────────────────────────────────
naslov("3. Objašnjenje koda liniju po liniju", 2)

naslov("3.1 Importi (uvoz biblioteka)", 3)
paragraf(
    "Na početku koda uvozimo sve vanjske biblioteke koje su nam potrebne. "
    "Biblioteka je gotov paket koda koji neko drugi napisao, a mi ga koristimo bez da ga moramo pisati ispočetka."
)

kod_linija(
    "import numpy as np",
    "NumPy je biblioteka za rad s numeričkim podacima i matricama. "
    "Koristimo je za kreiranje nizova (arrays) i matematičke operacije. "
    "'as np' znači da ćemo je zvati kratko 'np' umjesto 'numpy' u ostatku koda."
)
kod_linija(
    "import pandas as pd",
    "Pandas je biblioteka za rad s tabelarnim podacima (slično Excelu). "
    "Glavni objekt u pandasima je DataFrame — tablica sa redovima i kolonama. "
    "'as pd' znači da ćemo je zvati kratko 'pd'."
)
kod_linija(
    "import matplotlib.pyplot as plt",
    "Matplotlib je biblioteka za crtanje grafova. "
    "'pyplot' je modul unutar matplotliba koji funkcioniše slično kao MATLAB. "
    "'as plt' je standardna skraćenica."
)
kod_linija(
    "from scipy.io import arff",
    "SciPy je naučna biblioteka za Python. "
    "Ovdje iz nje uvozimo samo modul 'arff' koji zna čitati .arff fajlove (naš format dataseta). "
    "'from ... import ...' znači: iz biblioteke scipy.io uzmi samo funkciju arff."
)
kod_linija(
    "from sklearn.model_selection import train_test_split",
    "Scikit-learn (sklearn) je najpopularnija Python biblioteka za mašinsko učenje. "
    "'train_test_split' je funkcija koja automatski dijeli dataset na dio za treniranje i dio za testiranje."
)
kod_linija(
    "from sklearn.linear_model import LogisticRegression",
    "Uvozimo algoritam Logistička Regresija iz sklearn-a. "
    "Ovaj algoritam klasificira podatke koristeći matematičku logističku funkciju (sigmoid). "
    "Uprkos imenu, koristi se za klasifikaciju (da/ne), ne za regresiju."
)
kod_linija(
    "from sklearn.tree import DecisionTreeClassifier",
    "Uvozimo algoritam Stablo Odlučivanja (Decision Tree). "
    "Ovaj algoritam gradi strukturu nalik stablu gdje svaki čvor predstavlja jedno pitanje "
    "(npr. 'Da li URL sadrži @?'), a listovi stabla su konačne odluke (phishing ili legitimno)."
)
kod_linija(
    "from sklearn.ensemble import RandomForestClassifier",
    "Uvozimo algoritam Nasumična Šuma (Random Forest). "
    "Ovo je 'ensemble' metoda — kombinira rezultate stotinu različitih stabala odlučivanja "
    "i donosi odluku glasanjem. Generalno daje bolje rezultate od jednog stabla."
)
kod_linija(
    "from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score",
    "Uvozimo četiri funkcije za mjerenje koliko dobro model radi:\n"
    "  • accuracy_score  — udio tačnih predikcija od ukupnih\n"
    "  • precision_score — od svih koje je model označio kao phishing, koliko stvarno jeste\n"
    "  • recall_score    — od svih stvarnih phishing stranica, koliko je model uhvatio\n"
    "  • f1_score        — harmonijska sredina precision i recall (jedan broj koji kombinuje oba)"
)

naslov("3.2 Učitavanje dataseta", 3)

kod_linija(
    "data, _ = arff.loadarff('data/phishing_dataset.arff')",
    "Čitamo .arff fajl sa diska koristeći funkciju 'loadarff' koju smo uvezli. "
    "Ova funkcija vraća dva objekta: sami podaci i metadata (opis atributa). "
    "Podatke spremamo u varijablu 'data', a metadatu ignorišemo ('_' je Python konvencija za 'ne treba mi ovo'). "
    "Putanja 'data/phishing_dataset.arff' znači: u podfolderu 'data', fajl 'phishing_dataset.arff'."
)
kod_linija(
    "df = pd.DataFrame(data)",
    "Konvertujemo učitane podatke u pandas DataFrame (tabelu). "
    "DataFrame je najlakši oblik za manipulaciju podacima — funkcioniše kao Excel tablica u kodu. "
    "Varijabla 'df' je skraćenica za 'dataframe', standardna konvencija u data science-u."
)

naslov("3.3 Konverzija i obrada podataka", 3)
paragraf(
    "ARFF format pohranjuje kategorijske vrijednosti kao bytes (nizovi znakova poput b'-1', b'1'). "
    "Scikit-learn modeli rade s brojevima, ne s textom, pa moramo konvertovati."
)

kod_linija(
    "for col in df.columns:",
    "Petlja koja prolazi kroz svaku kolonu (atribut) u DataFrame tablici. "
    "'df.columns' je lista svih naziva kolona (having_IP_Address, URL_Length, itd.)."
)
kod_linija(
    "    df[col] = df[col].astype(float).astype(int)",
    "Za svaku kolonu: prvo konvertujemo vrijednosti u float (decimalni broj), "
    "pa onda u int (cijeli broj). "
    "Radimo dva koraka jer ARFF bytes → float → int je najsigurniji put konverzije. "
    "Direktno bytes → int bi bacilo grešku. "
    "Nakon ovoga sve vrijednosti su -1, 0 ili 1 kao pravi Python integeri."
)

naslov("3.4 Definisanje ulaznih i izlaznih podataka", 3)

kod_linija(
    "X = df.drop(columns=['Result'])",
    "Kreiramo matricu ulaznih podataka X (features). "
    "'drop' uklanja kolonu 'Result' iz tablice jer to je ono što trebamo predvidjeti — "
    "ne smijemo to dati modelu kao input jer bi 'varao'. "
    "X sadrži svih 30 atributa za svaku web stranicu (sve osim odgovora)."
)
kod_linija(
    "y = (df['Result'] == -1).astype(int)",
    "Kreiramo vektor izlaznih podataka y (labele/oznake). "
    "U datasetu: -1 = phishing, 1 = legitimno. "
    "Mi to preoblikujemo u: 1 = phishing, 0 = legitimno (standardna ML konvencija). "
    "Uslov 'df[Result] == -1' daje True/False za svaki red, "
    "a '.astype(int)' pretvara True→1, False→0."
)

naslov("3.5 Podjela na trening i test skup", 3)
paragraf(
    "Prije treniranja modela, moramo odvojiti dio podataka koji model NEĆE vidjeti tokom učenja. "
    "To radimo da bismo mogli pošteno testirati koliko dobro model funkcioniše na neviđenim podacima. "
    "Koristimo podjelu 80% trening / 20% test."
)

kod_linija(
    "X_train, X_test, y_train, y_test = train_test_split(",
    "Pozivamo funkciju train_test_split koja automatski nasumično miješa i dijeli podatke. "
    "Vraća 4 varijable:\n"
    "  • X_train — ulazni podaci za treniranje (80% dataseta)\n"
    "  • X_test  — ulazni podaci za testiranje (20% dataseta)\n"
    "  • y_train — tačni odgovori za trening skup\n"
    "  • y_test  — tačni odgovori za test skup (koristimo za provjeru predikcija)"
)
kod_linija(
    "    X, y, test_size=0.2, random_state=42, stratify=y",
    "Parametri funkcije:\n"
    "  • X, y          — podaci koje dijelimo\n"
    "  • test_size=0.2 — 20% ide u test skup, 80% u trening\n"
    "  • random_state=42 — 'sjeme' za nasumični generator, osigurava da podjela bude ista\n"
    "                      svaki put kad pokrenemo kod (42 je standardna konvencija)\n"
    "  • stratify=y    — osigurava da i trening i test skup imaju isti omjer phishing/legitimnih\n"
    "                    (bez ovoga moglo bi se desiti da test skup ima premalo phishing primjera)"
)

naslov("3.6 Definisanje modela", 3)
paragraf(
    "Definišemo tri modela kao Python rječnik (dictionary). "
    "Rječnik čuva parove ključ:vrijednost. Ovdje ključevi su nazivi modela, a vrijednosti su objekti modela."
)

kod_linija(
    "models = {",
    "Otvaramo Python rječnik. Koristimo rječnik da bismo mogli lako prolaziti kroz sve modele "
    "jednom petljom umjesto da za svaki model pišemo isti kod zasebno."
)
kod_linija(
    "    'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),",
    "Kreiramo objekt Logistička Regresija sa parametrima:\n"
    "  • max_iter=1000 — maksimalan broj iteracija optimizacije (bez ovoga bi bacilo upozorenje\n"
    "                    jer defaultnih 100 iteracija nije dovoljno za ovaj dataset)\n"
    "  • random_state=42 — reproducibilnost rezultata"
)
kod_linija(
    "    'Decision Tree': DecisionTreeClassifier(max_depth=10, random_state=42),",
    "Kreiramo objekt Stablo Odlučivanja sa parametrima:\n"
    "  • max_depth=10 — maksimalna dubina stabla (broj nivoa pitanja). Bez ovog ograničenja\n"
    "                   stablo bi naučilo napamet trening podatke (overfitting) i loše\n"
    "                   bi radilo na novim podacima. 10 je razumna vrijednost.\n"
    "  • random_state=42 — reproducibilnost"
)
kod_linija(
    "    'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42),",
    "Kreiramo objekt Nasumična Šuma sa parametrima:\n"
    "  • n_estimators=100 — broj stabala u šumi. Model gradi 100 različitih stabala odlučivanja\n"
    "                       i kombinuje njihove predikcije. Više stabala = bolji rezultati,\n"
    "                       ali sporije treniranje. 100 je standardna vrijednost.\n"
    "  • random_state=42 — reproducibilnost"
)

naslov("3.7 Treniranje i evaluacija modela", 3)
paragraf(
    "Ovo je centralni dio koda. Prolazimo kroz svaki model, treniramo ga, dobivamo predikcije "
    "i mjerimo koliko dobro radi."
)

kod_linija(
    "results = {}",
    "Prazan rječnik u koji ćemo pohranjivati rezultate svakog modela. "
    "Trebamo ih sačuvati da bismo ih koristili za crtanje grafa."
)
kod_linija(
    "print(f\"\\n{'Model':<22} {'Accuracy':>10} {'Precision':>10} {'Recall':>10} {'F1-Score':>10}\")",
    "Ispisujemo zaglavlje tabele u terminal. "
    "f-string (f\"...\") omogućava umetanje varijabli direktno u string. "
    "'<22' znači poravnaj lijevo na 22 znaka, '>10' znači poravnaj desno na 10 znaka. "
    "Ovo osigurava da kolone budu uredno poravnate."
)
kod_linija(
    "print('-' * 65)",
    "Ispisuje liniju od 65 crtica kao separator u tabeli. "
    "Python automatski ponavlja string '*' puta — elegantno rješenje za liniju."
)
kod_linija(
    "for name, model in models.items():",
    "Petlja koja prolazi kroz rječnik 'models'. "
    "'.items()' vraća parove (ključ, vrijednost) — u svakoj iteraciji:\n"
    "  • 'name'  = naziv modela (npr. 'Random Forest')\n"
    "  • 'model' = objekt modela (npr. RandomForestClassifier)"
)
kod_linija(
    "    model.fit(X_train, y_train)",
    "TRENIRANJE MODELA. Ovo je najvažnija linija u cijelom kodu.\n"
    "'.fit()' je sklearn metoda koja trenira model — model analizira X_train (ulazne podatke)\n"
    "i y_train (tačne odgovore) i uči obrasce koji razlikuju phishing od legitimnih stranica.\n"
    "Nakon ove linije, model je 'naučen' i spreman za predikcije.\n"
    "Ova linija može trajati od sekunde (Logistic Regression) do nekoliko sekundi (Random Forest)."
)
kod_linija(
    "    y_pred = model.predict(X_test)",
    "TESTIRANJE MODELA. Dajemo modelu test podatke (X_test) koje NIKAD nije vidio.\n"
    "Model za svaku web stranicu predviđa: 1 (phishing) ili 0 (legitimno).\n"
    "Rezultat je lista predikcija — jedna za svaki red u test skupu.\n"
    "Varijabla 'y_pred' sadrži šta MODEL misli da je svaka stranica."
)
kod_linija(
    "    acc  = accuracy_score(y_test, y_pred)",
    "Računamo Accuracy (tačnost).\n"
    "Poredimo y_test (stvarne oznake) sa y_pred (predikcije modela).\n"
    "Accuracy = broj tačnih predikcija / ukupan broj predikcija.\n"
    "Npr. accuracy=0.97 znači da je model pogodio 97% stranica ispravno."
)
kod_linija(
    "    prec = precision_score(y_test, y_pred, zero_division=0)",
    "Računamo Precision (preciznost).\n"
    "Precision = od svih koje je model označio kao phishing, koliko JE stvarno phishing.\n"
    "Visoka precision = malo lažnih uzbuna (legitimnih stranica koje model pogrešno označi kao phishing).\n"
    "'zero_division=0' sprečava grešku ako model nikad ne predikcira phishing (edge case)."
)
kod_linija(
    "    rec  = recall_score(y_test, y_pred, zero_division=0)",
    "Računamo Recall (odziv / osjetljivost).\n"
    "Recall = od svih STVARNIH phishing stranica, koliko je model UHVATIO.\n"
    "Visok recall = malo propuštenih phishing stranica (mali broj opasnih stranica koje prođu nezamijećene).\n"
    "U sigurnosti je recall kritičan — bolje je imati lažnu uzbunu nego propustiti napad."
)
kod_linija(
    "    f1   = f1_score(y_test, y_pred, zero_division=0)",
    "Računamo F1 Score.\n"
    "F1 = 2 * (precision * recall) / (precision + recall)\n"
    "F1 je harmonijska sredina koja balansira precision i recall u jednom broju.\n"
    "Koristan kad želimo jedan broj koji govori opću kvalitetu modela.\n"
    "Vrijednost između 0 i 1, bliže 1 = bolji model."
)
kod_linija(
    "    results[name] = [acc, prec, rec, f1]",
    "Pohranjujemo sve četiri metrike za ovaj model u rječnik 'results'.\n"
    "Ključ je naziv modela (npr. 'Random Forest'), vrijednost je lista [acc, prec, rec, f1].\n"
    "Trebamo ovo sačuvati za crtanje grafa."
)
kod_linija(
    "    print(f\"{name:<22} {acc:>10.4f} {prec:>10.4f} {rec:>10.4f} {f1:>10.4f}\")",
    "Ispisujemo jedan red tabele za ovaj model u terminal.\n"
    "'.4f' znači: prikaži broj sa tačno 4 decimale (npr. 0.9706).\n"
    "Poravnanje '<22' i '>10' osigurava uredno poravnate kolone."
)
kod_linija(
    "print('-' * 65)",
    "Ispisujemo završnu liniju separatora ispod tabele."
)

naslov("3.8 Vizualizacija — grafički prikaz rezultata", 3)
paragraf(
    "Nakon evaluacije crtamo grafikon koji vizualno prikazuje i uspoređuje performanse sva tri modela. "
    "Graf pomaže pri interpretaciji rezultata i direktno ide u diplomski rad."
)

kod_linija(
    "metric_names = ['Accuracy', 'Precision', 'Recall', 'F1-Score']",
    "Lista naziva metrika — koristiće se kao oznake na x-osi grafa."
)
kod_linija(
    "model_names  = list(results.keys())",
    "Izvlačimo nazive modela iz rječnika 'results'.\n"
    "'.keys()' vraća ključeve rječnika (nazive modela), 'list()' pretvara u listu.\n"
    "Rezultat: ['Logistic Regression', 'Decision Tree', 'Random Forest']"
)
kod_linija(
    "values = np.array(list(results.values()))",
    "Izvlačimo vrijednosti metrika i pretvaramo u NumPy matricu.\n"
    "'results.values()' su liste metrika za svaki model.\n"
    "'np.array()' ih pretvara u 2D matricu dimenzija 3x4 (3 modela, 4 metrike).\n"
    "NumPy matrica je potrebna za matematičke operacije pri pozicioniranju šipki na grafu."
)
kod_linija(
    "x = np.arange(len(metric_names))",
    "Kreiramo niz pozicija na x-osi: [0, 1, 2, 3] — jedna pozicija za svaku metriku.\n"
    "'np.arange(4)' vraća [0, 1, 2, 3]. Ovo su bazne pozicije grupiranih šipki."
)
kod_linija(
    "width = 0.25",
    "Širina svake šipke (bar) na grafu.\n"
    "Imamo 3 modela, svaki ima 0.25 širinu, ukupno 0.75 po grupi — šipke neće se preklapati."
)
kod_linija(
    "fig, ax = plt.subplots(figsize=(10, 6))",
    "Kreiramo matplotlib figuru (fig) i os/koordinatni sistem (ax).\n"
    "'figsize=(10, 6)' — dimenzije slike: 10 inča široko, 6 inča visoko.\n"
    "'fig' je cijela slika, 'ax' je prostor unutar slike gdje se crta graf.\n"
    "Ovaj pattern (fig, ax) je standardni matplotlib način rada."
)
kod_linija(
    "for i, name in enumerate(model_names):",
    "Petlja koja prolazi kroz nazive modela zajedno s indeksom (0, 1, 2).\n"
    "'enumerate()' vraća parove (indeks, vrijednost):\n"
    "  i=0, name='Logistic Regression'\n"
    "  i=1, name='Decision Tree'\n"
    "  i=2, name='Random Forest'"
)
kod_linija(
    "    ax.bar(x + i * width, values[i], width, label=name)",
    "Crtamo grupu šipki za jedan model.\n"
    "  • 'x + i * width' — pozicija šipki: svaki model pomjeren za i*0.25 u desno\n"
    "                       (da šipke budu jedna pored druge, ne jedna na drugu)\n"
    "  • 'values[i]'     — visine šipki (vrijednosti metrika za ovaj model)\n"
    "  • 'width'         — širina šipki (0.25)\n"
    "  • 'label=name'    — naziv modela za legendu grafa"
)
kod_linija(
    "ax.set_xlabel('Metrika')",
    "Postavljamo oznaku x-osi na 'Metrika'."
)
kod_linija(
    "ax.set_ylabel('Vrijednost')",
    "Postavljamo oznaku y-osi na 'Vrijednost'."
)
kod_linija(
    "ax.set_title('Usporedba performansi modela')",
    "Postavljamo naslov grafa."
)
kod_linija(
    "ax.set_xticks(x + width)",
    "Postavljamo pozicije oznaka na x-osi.\n"
    "'x + width' centrira oznaku metrike između tri šipke iste grupe."
)
kod_linija(
    "ax.set_xticklabels(metric_names)",
    "Postavljamo tekstualne oznake na x-osi: ['Accuracy', 'Precision', 'Recall', 'F1-Score']."
)
kod_linija(
    "ax.set_ylim(0.85, 1.0)",
    "Postavljamo raspon y-osi od 0.85 do 1.0.\n"
    "Svi naši rezultati su između 0.90 i 0.97, pa bi prikaz od 0 do 1 učinio razlike\n"
    "između modela gotovo nevidljivim. Zumiramo na relevantni raspon."
)
kod_linija(
    "ax.legend()",
    "Prikazujemo legendu grafa — objašnjava kojoj boji odgovara koji model."
)
kod_linija(
    "ax.grid(axis='y', alpha=0.3)",
    "Dodajemo horizontalne linije mreže (grid) na y-osi radi lakšeg očitavanja vrijednosti.\n"
    "'alpha=0.3' znači 30% prozirnosti — linije su suptilne i ne ometaju grafove."
)
kod_linija(
    "plt.tight_layout()",
    "Automatski prilagođava rasporede elemenata unutar figure da ništa ne izlazi van okvira\n"
    "i da nema preklapanja između naslova, oznaka osi i grafa."
)
kod_linija(
    "plt.savefig('results/metrics_comparison.png', dpi=150)",
    "Snima graf kao PNG sliku u folder results/.\n"
    "'dpi=150' — rezolucija slike (dots per inch). Viši DPI = oštrija slika.\n"
    "150 DPI je dovoljno za print u diplomskom radu."
)
kod_linija(
    "plt.show()",
    "Prikazuje graf u prozoru na ekranu. Izvršavanje se pauzira dok ne zatvorimo prozor."
)

# ─── 4. REZULTATI ─────────────────────────────────────────────────────────────
naslov("4. Rezultati i interpretacija", 2)
paragraf(
    "Nakon pokretanja koda dobivamo sljedeće rezultate (iz model_performance.csv):"
)

table = doc.add_table(rows=4, cols=5)
table.style = "Table Grid"
headers = ["Model", "Accuracy", "Precision", "Recall", "F1-Score"]
data_rows = [
    ["Logistic Regression", "0.9276", "0.9343", "0.9000", "0.9168"],
    ["Decision Tree",       "0.9489", "0.9474", "0.9367", "0.9420"],
    ["Random Forest",       "0.9706", "0.9731", "0.9602", "0.9666"],
]
for i, header in enumerate(headers):
    cell = table.rows[0].cells[i]
    cell.text = header
    cell.paragraphs[0].runs[0].bold = True
for row_idx, row_data in enumerate(data_rows):
    for col_idx, value in enumerate(row_data):
        table.rows[row_idx + 1].cells[col_idx].text = value

doc.add_paragraph()
paragraf(
    "Interpretacija rezultata:\n\n"
    "• Logistic Regression — accuracy 92.76%\n"
    "  Najjednostavniji model. Dobri rezultati za model koji pretpostavlja linearnu vezu\n"
    "  između atributa i klase. Recall 90% znači da propušta ~10% phishing stranica.\n\n"
    "• Decision Tree — accuracy 94.89%\n"
    "  Bolji od logistike. Hvata nelinearne obrasce. Recall 93.67% — manje propuštenih.\n\n"
    "• Random Forest — accuracy 97.06% (POBJEDNIK)\n"
    "  Kombinacija 100 stabala daje najbolje rezultate. Recall 96.02% — propušta samo\n"
    "  ~4% phishing stranica. F1 od 0.9666 je odlično za sigurnosni sistem.\n"
    "  Zaključak: Random Forest je optimalan izbor za detekciju phishing napada."
)

# ─── 5. STRUKTURA PROJEKTA ────────────────────────────────────────────────────
naslov("5. Struktura projekta", 2)
paragraf(
    "phishing_ml_project/\n"
    "├── phishing_detection.py       ← glavni Python kod (61 linija)\n"
    "├── requirements.txt            ← lista biblioteka potrebnih za pokretanje\n"
    "├── data/\n"
    "│   └── phishing_dataset.arff  ← UCI Phishing Websites Dataset (~11.000 stranica)\n"
    "└── results/\n"
    "    ├── metrics_comparison.png  ← grafički prikaz usporedbe modela\n"
    "    └── model_performance.csv  ← tabela rezultata u CSV formatu"
)

# ─── 6. KAKO POKRENUTI ─────────────────────────────────────────────────────────
naslov("6. Kako pokrenuti kod", 2)
paragraf(
    "Preduvjeti — instalirati biblioteke jednom:\n"
    "    pip install -r requirements.txt\n\n"
    "Pokretanje:\n"
    "    python phishing_detection.py\n\n"
    "Nakon pokretanja:\n"
    "  1. U terminalu se pojavljuje tabela s rezultatima sva tri modela\n"
    "  2. Otvara se prozor s grafom usporedbe metrika\n"
    "  3. Graf se automatski snima u results/metrics_comparison.png"
)

# ─── SNIMANJE ─────────────────────────────────────────────────────────────────
doc.save("objasnjenje_koda.docx")
print("Fajl 'objasnjenje_koda.docx' uspješno kreiran!")
