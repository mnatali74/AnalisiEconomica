# -*- coding: utf-8 -*-
"""Scheda di Rilevazione Dati e Analisi Business Plan - Progetto "Dare credito all'idea".

Fase 1: carica il Fascicolo Aziendale in PDF, estrae i dati con le funzioni
strutturate nel repository "Consulenza" (anagrafica, composizione
zootecnica, piano di coltivazione) e genera la Scheda di Rilevazione
Dati precompilata (sezioni A-I), comprensiva delle sezioni del
Rapporto Tecnico Check Up 2A.11.1.

Fase 2: analizza il business plan secondo la metodologia BPOL (ISMEA/ABI)
documentata in docs/bpol/struttura_bpol.md: conto economico a valore
aggiunto, stato patrimoniale riclassificato, cash flow per aree,
indicatori economico-finanziari e valutazione vs soglie.
"""

import json
import os

import gradio as gr
import pandas as pd

from business_plan import (
    SCHEMA_CE,
    analizza_business_plan,
)
from estrazione_fascicolo import (
    DatiMancantiError,
    FileInvalidError,
    estrai_dati_fascicolo,
)
from scheda_rilevazione import genera_scheda

NOME_REPORT_DEFAULT = "Scheda_Rilevazione_Dati.pdf"
MODELLO_BP_DEMO = "modello_bp_demo.json"


def genera_scheda_ui(file_pdf, n_visita, data_visita, ora_entrata, ora_uscita, nome_consulente):
    if file_pdf is None:
        return "⚠️ **Errore:** Nessun file caricato. Seleziona un Fascicolo Aziendale in PDF.", None

    try:
        dati = estrai_dati_fascicolo(file_pdf.name)

        out_name = NOME_REPORT_DEFAULT
        if os.path.exists(out_name):
            base, ext = os.path.splitext(NOME_REPORT_DEFAULT)
            out_name = f"{base}_{len(os.listdir('.'))}{ext}"
        genera_scheda(
            dati,
            out_path=out_name,
            n_visita=n_visita or "",
            data_visita=data_visita or "____/____/____",
            ora_entrata=ora_entrata or "",
            ora_uscita=ora_uscita or "",
            nome_consulente=nome_consulente or "",
        )

        anag = dati["anagrafica"]
        num_comuni = len(dati["riepilogo_comuni"])
        num_particelle = len(dati["particelle"])
        sup_totale = dati["superficie_totale_ha"]
        num_usi = len(dati["riepilogo_utilizzi"])
        totale_capi = dati["totale_capi"]

        messaggio = (
            "✅ **Scheda di Rilevazione Dati generata con successo!**\n\n"
            "ℹ️ **Dati estratti dal Fascicolo Aziendale (sezioni A-B precompilate):**\n"
            f"- Azienda: {anag.get('denominazione', 'N/D')} - CUAA: {anag.get('cuaa', 'N/D')}\n"
            f"- Comuni: {num_comuni} | Particelle: {num_particelle} | Superficie totale: {sup_totale:.2f} ha\n"
            f"- Utilizzazioni colturali individuate: {num_usi}\n"
            f"- Capi zootecnici da fascicolo: {totale_capi}\n\n"
            "La scheda contiene: Sezioni A-E precompilate/dal rilevamento in campo, "
            "Sezione F (visita aziendale e quadri del BS - Check Up 2A.11.1), "
            "Sezione G (indici tecnici, patrimoniali, economici e di redditività), "
            "Sezioni H (criticità/opportunità) e I (firme).\n"
            "Scarica il PDF dal riquadro sottostante."
        )
        return messaggio, out_name

    except FileInvalidError as e:
        return f"❌ **Errore di file:** {str(e)}", None
    except DatiMancantiError as e:
        return f"❌ **Dati mancanti:** {str(e)}. Verifica che il fascicolo contenga le sezioni necessarie.", None
    except Exception as e:
        return f"❌ **Errore generico:** {str(e)}", None


def _carica_piano_json(file_json):
    if file_json is None:
        raise ValueError("Nessun file JSON del business plan fornito.")
    with open(file_json.name, "r", encoding="utf-8") as f:
        piano = json.load(f)
    if not isinstance(piano, dict) or not piano.get("anni"):
        raise ValueError("Il JSON deve contenere una lista 'anni' con i dati per esercizio.")
    return piano


