# -*- coding: utf-8 -*-
"""Acquisizione della Scheda di Rilevazione Dati compilata e scansionata.

La scheda compilata e' la base per la precompilazione del business plan
(fase 2, metodologia BPOL). Questo modulo:

- acquisisce la scheda in PDF (testo o scansionato via OCR se disponibile)
- verifica la completezza secondo la checklist di consegna della scheda
  (Sezioni A-B verificate, Sezione C su 3 anni, Sezione D con CRIF,
  Sezione E, check up 2A.11.1);
- individua i dati utilizzabili per il business plan (consuntivi,
  debitoria, operazione richiesta, consistenze);
- genera uno scheletro di business plan precompilato compatibile con
  business_plan.analizza_business_plan().
"""

import os
import re

import pdfplumber

SOGLIA_TESTO_PAGINA = 40
CRESCE_RICAVI_DEFAULT = 0.03
QUOTA_COSTI_MATERIALI = 0.55
QUOTA_ALTRI_COSTI = 0.15
QUOTA_SPESE_GENERALI = 0.05


class SchedaNonLeggibileError(Exception):
    """La scheda non e' leggibile (scansionata senza OCR disponibile)."""


def _ocr_disponibile():
    try:
        import pytesseract  # noqa: F401
        from PIL import Image  # noqa: F401
        return True
    except ImportError:
        return False


