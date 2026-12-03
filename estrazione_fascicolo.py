# -*- coding: utf-8 -*-
"""Estrazione dati dal Fascicolo Aziendale (PDF).

Le funzioni di parsing riprendono quelle strutturate nel repository
"Consulenza" (app.py): anagrafica, composizione zootecnica e piano di
coltivazione/particelle catastali, con l'aggiunta dei riepiloghi
aggregati necessari alla Scheda di Rilevazione Dati.
"""

import re

import pdfplumber

HEADER_PIANO = "PIANO DI COLTIVAZIONE - PARTICELLE CATASTALI"
HEADER_ZOOTECNICA = "COMPOSIZIONE ZOOTECNICA"


# ==============================================================================
# ERRORI DI ESTRAZIONE
# ==============================================================================

class EstrazioneError(Exception):
    """Eccezione base per errori di estrazione dal fascicolo."""


class FileInvalidError(EstrazioneError):
    """File non valido o non supportato."""


class DatiMancantiError(EstrazioneError):
    """Dati necessari mancanti nel fascicolo."""


# ==============================================================================
# FUNZIONI DI PARSING (da repository Consulenza)
# ==============================================================================

def pulisci_stringa(txt):
    if not txt:
        return ""
    return re.sub(r"\s+", " ", txt.replace("\n", " ")).strip()


def pulisci_e_tronca_testo_zootecnia(testo_riga):
    if "LE INFORMAZIONI RIPORTATE" in testo_riga.upper():
        testo_riga = re.split(r"LE INFORMAZIONI RIPORTATE", testo_riga, flags=re.IGNORECASE)[0]
    return re.split(r"\b\d{11}\b", testo_riga)[0].strip()


def estrai_dettaglio_capi_analitico(testo_dettaglio):
    dettagli_capi = []
    matches = re.findall(r"(N\.?\s*di\s*capi[^:]+):\s*(\d+)", testo_dettaglio, re.IGNORECASE)
    for desc, qta in matches:
        dettagli_capi.append({"categoria_capo": re.sub(r"\s+", " ", desc).strip(), "quantita": int(qta)})
    return dettagli_capi


RE_CUAA = r"C\.?U\.?A\.?A\.?\s*:?\s*([A-Z0-9]{11,16})"
RE_CODICE_FISCALE = r"\b([A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z])\b"
RE_PARTITA_IVA = r"Partita\s*I\.?V\.?A\.?\s*:?\s*(\d{11})"


def estrai_anagrafica(pdf, max_pagine=3):
    """Estrae i dati anagrafici dalle prime pagine del fascicolo.

    I pattern accettano le varianti piu' comuni di etichettatura
    (CUAA, C.U.A.A., con o senza due punti) e in mancanza riconoscono
    direttamente i formati di codice fiscale (16 caratteri) e partita IVA (11 cifre).
    """
    testo = ""
    for pagina in pdf.pages[:max_pagine]:
        testo += (pagina.extract_text() or "") + "\n"

    def trova_campo(pattern, default="N/D"):
        match = re.search(pattern, testo, re.IGNORECASE)
        return match.group(1).strip() if match else default

    cuaa = trova_campo(RE_CUAA)
    if cuaa == "N/D" or not re.fullmatch(r"[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]", cuaa):
        cuaa_cf = trova_campo(RE_CODICE_FISCALE, "")
        if cuaa_cf:
            cuaa = cuaa_cf

    partita_iva = trova_campo(RE_PARTITA_IVA)
    if partita_iva == "N/D":
        partita_iva = trova_campo(r"\b(\d{11})\b")

    denominazione = trova_campo(r"(?:Denominazione|Ragione\s+sociale|Ditta|Titolare)\s*:?\s*(.{2,80}?)(?=\s*\||\s*CUAA|\s*Partita|\s*C\.?U\.?A\.?A|\n|$)")
    indirizzo = trova_campo(r"(?:Indirizzo|Sede|Residenza)\s*:?\s*(.{2,120}?)(?=\s*\||\s*PEC|\s*Mail|\s*Telefono|\n|$)")
    comune = trova_campo(r"(?:COMUNE|Comune)\s*:?\s*\n?([A-Z'][A-Za-z' ]+)\n") or trova_campo(r"(?:Comune)\s*:?\s*([A-Z'][A-Za-z' ]{2,40})")

    return {
        "cuaa": cuaa,
        "partita_iva": partita_iva,
        "denominazione": denominazione,
        "indirizzo": indirizzo,
        "comune": comune
    }


