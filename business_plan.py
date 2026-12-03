# -*- coding: utf-8 -*-
"""Fase 2 - Analisi del Business Plan secondo la metodologia BPOL (ISMEA/ABI).

Gli schemi e gli indicatori replicano i quadri di sintesi del BPOL documentati in
docs/bpol/struttura_bpol.md (Manuale BPOL-PSR 1.4 e "Il business plan nella
pianificazione d'impresa" del gruppo di lavoro BPOL ISMEA):

- conto economico a valore aggiunto in forma scalare;
- stato patrimoniale a sezioni contrapposte con quadratura fonti-impieghi;
- rendiconto finanziario (cash flow) per aree di gestione;
- indicatori economico-finanziari con valori medi di capitale;
- valutazione tipo "Migliora/Non migliora" rispetto a soglie configurabili.
"""

SCHEMA_CE = {
    "Produzione lorda vendibile": [
        ("ricavi_vendite", "Ricavi netti da vendita", +1),
        ("rimanenze_finali", "Rimanenze finali", +1),
        ("rimanenze_iniziali", "Rimanenze iniziali", -1),
        ("altri_ricavi", "Altri ricavi e proventi (premi sulla produzione)", +1),
    ],
    "Valore aggiunto": [
        ("costi_materie_prime", "Costi delle materie prime", -1),
        ("altri_costi_operativi", "Altri costi operativi", -1),
        ("spese_generali", "Spese generali", -1),
    ],
    "Margine operativo lordo": [
        ("salari_stipendi", "Salari e stipendi", -1),
        ("oneri_sociali", "Oneri sociali", -1),
        ("accantonamento_tfr", "Accantonamento TFR", -1),
    ],
    "Reddito operativo": [
        ("ammortamenti", "Ammortamenti ed accantonamenti", -1),
    ],
    "Risultato lordo": [
        ("ricavi_non_caratteristici", "Ricavi non caratteristici", +1),
        ("costi_non_caratteristici", "Costi non caratteristici", -1),
        ("interessi_attivi", "Interessi attivi", +1),
        ("interessi_passivi", "Interessi passivi", -1),
        ("proventi_straordinari", "Proventi straordinari", +1),
        ("oneri_straordinari", "Oneri straordinari", -1),
    ],
    "Reddito netto": [
        ("imposte", "Imposte", -1),
    ],
}

ORDINE_SUBTOTALI = list(SCHEMA_CE.keys())

CATEGORIE_IMPIEGHI = [
    ("terreni", "Terreni", "capitale_fisso"),
    ("impianti_fabbricati", "Impianti e fabbricati", "capitale_fisso"),
    ("piantagioni", "Piantagioni", "capitale_fisso"),
    ("macchine_attrezzature", "Macchine e attrezzature", "capitale_fisso"),
    ("immobilizzazioni_immateriali", "Immobilizzazioni immateriali", "capitale_fisso"),
    ("immobilizzazioni_finanziarie", "Immobilizzazioni finanziarie", "capitale_fisso"),
    ("rimanenze_finali", "Rimanenze finali", "capitale_circolante"),
    ("crediti_clienti", "Crediti v/clienti", "capitale_circolante"),
    ("altri_crediti", "Altri crediti", "capitale_circolante"),
    ("liquidita_differite", "Liquidita' differite", "capitale_circolante"),
    ("banca", "Banca c/c", "disponibilita_liquide"),
    ("cassa", "Cassa", "disponibilita_liquide"),
]

CATEGORIE_FONTI = [
    ("debiti_brevi_fornitori", "Debiti v/fornitori", "passivita_correnti"),
    ("altri_debiti_brevi", "Altri debiti a breve termine", "passivita_correnti"),
    ("debiti_medi_lunghi", "Debiti a medio e lungo termine", "passivita_consolidate"),
    ("mutui", "Mutui", "passivita_consolidate"),
    ("fondo_tfr", "Fondo TFR", "passivita_consolidate"),
    ("capitale", "Capitale", "mezzi_propri"),
    ("riserve", "Riserve", "mezzi_propri"),
    ("utile_esercizio", "Utile di esercizio", "mezzi_propri"),
]