def estrai_testo_scheda(file_path):
    """Estrae il testo della scheda: layer di testo se presente, altrimenti OCR."""
    if file_path is None:
        raise SchedaNonLeggibileError("Nessun documento fornito.")

    estensione = os.path.splitext(file_path)[1].lower()
    if estensione in (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff"):
        return _ocr_immagine(file_path)

    testo_pagine = []
    with pdfplumber.open(file_path) as pdf:
        for pagina in pdf.pages:
            testo_pagine.append(pagina.extract_text() or "")
    testo = "\n".join(testo_pagine)

    if len(testo.strip()) < SOGLIA_TESTO_PAGINA * max(len(testo_pagine), 1):
        if not _ocr_disponibile():
            raise SchedaNonLeggibileError(
                "La scheda risulta scansionata (senza layer di testo). Per l'acquisizione "
                "automatica installare pytesseract e Tesseract-OCR, oppure caricare una "
                "versione con testo selezionabile."
            )
        testo = _ocr_pdf(file_path)
    return testo


def _ocr_pdf(file_path):
    try:
        from pdf2image import convert_from_path
        import pytesseract
    except ImportError:
        raise SchedaNonLeggibileError(
            "OCR non disponibile: installare pdf2image, pytesseract e Tesseract-OCR."
        )
    pagine = convert_from_path(file_path, dpi=300)
    return "\n".join(pytesseract.image_to_string(p, lang="ita") for p in pagine)


def _ocr_immagine(file_path):
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        raise SchedaNonLeggibileError(
            "OCR non disponibile: installare pytesseract, Pillow e Tesseract-OCR."
        )
    from PIL import Image

    return pytesseract.image_to_string(Image.open(file_path), lang="ita")


# ==============================================================================
# PARSING DEI DATI
# ==============================================================================

_RE_NUMERO = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?")


def _numero(token):
    valore = token.strip()
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", valore):
        valore = valore.replace(".", "").replace(",", ".")
    else:
        valore = valore.replace(",", ".")
    try:
        return float(valore)
    except ValueError:
        return None


def _numeri(riga):
    risultati = []
    for m in _RE_NUMERO.finditer(riga):
        valore = _numero(m.group(0))
        if valore is not None:
            risultati.append(valore)
    return risultati


def _sezione(testo, nome):
    match = re.search(rf"SEZIONE {nome}\b(.*?)(?=SEZIONE [A-Z]\b|\Z)", testo, re.DOTALL | re.IGNORECASE)
    return match.group(1) if match else ""


def _valore_campo(testo, etichetta, default=None):
    match = re.search(rf"{re.escape(etichetta)}\s*:?\s*(.+)", testo, re.IGNORECASE)
    if not match:
        return default
    valore = match.group(1).split("|")[0].strip().rstrip(".")
    return valore if valore and valore not in ("________", "_") else default


def _has_barrato(testo):
    return len(re.findall(r"\[\s*[Xx]\s*\]", testo)) > 0


def estrai_anagrafica_scheda(testo):
    sezione_a = _sezione(testo, "A")
    return {
        "denominazione": _valore_campo(testo, "Azienda"),
        "cuaa": _valore_campo(testo, "CUAA"),
        "partita_iva": _valore_campo(sezione_a, "Partita IVA"),
        "comune": _valore_campo(sezione_a, "Comune"),
        "consulente": _valore_campo(testo, "Consulente"),
        "data_rilevazione": _valore_campo(testo, "Data rilevazione"),
    }


def estrai_sezione_b(testo):
    sezione_b = _sezione(testo, "B")
    superficie = None
    match_sup = re.search(r"Superficie riscontrata AGEA\s*:?\s*([\d.,]+)", sezione_b, re.IGNORECASE)
    if match_sup:
        superficie = _numero(match_sup.group(1))
    colture = []
    zona_colture = re.search(r"B1(.*?)(?:B2\b|\Z)", sezione_b, re.DOTALL | re.IGNORECASE)
    if zona_colture:
        for riga in zona_colture.group(1).split("\n"):
            numeri = _numeri(riga)
            nome = riga.split("  ")[0].strip()
            if numeri and not nome.lower().startswith("coltura"):
                colture.append({"voce": nome, "superficie_ha": numeri[0]})
    zootecnia = []
    zona_zoo = re.search(r"B2(.*?)(?:B3\b|\Z)", sezione_b, re.DOTALL | re.IGNORECASE)
    if zona_zoo:
        for riga in zona_zoo.group(1).split("\n"):
            specie = re.search(r"\b(OVINI|BOVINI|CAPRINI|SUINI|AVICOLI|EQUINI|BUFALINI|APICOLTURA)\b", riga, re.IGNORECASE)
            if specie:
                numeri = _numeri(riga)
                zootecnia.append({"specie": specie.group(1).upper(), "valori": numeri})
    affitti = len(re.findall(r"canone", sezione_b, re.IGNORECASE))
    return {
        "superficie_totale_ha": superficie,
        "colture": colture,
        "zootecnia": zootecnia,
        "registro_affitti_presente": affitti > 0,
    }


def estrai_sezione_c(testo):
    sezione_c = _sezione(testo, "C")
    voci = {}
    mapping = [
        ("ricavi", r"Ricavi\s*/\s*PLV dichiarata"),
        ("contributi_pac", r"Contributi PAC"),
        ("costi_totali", r"Costi totali"),
        ("ebitda", r"EBITDA"),
        ("risultato_netto", r"Risultato netto"),
    ]
    for chiave, pattern in mapping:
        match = re.search(pattern + r"\s*(\(EUR\))?\s*((?:[\d.,]+\s*){1,6})", sezione_c, re.IGNORECASE)
        if match:
            voci[chiave] = _numeri(match.group(2))
    return voci


def estrai_sezione_d(testo):
    sezione_d = _sezione(testo, "D")
    zona_mutui = re.search(r"D1(.*?)(?:D2\b|\Z)", sezione_d, re.DOTALL | re.IGNORECASE)
    mutui = []
    if zona_mutui:
        for riga in zona_mutui.group(1).split("\n"):
            if re.match(r"^\s*Banca\b", riga, re.IGNORECASE) or "Documenti" in riga:
                continue
            numeri = _numeri(riga)
            if len(numeri) >= 2:
                mutui.append({"riga": riga.strip()[:120], "importi": numeri})
    match_crif = re.search(r"Estratto CRIF\s*\(data\)\s*:?\s*(.+)", sezione_d, re.IGNORECASE)
    crif_data = match_crif.group(1).split("|")[0].strip() if match_crif else None
    zona_d3 = re.search(r"D3(.*?)$", sezione_d, re.DOTALL | re.IGNORECASE)
    crif_compilato = bool(crif_data and not crif_data.startswith("_"))
    return {
        "mutui": mutui,
        "crif_data": crif_data,
        "crif_compilato": crif_compilato,
        "sezione_d3_presente": bool(zona_d3),
    }


def estrai_sezione_e(testo):
    sezione_e = _sezione(testo, "E")
    importo_richiesto = None
    match = re.search(r"Importo richiesto\s*\(EUR\)\s*([\d.,]+)", sezione_e, re.IGNORECASE)
    if match:
        importo_richiesto = _numero(match.group(1))
    investimento = None
    match_inv = re.search(r"Investimento previsto\s*\(EUR\)[^\d]*([\d.,]+)", sezione_e, re.IGNORECASE)
    if match_inv:
        investimento = _numero(match_inv.group(1))
    rata_sostenibile = None
    match_rata = re.search(r"rata sostenibile dichiarata\s*\(EUR/mese\)\s*([\d.,]+)", sezione_e, re.IGNORECASE)
    if match_rata:
        rata_sostenibile = _numero(match_rata.group(1))
    return {
        "importo_richiesto": importo_richiesto,
        "investimento_previsto": investimento,
        "rata_sostenibile_mensile": rata_sostenibile,
    }


def estrai_checkup(testo):
    sezione_f = _sezione(testo, "F")
    sezione_g = _sezione(testo, "G")
    return {
        "checkup_compilato": _has_barrato(sezione_f) or _has_barrato(sezione_g),
        "indici_valorizzati": len(_numeri(sezione_g)) > 0,
    }


# ==============================================================================
# CHECKLIST DI CONSEGNA
# ==============================================================================

def valuta_checklist(testo, anagrafica, sezione_b, sezione_c, sezione_d, sezione_e, checkup):
    anni_c = max((len(v) for v in sezione_c.values()), default=0)
    ricavi_ok = len(sezione_c.get("ricavi", [])) >= 3
    costi_ok = len(sezione_c.get("costi_totali", [])) >= 3
    ebitda_ok = len(sezione_c.get("ebitda", [])) >= 3

    return [
        {
            "voce": "Sezioni A-B verificate",
            "esito": "OK" if (anagrafica.get("cuaa") and sezione_b.get("superficie_totale_ha")) else "Da completare",
            "dettaglio": f"CUAA: {'presente' if anagrafica.get('cuaa') else 'assente'}; "
                         f"superficie riscontrata: {sezione_b.get('superficie_totale_ha') or 'assente'}",
        },
        {
            "voce": "Sezione C completata (3 anni)",
            "esito": "OK" if (ricavi_ok and costi_ok and ebitda_ok) else ("Parziale" if anni_c else "Da completare"),
            "dettaglio": f"Ricavi: {len(sezione_c.get('ricavi', []))}/3 anni; "
                         f"costi: {len(sezione_c.get('costi_totali', []))}/3; EBITDA: {len(sezione_c.get('ebitda', []))}/3",
        },
        {
            "voce": "Sezione D completata (CRIF + contratti)",
            "esito": "OK" if (sezione_d["mutui"] and sezione_d["crif_compilato"]) else ("Parziale" if (sezione_d["mutui"] or sezione_d["crif_compilato"]) else "Da completare"),
            "dettaglio": f"posizioni D1: {len(sezione_d['mutui'])}; CRIF: {'compilato' if sezione_d['crif_compilato'] else 'da acquisire'}",
        },
        {
            "voce": "Sezione E compilata",
            "esito": "OK" if sezione_e.get("importo_richiesto") else "Da completare",
            "dettaglio": f"importo richiesto: {sezione_e.get('importo_richiesto') or 'assente'} EUR",
        },
        {
            "voce": "Check up 2A.11.1 compilato",
            "esito": "OK" if checkup["checkup_compilato"] else "Da completare",
            "dettaglio": "barrature presenti" if checkup["checkup_compilato"] else "nessuna barratura rilevata",
        },
        {
            "voce": "Scheda scansionata/caricata",
            "esito": "OK",
            "dettaglio": "documento acquisito e leggibile",
        },
    ]


# ==============================================================================
# PRECOMPILAZIONE DEL BUSINESS PLAN
# ==============================================================================

def _base_consuntivi(sezione_c):
    """Seleziona l'ultimo anno consuntivo completo (o la media dei dati disponibili)."""
    def ultimo(chiave):
        valori = sezione_c.get(chiave, [])
        return valori[-1] if valori else None

    return {
        "ricavi": ultimo("ricavi"),
        "contributi": ultimo("contributi_pac"),
        "costi": ultimo("costi_totali"),
        "ebitda": ultimo("ebitda"),
        "risultato_netto": ultimo("risultato_netto"),
    }


def precompila_business_plan(anagrafica, sezione_b, sezione_c, sezione_d, sezione_e,
                             n_anni=3, crescita_ricavi=CRESCE_RICAVI_DEFAULT):
    """Genera lo scheletro di business plan precompilato dalla scheda.

    I campi non ricavabili dalla scheda restano a 0 e vanno completati in fase 2;
    la quadratura dello stato patrimoniale e' ottenuta imputando il residuo ai mezzi
    propri (logica di bilanciamento BPOL).
    """
    base = _base_consuntivi(sezione_c)
    ricavi_base = base["ricavi"] or 0.0
    contributi = base["contributi"] or 0.0
    costi_base = base["costi"] or 0.0
    debito_mutui = sum(m["importi"][1] for m in sezione_d["mutui"] if len(m["importi"]) >= 2)
    debito_affidamenti = 0.0
    investimento = sezione_e.get("investimento_previsto") or sezione_e.get("importo_richiesto") or 0.0

    anni = []
    for n in range(n_anni):
        ricavi = round(ricavi_base * (1 + crescita_ricavi) ** n, 2)
        contabilita = {
            "ricavi_vendite": ricavi,
            "altri_ricavi": contributi,
            "costi_materie_prime": round(costi_base * QUOTA_COSTI_MATERIALI, 2),
            "altri_costi_operativi": round(costi_base * QUOTA_ALTRI_COSTI, 2),
            "spese_generali": round(costi_base * QUOTA_SPESE_GENERALI, 2),
        }
        impieghi = {
            "rimanenze_finali": 0.0,
            "crediti_clienti": 0.0,
            "banca": 0.0,
            "cassa": 0.0,
        }
        fonti = {
            "mutui": debito_mutui,
            "debiti_brevi_fornitori": debito_affidamenti,
        }
        anni.append({
            "etichetta": f"Anno {n + 1}",
            "contabilita": contabilita,
            "impieghi": impieghi,
            "fonti": fonti,
            "cash_flow": {
                "investimenti": round(investimento / n_anni, 2) if investimento else 0.0,
            },
            "servizio_debito": {"quota_capitale": 0.0, "interessi": 0.0},
            "_da_completare": [
                "rimanenze, crediti e liquidità (Sezione B/D della scheda)",
                "manodopera e ammortamenti (Check up / BS consuntivo)",
                "servizio del debito: piano di ammortamento del/dei mutui (Sezione D1)",
            ] if n == 0 else [],
        })
    return {"anni": anni}


def analizza_scheda_compilata(file_path, n_anni=3, crescita_ricavi=CRESCE_RICAVI_DEFAULT):
    """Pipeline completa: acquisisce la scheda, valuta la checklist e precompila il BP."""
    testo = estrai_testo_scheda(file_path)
    anagrafica = estrai_anagrafica_scheda(testo)
    sezione_b = estrai_sezione_b(testo)
    sezione_c = estrai_sezione_c(testo)
    sezione_d = estrai_sezione_d(testo)
    sezione_e = estrai_sezione_e(testo)
    checkup = estrai_checkup(testo)
    checklist = valuta_checklist(testo, anagrafica, sezione_b, sezione_c, sezione_d, sezione_e, checkup)
    bp = precompila_business_plan(anagrafica, sezione_b, sezione_c, sezione_d, sezione_e,
                                  n_anni=n_anni, crescita_ricavi=crescita_ricavi)
    return {
        "anagrafica": anagrafica,
        "sezione_b": sezione_b,
        "sezione_c": sezione_c,
        "sezione_d": sezione_d,
        "sezione_e": sezione_e,
        "checkup": checkup,
        "checklist": checklist,
        "bp_precompilato": bp,
    }