def estrai_composizione_zootecnica(pdf):
    dataset_zootecnia = []
    estrazione_attiva = False
    for pagina in pdf.pages:
        testo = pagina.extract_text() or ""
        testo_upper = testo.upper()

        if HEADER_ZOOTECNICA in testo_upper:
            estrazione_attiva = True
        if not estrazione_attiva:
            continue
        if "FABBRICATI" in testo_upper:
            testo = testo.split("FABBRICATI")[0]

        righe = testo.split("\n")
        blocchi_righe, blocco_curr = [], ""

        for riga in righe:
            riga_s = riga.strip()
            if not riga_s or HEADER_ZOOTECNICA in riga_s.upper():
                continue
            if re.match(r"^\d+\)", riga_s):
                if blocco_curr:
                    blocchi_righe.append(blocco_curr)
                blocco_curr = riga_s
            else:
                if blocco_curr:
                    blocco_curr += " " + riga_s

        if blocco_curr:
            blocchi_righe.append(blocco_curr)

        for t_riga in blocchi_righe:
            t_riga_pulita = pulisci_e_tronca_testo_zootecnia(t_riga)
            t_upper = t_riga_pulita.upper()

            match_specie = re.search(
                r"\b(BOVINI|BUFALINI|OVINI|CAPRINI|SUINI|AVICOLI|EQUINI|APICOLTURA)\b", t_upper
            )
            specie = match_specie.group(1) if match_specie else "N/D"

            match_prod = re.search(r"\b(LATTE|CARNE|RIPRODUZIONE|MISTO|INGRASSO)\b", t_upper)
            tipo_produzione = match_prod.group(1) if match_prod else "N/D"

            dettaglio_capi_lista = estrai_dettaglio_capi_analitico(t_riga_pulita)
            str_dettaglio_capi = (
                " | ".join([f"{item['categoria_capo']}: {item['quantita']}" for item in dettaglio_capi_lista])
                if dettaglio_capi_lista else "Nessun dettaglio specificato"
            )

            dataset_zootecnia.append({
                "specie_allevata": specie,
                "tipo_produzione": tipo_produzione,
                "dettaglio_capi_str": str_dettaglio_capi,
                "dettaglio_capi": dettaglio_capi_lista,
            })

        if "FABBRICATI" in testo_upper:
            break

    return dataset_zootecnia


def converti_superficie(sup_str):
    if not sup_str or sup_str == "N/D":
        return 0.0
    parti = sup_str.split(",")
    if len(parti) == 3 and all(p.isdigit() for p in parti):
        return int(parti[0]) + (int(parti[1]) / 100.0) + (int(parti[2]) / 10000.0)
    return 0.0


def mappatura_gerarchica_1to1(cod_uso_list, desc_uso_list):
    parti_desc = []
    for d in desc_uso_list:
        sub = [p.strip() for p in d.split(" - ") if p.strip()]
        parti_desc.extend(sub)
    return {
        "uso": parti_desc[2] if len(parti_desc) > 2 else (parti_desc[0] if len(parti_desc) > 0 else "N/D")
    }


