# AnalisiEconomica - Scheda di Rilevazione Dati

Applicazione che genera la **Scheda di Rilevazione Dati** del progetto di consulenza
finanziaria *"Dare credito all'idea"*, integrando il **Rapporto Tecnico Check Up 2A.11.1**.

L'applicazione carica il **Fascicolo Aziendale** in PDF, estrae i dati con le funzioni
strutturate nel repository [`Consulenza`](https://github.com/mnatali74/Consulenza)
(estrazione anagrafica, composizione zootecnica e piano di coltivazione/particelle
catastali con pdfplumber) e produce una scheda PDF precompilata.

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
