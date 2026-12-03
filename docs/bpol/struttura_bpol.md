# Struttura BPOL per la Fase 2 — Analisi del Business Plan

Fonti pubbliche ISMEA/Rete PAC scaricate in questa cartella:

- `Manuale-BPOL-PSR-1.4.pdf` — Manuale ufficiale del servizio BPOL-RRN (guida analitica
  alle maschere, versioni 2018, ISMEA/Rete Rurale Nazionale)
  (https://assistenzabpol.ismea.it/wp-content/uploads/2018/05/Manuale-BPOL-PSR-1.4.pdf)
- `Business-plan-nella-pianificazione-d-impresa-ISMEA.pdf` — "Il business plan nella
  pianificazione d'impresa", Gruppo di lavoro sul BPOL ISMEA (schemi dei quadri)
  (via psr.regione.puglia.it)

I file `.txt` sono l'estrazione testuale dei PDF (pdfplumber) per consultazione rapida.

## 1. Architettura del BPOL (dal manuale)

Il business plan BPOL si compone di **relazione descrittiva** + **parte quantitativa**.
La parte quantitativa è alimentata da quattro aree di input (maschere):

| Area | Contenuto |
| --- | --- |
| Consistenze aziendali | Dati catastali, utilizzo SAU, CE/SP consuntivi, debiti finanziari in essere |
| Progetto previsto | Piano degli investimenti, agevolazione, piano di copertura, performance (obiettivi del bando) |
| Gestione caratteristica | Ricavi (produzioni vegetali, zootecniche, attività connesse), costi per materie prime, altri costi, crediti/debiti commerciali, manodopera |
| Gestione extra-caratteristica | Oneri e proventi non caratteristici, gestione fiscale, bilanciamento fonti-impieghi |

Gli output (scheda Risultati) sono: conto economico riclassificato, stato patrimoniale
riclassificato, cash flow annuale, indicatori economico-finanziari e rendimento globale
(confronto con gli obiettivi di performance del bando).

## 2. Quadro — Conto economico a valore aggiunto (schema scalare)

```
+ Ricavi netti da vendita
+ Rimanenze finali
- Rimanenze iniziali
+ Altri ricavi e proventi (premi sulla produzione)
= Produzione lorda vendibile (PLV)
- Costi delle materie prime
- Altri costi operativi
- Spese generali
= Valore aggiunto
- Salari e stipendi
- Oneri sociali
- Accantonamento TFR
= Margine operativo lordo (MOL)
- Ammortamenti ed accantonamenti
= Reddito operativo (RO)
+ Ricavi non caratteristici
- Costi non caratteristici
+ Interessi attivi
- Interessi passivi
+ Proventi straordinari
- Oneri straordinari
= Risultato lordo
- Imposte
= Reddito netto
```

## 3. Quadro — Stato patrimoniale a sezioni contrapposte

| IMPIEGHI (liquidità crescente) | FONTI (esigibilità decrescente) |
| --- | --- |
| Terreni | Debiti a breve termine (fornitori, altri) |
| Impianti e fabbricati | Debiti a medio/lungo termine (mutui) |
| Piantagioni | Fondo TFR |
| Macchine e attrezzature | Capitale proprio (capitale, riserve, utile di esercizio) |
| Immobilizzazioni immateriali e finanziarie | |
| Rimanenze finali, crediti v/clienti, altri crediti | |
| Liquidità differite, Banca c/c, Cassa | |
| **TOTALE IMPIEGHI** | **TOTALE FONTI** |

Lettura per classi: **capitale fisso** (attivo a bassa liquidità multi-esercizio),
**capitale circolante** (attivo che ruota entro l'esercizio); lato fonti:
**passività correnti**, **passività consolidate** (oltre l'esercizio), **mezzi propri**.

**Quadratura (bilanciamento):** Cassa = Totale fonti − Totale impieghi (al netto delle
liquidità note); Capitale proprio a valori netti contabili al primo anno, poi aumenti
solo per versamenti di nuovo capitale. La variazione di Cassa tra due anni coincide
sempre con il cash flow complessivo dell'anno.

## 4. Quadro — Cash flow annuale

Rendiconto finanziario con flussi distinti per area (dal manuale, Nota 7):

- **Gestione operativa**: risultato economico (MOL), incassi crediti / pagamenti debiti
- **Gestione patrimoniale**: investimenti, disinvestimenti, aiuti pubblici sugli investimenti, prelievo utile, aumenti di capitale
- **Gestione finanziaria**: nuovi finanziamenti, rimborsi capitale, interessi

Il risultato complessivo dell'anno coincide con la variazione delle liquidità immediate
dello stato patrimoniale.

## 5. Indicatori economico-finanziari

Il BPOL espone i "principali indici di redditività, finanziari ed economici", calcolati
al 31/12 di ciascun anno con valori medi di capitale (anno corrente e precedente).
Set implementato in `business_plan.py` (metodologia BPOL/ABI):

| Indice | Formula | Lettura |
| --- | --- | --- |
| ROE | Reddito netto / Capitale proprio medio | Redditività dei mezzi propri |
| ROI | Reddito operativo / Capitale investito medio (fisso + circolante) | Redditività dell'investimento |
| VA/PLV | Valore aggiunto / Produzione lorda vendibile | Incidenza del valore aggiunto |
| MOL/PLV | Margine operativo lordo / PLV | Efficienza della gestione caratteristica |
| Autofinanziamento | Reddito netto + Ammortamenti | Risorse generate |
| Incidenza costi finanziari | Interessi passivi / PLV | Peso dell'onere finanziario |
| Indice di indebitamento | Debiti totali / Capitale proprio | Levaggio finanziario |
| Margine strutturale | (Capitale proprio + passività consolidate) − Capitale fisso | Equilibrio strutturale fonti-impieghi |
| Liquidità corrente | Attivo circolante / Passività correnti | Solidità a breve |
| Cash flow operativo | da rendiconto | Generazione di cassa |
| DSCR | Cash flow complessivo / (quota capitale + interessi) | Copertura del servizio del debito (Patti Chiari / "Dare credito all'idea") |

## 6. Rendimento globale

Il BPOL confronta i risultati con gli obiettivi di performance/condizioni di
ammissibilità del bando (output "Migliora/Non migliora"). Nell'app questo confronto è
parametrizzato con soglie configurabili in `business_plan.py` (SOGLIE_DEFAULT).