def estrai_piano_coltivazione(pdf):
    dataset_appezzamenti = []
    in_piano_coltivazione = False

    for num_pag, pagina in enumerate(pdf.pages, 1):
        testo_pagina = pagina.extract_text() or ""
        if HEADER_PIANO in testo_pagina.upper():
            in_piano_coltivazione = True
        if not in_piano_coltivazione:
            continue

        words_all = pagina.extract_words()
        parole_header = [w for w in words_all if w["text"].upper() in ["PIANO", "COLTIVAZIONE", "PARTICELLE", "CATASTALI"]]
        y_limite_superiore = max(w["bottom"] for w in parole_header) + 2 if parole_header else 0

        progressivi = sorted(
            [w for w in words_all if w["x0"] < 60 and w["top"] >= y_limite_superiore and re.match(r"^\d+\)$", w["text"].strip())],
            key=lambda x: x["top"]
        )
        if not progressivi:
            continue

        linee = sorted(list(set([l["top"] for l in pagina.lines if abs(l["top"] - l["bottom"]) < 2])))
        y_limite_inferiore = max(linee) if (linee and max(linee) > y_limite_superiore) else pagina.height - 20

        for prog in progressivi:
            y_prog = prog["top"]
            if y_prog > y_limite_inferiore:
                continue

            l_sopra = [l for l in linee if l < y_prog]
            y_top = max(l_sopra) if l_sopra else y_limite_superiore
            l_sotto = [l for l in linee if l > y_prog]
            y_bottom = min(l_sotto) if l_sotto else y_limite_inferiore

            crop_part = pagina.crop((180, y_top, 215, y_bottom))
            part_txt = pulisci_stringa(crop_part.extract_text() or "")
            words_part = re.findall(r"\b\d{5}\b", part_txt)

            crop_sup = pagina.crop((500, y_top, 600, y_bottom))
            sup_txt = pulisci_stringa(crop_sup.extract_text() or "")
            words_sup = re.findall(r"\b\d{2},\d{2},\d{2}\b", sup_txt)

            if not words_part or not words_sup:
                continue

            particella = words_part[0]
            raw_sup = words_sup[0]

            crop_comune = pagina.crop((30, y_top, 180, y_bottom))
            comune_txt = pulisci_stringa(crop_comune.extract_text() or "")
            comune = " ".join([w for w in comune_txt.split() if w.isalpha()])

            crop_foglio = pagina.crop((215, y_top, 232, y_bottom))
            foglio_txt = pulisci_stringa(crop_foglio.extract_text() or "")
            words_foglio = [w for w in foglio_txt.split() if w.isdigit() and w != "000"]
            foglio = words_foglio[0] if words_foglio else "N/D"

            sup_ha = converti_superficie(raw_sup)

            words_uso = [w for w in words_all if 232 <= w["x0"] < 500 and y_top - 2 <= w["top"] and w["bottom"] <= y_bottom + 2]
            words_uguale = sorted([w for w in words_uso if w["text"].strip() == "="], key=lambda w: w["top"])

            desc_uso_list = []
            for u_obj in words_uguale:
                y_uguale = u_obj["top"]
                crop_desc = pagina.crop((u_obj["x1"] + 2, y_uguale - 4, 500, y_uguale + 8))
                desc_linea = pulisci_stringa(crop_desc.extract_text() or "")
                if desc_linea:
                    desc_uso_list.append(desc_linea)

            dettaglio_uso = mappatura_gerarchica_1to1([], desc_uso_list)

            dataset_appezzamenti.append({
                "comune": comune,
                "foglio": foglio,
                "particella": particella,
                "superficie_ha": sup_ha,
                "uso": dettaglio_uso.get("uso", "N/D")
            })

    return dataset_appezzamenti


# ==============================================================================
# RIEPILOGHI AGGREGATI PER LA SCHEDA
# ==============================================================================

def riepilogo_utilizzi(dati_appezzamenti):
    """Aggrega le particelle per utilizzo colturale: {uso: superficie_ha}."""
    riepilogo = {}
    for app in dati_appezzamenti:
        uso = app.get("uso", "N/D") or "N/D"
        riepilogo[uso] = round(riepilogo.get(uso, 0.0) + app.get("superficie_ha", 0.0), 4)
    return dict(sorted(riepilogo.items(), key=lambda kv: -kv[1]))