AREE_CASH_FLOW = {
    "operativa": ("Gestione operativa", [
        ("risultato_economico", "Risultato economico", +1),
        ("variazione_crediti", "Incassi crediti / variazione crediti", +1),
        ("variazione_debiti_commerciali", "Pagamenti debiti / variazione debiti commerciali", +1),
        ("variazione_rimanenze", "Variazione rimanenze", +1),
    ]),
    "patrimoniale": ("Gestione patrimoniale", [
        ("investimenti", "Investimenti", -1),
        ("disinvestimenti", "Disinvestimenti", +1),
        ("aiuti_pubblici", "Aiuti pubblici sugli investimenti", +1),
        ("prelievo_utile", "Prelievo utile", -1),
        ("versamenti_capitale", "Versamenti di nuovo capitale", +1),
    ]),
    "finanziaria": ("Gestione finanziaria", [
        ("nuovi_finanziamenti", "Nuovi finanziamenti", +1),
        ("rimborsi_capitale", "Rimborso capitale di debito", -1),
        ("interessi", "Interessi passivi", -1),
    ]),
}

SOGLIE_DEFAULT = {
    "dscr": 1.10,
    "liquidita_corrente": 1.00,
    "margine_strutturale": 0.0,
    "indebitamento": 3.0,
    "roe": 0.0,
    "mol_plv": 15.0,
}


def _num(valore):
    return float(valore or 0)


def calcola_conto_economico(contabilita):
    """Calcola lo schema di conto economico a valore aggiunto (forma scalare)."""
    subtotale_precedente = 0.0
    subtotali = {}
    for nome_subtotale, voci in SCHEMA_CE.items():
        valore_subtotale = sum(_num(contabilita.get(chiave)) * segno for chiave, _, segno in voci)
        subtotali[nome_subtotale] = round(subtotale_precedente + valore_subtotale, 2)
        subtotale_precedente = subtotali[nome_subtotale]
    return {"subtotali": subtotali}


def _somma_categorie(categorie, dati):
    classi = {}
    for chiave, etichetta, classe in categorie:
        classi.setdefault(classe, {"voci": [], "totale": 0.0})
        valore = _num(dati.get(chiave))
        classi[classe]["voci"].append((etichetta, valore))
        classi[classe]["totale"] += valore
    return classi


def calcola_stato_patrimoniale(impieghi, fonti, tolleranza=1.0):
    """Riclassifica lo stato patrimoniale a sezioni contrapposte e verifica la quadratura."""
    tot_impieghi_note = sum(_num(v) for v in impieghi.values())
    tot_fonti_note = sum(_num(v) for v in fonti.values())
    classi_impieghi = _somma_categorie(CATEGORIE_IMPIEGHI, impieghi)
    classi_fonti = _somma_categorie(CATEGORIE_FONTI, fonti)

    capitale_fisso = classi_impieghi.get("capitale_fisso", {}).get("totale", 0.0)
    capitale_circolante = classi_impieghi.get("capitale_circolante", {}).get("totale", 0.0)
    disponibilita_liquide = classi_impieghi.get("disponibilita_liquide", {}).get("totale", 0.0)
    passivita_correnti = classi_fonti.get("passivita_correnti", {}).get("totale", 0.0)
    passivita_consolidate = classi_fonti.get("passivita_consolidate", {}).get("totale", 0.0)
    mezzi_propri = classi_fonti.get("mezzi_propri", {}).get("totale", 0.0)
    totale_impieghi = capitale_fisso + capitale_circolante + disponibilita_liquide
    totale_fonti = passivita_correnti + passivita_consolidate + mezzi_propri

    return {
        "classi_impieghi": classi_impieghi,
        "classi_fonti": classi_fonti,
        "capitale_fisso": capitale_fisso,
        "capitale_circolante": capitale_circolante,
        "disponibilita_liquide": disponibilita_liquide,
        "passivita_correnti": passivita_correnti,
        "passivita_consolidate": passivita_consolidate,
        "mezzi_propri": mezzi_propri,
        "totale_impieghi": totale_impieghi,
        "totale_fonti": totale_fonti,
        "margine_strutturale": round(mezzi_propri + passivita_consolidate - capitale_fisso, 2),
        "quadratura": {
            "totale_impieghi": round(totale_impieghi, 2),
            "totale_fonti": round(totale_fonti, 2),
            "squadro": round(totale_fonti - totale_impieghi, 2),
            "quadrata": abs(totale_fonti - totale_impieghi) <= tolleranza,
        },
    }


