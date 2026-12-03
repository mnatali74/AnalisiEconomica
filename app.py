# -*- coding: utf-8 -*-
"""Scheda di Rilevazione Dati - Progetto "Dare credito all'idea" / Check Up 2A.11.1.

Carica il Fascicolo Aziendale in PDF, estrae i dati con le funzioni
strutturate nel repository "Consulenza" (anagrafica, composizione
zootecnica, piano di coltivazione) e genera la Scheda di Rilevazione
Dati precompilata (sezioni A-I), comprensiva delle sezioni del
Rapporto Tecnico Check Up 2A.11.1.
"""

import os

import gradio as gr

from estrazione_fascicolo import (
    DatiMancantiError,
    FileInvalidError,
    estrai_dati_fascicolo,
)
from scheda_rilevazione import genera_scheda

NOME_REPORT_DEFAULT = "Scheda_Rilevazione_Dati.pdf"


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


with gr.Blocks(title="Scheda di Rilevazione Dati", theme=gr.themes.Soft()) as app:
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

if __name__ == "__main__":
    app.launch()
