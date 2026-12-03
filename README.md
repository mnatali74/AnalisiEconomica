# AnalisiEconomica - Scheda di Rilevazione Dati e Analisi Business Plan

Applicazione in due fasi:

- **Fase 1 - Scheda di Rilevazione Dati**: genera la scheda del progetto di consulenza
  finanziaria *"Dare credito all'idea"*, integrando il **Rapporto Tecnico Check Up 2A.11.1**.
- **Fase 2a - Acquisizione scheda compilata**: acquisisce la scheda compilata e scansionata
  (PDF o immagine), ne verifica la completezza secondo la checklist di consegna e genera il
  **business plan precompilato** (JSON) con i dati utilizzabili.
- **Fase 2 - Analisi Business Plan**: analizza il business plan secondo la metodologia
  **BPOL (Business Plan On Line ISMEA/ABI)**, di cui replica i quadri riclassificati e gli
  indicatori economico-finanziari (vedi [docs/bpol/struttura_bpol.md](docs/bpol/struttura_bpol.md)).

Nota: il BPOL è un applicativo web proprietario ISMEA (non open source); la fase 2 ne
riimplementa autonomamente gli schemi partendo dalla documentazione metodologica pubblica
scaricata in `docs/bpol/`.

L'applicazione carica il **Fascicolo Aziendale** in PDF, estrae i dati con le funzioni
strutturate nel repository [`Consulenza`](https://github.com/mnatali74/Consulenza)
(estrazione anagrafica, composizione zootecnica e piano di coltivazione/particelle
catastali con pdfplumber) e produce una scheda PDF precompilata.

## Fase 2a - Acquisizione della scheda compilata

Il tab "Acquisizione della scheda compilata" carica la scheda compilata e scansionata
(PDF con testo o immagine; per gli scan è necessario Tesseract-OCR con la lingua italiana,
dipendenze opzionali commentate in `requirements.txt`) e produce:

- **verifica della checklist di consegna**: Sezioni A-B verificate, Sezione C completata su
  3 anni, Sezione D con CRIF, Sezione E, check up 2A.11.1 (esito OK / Parziale / Da completare)
- **dati utilizzabili**: anagrafica, superfici e colture, consuntivi 3 anni (ricavi, contributi,
  costi, EBITDA, risultato netto), posizioni debitorie D1, CRIF, importi richiesti e rata
  sostenibile (Sezione E)
- **business plan precompilato** (`BP_Precompilato.json`): scheletro a 3 anni con consuntivi
  riproiettati (crescita configurabile), debiti dalla Sezione D1, investimento dalla Sezione E;
  i campi non ricavabili dalla scheda restano a 0 e segnalati come "da completare"

Uso da codice:

```python
from acquisizione_scheda import analizza_scheda_compilata
from business_plan import analizza_business_plan

report = analizza_scheda_compilata("Scheda_Compilata.pdf")
for voce in report["checklist"]:
    print(voce["voce"], "->", voce["esito"])
risultati = analizza_business_plan(report["bp_precompilato"])
```

## Fase 2 - Analisi Business Plan (BPOL)

Il tab "Analisi Business Plan" carica un business plan in JSON (vedi `modello_bp_demo.json`)
e produce:

- **Conto economico a valore aggiunto** scalare (PLV, VA, MOL, RO, risultato lordo, reddito netto)
- **Stato patrimoniale riclassificato** a sezioni contrapposte con verifica di quadratura
- **Cash flow annuale** per aree (operativa, patrimoniale, finanziaria)
- **Indicatori economico-finanziari**: ROE, ROI, VA/PLV, MOL/PLV, autofinanziamento,
  indebitamento, margine strutturale, liquidità corrente, DSCR
- **Valutazione"Migliora/Non migliora"** rispetto a soglie configurabili (`business_plan.SOGLIE_DEFAULT`)

Uso da codice:

```python
import json
from business_plan import analizza_business_plan

piano = json.load(open("modello_bp_demo.json"))
risultati = analizza_business_plan(piano)
print(risultati[0]["indici"])
```

La struttura completa dei quadri e degli indici BPOL è documentata in
[docs/bpol/struttura_bpol.md](docs/bpol/struttura_bpol.md), con i documenti
fonte ISMEA/Rete PAC in `docs/bpol/`.

## Struttura della scheda generata

| Sezione | Contenuto | Sorgente |
| --- | --- | --- |
| Testata | Azienda, CUAA, n. visita, data/ora, consulente, fonti di rilevazione | Scheda + Check Up |
| A - Dati anagrafici e inquadramento | Denominazione, P.IVA, CUAA, sede, comune, ecc. | **Precompilata dal Fascicolo AGEA** + campi da verificare |
| B - Struttura fondiaria e produttiva | Superfici, composizione colture, patrimonio zootecnico, affitti | **Precompilata dal Fascicolo** + rilevamento |
| C - Dati economico-finanziari | Ricavi/PLV, contributi, costi, EBITDA su 3 anni | Rilevamento (dichiarazioni/contabilità) |
| D - Situazione debitoria | Mutui, affidamenti, Centrale Rischi | Rilevamento (contratti/banche/CRIF) |
| E - Operazione richiesta | Importo, destinazione, garanzie, rata sostenibile | Azienda |
| F - Visita aziendale | Raccolta informazioni preliminari (fascicolo/BDN), esplorazione, quadri del BS | Check Up 2A.11.1 (punti 1-7) |
| G - Indici del BS | Indici tecnici, patrimoniali, economici, redditività con confronto al gruppo di riferimento | Check Up 2A.11.1 (punto 8) |
| H - Criticità e opportunità | Analisi con numerazione progressiva | Check Up 2A.11.1 (punto 9) |
| I - Validazione e firme | Titolare, consulente, checklist di consegna | Scheda |

## Installazione

```bash
pip install -r requirements.txt
```

## Avvio

```bash
python app.py
```

Si apre l'interfaccia Gradio: caricare il Fascicolo Aziendale in PDF, inserire
facoltativamente i dati della visita (numero, data, ore, consulente) e generare la scheda.

## Uso come libreria

```python
from estrazione_fascicolo import estrai_dati_fascicolo
from scheda_rilevazione import genera_scheda

dati = estrai_dati_fascicolo("fascicolo_aziendale.pdf")
genera_scheda(dati, out_path="Scheda_Rilevazione_Dati.pdf",
              n_visita="1", nome_consulente="Mario Rossi")
```

`estrai_dati_fascicolo()` restituisce un dizionario con `anagrafica`, `zootecnia`,
`particelle`, `riepilogo_utilizzi`, `riepilogo_comuni`, `superficie_totale_ha` e `totale_capi`.