def calcola_cash_flow(flussi):
    """Calcola il rendiconto finanziario per aree (operativa, patrimoniale, finanziaria)."""
    aree = {}
    totale = 0.0
    for chiave_area, (etichetta_area, voci) in AREE_CASH_FLOW.items():
        valore_area = 0.0
        righe = []
        for chiave, etichetta, segno in voci:
            valore = _num(flussi.get(chiave)) * segno
            righe.append((etichetta, valore))
            valore_area += valore
        aree[chiave_area] = {"etichetta": etichetta_area, "righe": righe, "totale": round(valore_area, 2)}
        totale += valore_area
    return {"aree": aree, "cash_flow_complessivo": round(totale, 2)}


def calcola_indici(ce, sp, contabilita, cash_flow=None, ce_precedente=None, sp_precedente=None,
                   servizio_debito=None):
    """Calcola gli indicatori economico-finanziari BPOL.

    ce/sp: output di calcola_conto_economico e calcola_stato_patrimoniale.
    contabilita: dati di conto economico dell'anno (per ammortamenti e interessi).
    ce_precedente/sp_precedente: esercizio precedente per i valori medi di capitale.
    servizio_debito: {"quota_capitale", "interessi"} dell'anno (per il DSCR).
    """
    sub = ce["subtotali"]
    plv = sub["Produzione lorda vendibile"]
    va = sub["Valore aggiunto"]
    mol = sub["Margine operativo lordo"]
    ro = sub["Reddito operativo"]
    rn = sub["Reddito netto"]
    ammortamenti = _num(contabilita.get("ammortamenti"))
    interessi_passivi = _num(contabilita.get("interessi_passivi"))

    mezzi_propri_medio = sp["mezzi_propri"]
    capitale_investito_medio = sp["capitale_fisso"] + sp["capitale_circolante"] + sp["disponibilita_liquide"]
    if sp_precedente is not None:
        mezzi_propri_medio = (sp["mezzi_propri"] + sp_precedente["mezzi_propri"]) / 2
        capitale_investito_medio = (
            (sp["capitale_fisso"] + sp["capitale_circolante"] + sp["disponibilita_liquide"])
            + (sp_precedente["capitale_fisso"] + sp_precedente["capitale_circolante"] + sp_precedente["disponibilita_liquide"])
        ) / 2

    debiti_totali = sp["passivita_correnti"] + sp["passivita_consolidate"]
    cash_flow_operativo = cash_flow["aree"]["operativa"]["totale"] if cash_flow else None

    indici = {
        "PLV": plv,
        "Valore aggiunto": va,
        "MOL": mol,
        "Reddito operativo": ro,
        "Reddito netto": rn,
        "ROE %": _pct(rn, mezzi_propri_medio),
        "ROI %": _pct(ro, capitale_investito_medio),
        "VA/PLV %": _pct(va, plv),
        "MOL/PLV %": _pct(mol, plv),
        "Autofinanziamento": round(rn + ammortamenti, 2),
        "Incidenza costi finanziari %": _pct(interessi_passivi, plv),
        "Indice di indebitamento": _ratio(debiti_totali, sp["mezzi_propri"]),
        "Margine strutturale": sp["margine_strutturale"],
        "Liquidita' corrente": _ratio(sp["capitale_circolante"] + sp["disponibilita_liquide"], sp["passivita_correnti"]),
        "Cash flow operativo": cash_flow_operativo,
        "Cash flow complessivo": cash_flow["cash_flow_complessivo"] if cash_flow else None,
    }
    if servizio_debito is not None:
        servizio = _num(servizio_debito.get("quota_capitale")) + _num(servizio_debito.get("interessi"))
        indici["Servizio del debito"] = round(servizio, 2)
        indici["DSCR"] = _ratio(cash_flow["cash_flow_complessivo"], servizio) if cash_flow else None
    return indici