def _tabella_ce(anno, risultato):
    contabilita = anno.get("contabilita", {}) or {}
    voci = []
    for nome_subtotale, voci_sub in SCHEMA_CE.items():
        for chiave, etichetta, segno in voci_sub:
            voci.append([etichetta, segno * float(contabilita.get(chiave, 0) or 0)])
        voci.append([f"= {nome_subtotale}", risultato["conto_economico"]["subtotali"][nome_subtotale]])
    return pd.DataFrame(voci, columns=["Voce", "Valore (EUR)"])


def _tabella_sp(risultato):
    sp = risultato["stato_patrimoniale"]
    righe = []
    for classe in ["capitale_fisso", "capitale_circolante", "disponibilita_liquide"]:
        for etichetta, valore in sp["classi_impieghi"].get(classe, {}).get("voci", []):
            righe.append(["Impieghi", etichetta, valore])
    for classe in ["passivita_correnti", "passivita_consolidate", "mezzi_propri"]:
        for etichetta, valore in sp["classi_fonti"].get(classe, {}).get("voci", []):
            righe.append(["Fonti", etichetta, valore])
    righe.append(["Totale", "TOTALE IMPIEGHI", sp["totale_impieghi"]])
    righe.append(["Totale", "TOTALE FONTI", sp["totale_fonti"]])
    return pd.DataFrame(righe, columns=["Sezione", "Voce", "Valore (EUR)"])


def _tabella_indici(risultati):
    righe = {}
    for r in risultati:
        for indice, valore in r["indici"].items():
            righe.setdefault(indice, {})[r["anno"]] = valore
    df = pd.DataFrame(righe).T
    df.index.name = "Indicatore"
    return df.reset_index()


def _tabella_valutazioni(risultati):
    righe = []
    for r in risultati:
        for v in r["valutazioni"]:
            righe.append([r["anno"], v["indice"], v["descrizione"], v["valore"], v["soglia"], v["esito"]])
    return pd.DataFrame(righe, columns=["Anno", "Indice", "Descrizione", "Valore", "Soglia", "Esito"])


def analizza_bp_ui(file_json):
    try:
        piano = _carica_piano_json(file_json)
        risultati = analizza_business_plan(piano)

        dfs_ce = {r["anno"]: _tabella_ce(anno, r) for anno, r in zip(piano["anni"], risultati)}
        dfs_sp = {r["anno"]: _tabella_sp(r) for r in risultati}

        cash_righe = []
        for r in risultati:
            for area in r["cash_flow"]["aree"].values():
                cash_righe.append([r["anno"], area["etichetta"], area["totale"]])
            cash_righe.append([r["anno"], "= CASH FLOW COMPLESSIVO", r["cash_flow"]["cash_flow_complessivo"]])
        df_cash = pd.DataFrame(cash_righe, columns=["Anno", "Area", "Valore (EUR)"])

        df_indici = _tabella_indici(risultati)
        df_valutazioni = _tabella_valutazioni(risultati)

        quadrature = [
            f"{r['anno']}: squadro {r['stato_patrimoniale']['quadratura']['squadro']:+.2f} EUR"
            f" ({'OK' if r['stato_patrimoniale']['quadratura']['quadrata'] else 'NON quadrata'})"
            for r in risultati
        ]
        messaggio = (
            "✅ **Business plan analizzato secondo la metodologia BPOL (ISMEA/ABI).**\n\n"
            f"Anni analizzati: {len(risultati)} | " + " | ".join(quadrature)
        )
        output = [messaggio] + [dfs_ce[r["anno"]] for r in risultati] + [dfs_sp[r["anno"]] for r in risultati] \
            + [df_cash, df_indici, df_valutazioni]
        return output
    except Exception as e:
        errore = f"❌ **Errore:** {str(e)}"
        vuoto = pd.DataFrame()
        return [errore] + [vuoto] * 9