def riepilogo_comuni(dati_appezzamenti):
    """Superficie e numero particelle per comune: {comune: {ha, particelle}}."""
    riepilogo = {}
    for app in dati_appezzamenti:
        comune = app.get("comune", "N/D") or "N/D"
        voce = riepilogo.setdefault(comune, {"ha": 0.0, "particelle": 0})
        voce["ha"] = round(voce["ha"] + app.get("superficie_ha", 0.0), 4)
        voce["particelle"] += 1
    return dict(sorted(riepilogo.items()))


def superficie_totale(dati_appezzamenti):
    return round(sum(app.get("superficie_ha", 0.0) for app in dati_appezzamenti), 4)


def totale_capi(dati_zootecnia):
    """Somma i capi dichiarati nel dettaglio zootecnico del fascicolo."""
    totale = 0
    for z in dati_zootecnia:
        for capo in z.get("dettaglio_capi", []):
            totale += capo.get("quantita", 0)
    return totale


def valida_file_pdf(file_path):
    """Valida che il file sia un PDF valido e legibile."""
    if not file_path:
        raise FileInvalidError("Nessun file fornito")

    if not file_path.lower().endswith(".pdf"):
        raise FileInvalidError("Il file deve essere in formato PDF")

    try:
        with pdfplumber.open(file_path) as pdf:
            if len(pdf.pages) == 0:
                raise FileInvalidError("Il file PDF e vuoto o corrotto")
    except EstrazioneError:
        raise
    except Exception as e:
        raise FileInvalidError(f"Errore nella lettura del PDF: {str(e)}")


def estrai_dati_fascicolo(file_path):
    """Pipeline completa: estrae anagrafica, zootecnia e piano di coltivazione.

    Restituisce un dizionario con i dati grezzi e i riepiloghi aggregati
    pronti per la Scheda di Rilevazione Dati.
    """
    valida_file_pdf(file_path)

    with pdfplumber.open(file_path) as pdf:
        anag = estrai_anagrafica(pdf)
        if not anag or (anag.get("cuaa") == "N/D" and anag.get("partita_iva") == "N/D"):
            testo_prima = (pdf.pages[0].extract_text() or "").strip() if pdf.pages else ""
            if len(testo_prima) < 40:
                raise DatiMancantiError(
                    "Il fascicolo sembra scansionato (nessun testo estraibile): serve una versione "
                    "con testo selezionabile oppure l'attivazione dell'OCR."
                )
            anteprima = re.sub(r"\s+", " ", testo_prima)[:300]
            raise DatiMancantiError(
                "Non sono stati trovati dati anagrafici validi (CUAA o Partita IVA). "
                f"Diagnostica: pagine={len(pdf.pages)}, caratteri prima pagina={len(testo_prima)}. "
                f"Inizio del testo rilevato: {anteprima!r}."
            )

        zoo = estrai_composizione_zootecnica(pdf)
        appz = estrai_piano_coltivazione(pdf)

    if not appz:
        raise DatiMancantiError(
            "Non sono state trovate particelle catastali nel fascicolo (sezione "
            f"'{HEADER_PIANO}' non individuata). Verifica di aver caricato il Fascicolo "
            "Aziendale completo: se hai caricato la Scheda di Rilevazione Dati, usa il tab "
            "'Acquisizione della scheda compilata'."
        )

    return {
        "anagrafica": anag,
        "zootecnia": zoo,
        "particelle": appz,
        "riepilogo_utilizzi": riepilogo_utilizzi(appz),
        "riepilogo_comuni": riepilogo_comuni(appz),
        "superficie_totale_ha": superficie_totale(appz),
        "totale_capi": totale_capi(zoo),
    }