def _pct(num, den):
    if not den:
        return None
    return round(num / den * 100, 2)


def _ratio(num, den):
    if not den:
        return None
    return round(num / den, 3)


def valuta_indici(indici, soglie=None):
    """Confronta gli indici con le soglie (output tipo 'Migliora/Non migliora' del BPOL)."""
    soglie = {**SOGLIE_DEFAULT, **(soglie or {})}
    regole = [
        ("ROE %", ">=", soglie["roe"], "Redditivita' dei mezzi propri"),
        ("MOL/PLV %", ">=", soglie["mol_plv"], "Efficienza della gestione caratteristica"),
        ("DSCR", ">=", soglie["dscr"], "Copertura del servizio del debito"),
        ("Liquidita' corrente", ">=", soglie["liquidita_corrente"], "Solidita' a breve termine"),
        ("Margine strutturale", ">=", soglie["margine_strutturale"], "Equilibrio strutturale fonti-impieghi"),
        ("Indice di indebitamento", "<=", soglie["indebitamento"], "Levaggio finanziario"),
    ]
    valutazioni = []
    for indice, operatore, soglia, descrizione in regole:
        valore = indici.get(indice)
        if valore is None:
            esito = "N/D"
        else:
            esito = "Migliora" if ((valore >= soglia) if operatore == ">=" else (valore <= soglia)) else "Non migliora"
        valutazioni.append({"indice": indice, "descrizione": descrizione, "valore": valore,
                            "soglia": soglia, "esito": esito})
    return valutazioni


def analizza_business_plan(piano, soglie=None):
    """Analizza un business plan pluriennale secondo gli schemi BPOL.

    piano: dizionario {"anni": [...]} in cui ogni anno contiene:
      - "contabilita": dati di conto economico (chiavi di SCHEMA_CE)
      - "impieghi" / "fonti": voci di stato patrimoniale (CATEGORIE_IMPIEGHI/FONTI)
      - "cash_flow": flussi per aree (AREE_CASH_FLOW)
      - "servizio_debito": {"quota_capitale", "interessi"}
    Restituisce prospetti, indici e valutazioni per ciascun anno.
    """
    risultati = []
    ce_prev = sp_prev = None
    for anno in piano.get("anni", []):
        contabilita = anno.get("contabilita", {}) or {}
        ce = calcola_conto_economico(contabilita)
        sp = calcola_stato_patrimoniale(anno.get("impieghi", {}) or {}, anno.get("fonti", {}) or {})
        cf = calcola_cash_flow(anno.get("cash_flow", {}) or {})
        indici = calcola_indici(ce, sp, contabilita, cf, ce_prev, sp_prev, anno.get("servizio_debito"))
        risultati.append({
            "anno": anno.get("etichetta", f"Anno {len(risultati) + 1}"),
            "conto_economico": ce,
            "stato_patrimoniale": sp,
            "cash_flow": cf,
            "indici": indici,
            "valutazioni": valuta_indici(indici, soglie),
        })
        ce_prev, sp_prev = ce, sp
    return risultati