with gr.Blocks(title="Analisi Economica - Scheda e Business Plan", theme=gr.themes.Soft()) as app:
    gr.Markdown(
        """
        # 📋 Scheda di Rilevazione Dati
        ### Progetto di consulenza finanziaria "Dare credito all'idea" - Rapporto Tecnico Check Up 2A.11.1
        """
    )

    with gr.Row():
        with gr.Column(scale=3):
            gr.Markdown(
                """
                **Funzionalità:**
                - ✅ Estrazione automatica dei dati dal Fascicolo Aziendale (anagrafica, zootecnia, particelle)
                - ✅ Precompilazione delle Sezioni A (anagrafica) e B (struttura fondiaria e produttiva)
                - ✅ Sezioni da rilevamento in campo: dati economico-finanziari, debitoria, operazione richiesta
                - ✅ Sezioni del Rapporto Tecnico Check Up 2A.11.1: visita aziendale, quadri del BS, indici, criticità
                """
            )
        with gr.Column(scale=1):
            gr.Markdown(
                """
                **Istruzioni:**
                1. Carica il Fascicolo Aziendale in PDF
                2. Compila i dati della visita (opzionali)
                3. Clicca su "Genera Scheda"
                4. Scarica la scheda generata
                """
            )

    gr.Markdown("---")

    input_pdf = gr.File(label="📥 1. Carica Fascicolo Aziendale (PDF)", file_types=[".pdf"])

    with gr.Row():
        n_visita = gr.Textbox(label="N. visita aziendale", scale=1)
        data_visita = gr.Textbox(label="Data visita (gg/mm/aaaa)", scale=1)
        ora_entrata = gr.Textbox(label="Ora entrata", scale=1)
        ora_uscita = gr.Textbox(label="Ora uscita", scale=1)
        nome_consulente = gr.Textbox(label="Nome consulente", scale=2)

    btn_genera = gr.Button("▶️ 2. Genera Scheda di Rilevazione Dati", variant="primary")

    gr.Markdown("---")

    status_testo = gr.Markdown("⏳ *In attesa di caricamento del file...*")
    output_pdf = gr.File(label="📥 3. Scarica Scheda di Rilevazione Dati (PDF)")

    btn_genera.click(
        fn=genera_scheda_ui,
        inputs=[input_pdf, n_visita, data_visita, ora_entrata, ora_uscita, nome_consulente],
        outputs=[status_testo, output_pdf],
    )

    gr.Markdown(
        """
        ---
        # 📊 Fase 2 - Analisi Business Plan (metodologia BPOL ISMEA/ABI)
        Carica il business plan in JSON (schemi CE, stato patrimoniale, cash flow e servizio
        del debito per esercizio; vedi `modello_bp_demo.json`). L'app ricalcola i quadri
        riclassificati BPOL, gli indicatori economico-finanziari e l'esito "Migliora/Non migliora"
        rispetto alle soglie (configurabili in `business_plan.SOGLIE_DEFAULT`).
        """
    )

    input_bp = gr.File(label="📥 Business plan (JSON)", file_types=[".json"])
    btn_analizza = gr.Button("▶️ Analizza Business Plan", variant="primary")
    bp_status = gr.Markdown("⏳ *In attesa del file JSON...*")

    with gr.Tabs():
        bp_tabs_ce = []
        with gr.Tab("Conto economico"):
            bp_ce_1 = gr.Dataframe(label="Conto economico - Anno 1", interactive=False)
            bp_ce_2 = gr.Dataframe(label="Conto economico - Anno 2", interactive=False)
            bp_ce_3 = gr.Dataframe(label="Conto economico - Anno 3", interactive=False)
        with gr.Tab("Stato patrimoniale"):
            bp_sp_1 = gr.Dataframe(label="Stato patrimoniale - Anno 1", interactive=False)
            bp_sp_2 = gr.Dataframe(label="Stato patrimoniale - Anno 2", interactive=False)
            bp_sp_3 = gr.Dataframe(label="Stato patrimoniale - Anno 3", interactive=False)
        with gr.Tab("Cash flow"):
            bp_cash = gr.Dataframe(label="Rendiconto finanziario per aree", interactive=False)
        with gr.Tab("Indici"):
            bp_indici = gr.Dataframe(label="Indicatori economico-finanziari", interactive=False)
        with gr.Tab("Valutazione"):
            bp_valutazioni = gr.Dataframe(label="Esito vs soglie (Migliora/Non migliora)", interactive=False)

    btn_analizza.click(
        fn=analizza_bp_ui,
        inputs=[input_bp],
        outputs=[bp_status, bp_ce_1, bp_ce_2, bp_ce_3, bp_sp_1, bp_sp_2, bp_sp_3, bp_cash, bp_indici, bp_valutazioni],
    )

if __name__ == "__main__":
    app.launch()
