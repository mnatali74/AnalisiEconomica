# -*- coding: utf-8 -*-
"""Generazione della Scheda di Rilevazione Dati in PDF.

La scheda unisce due modelli:
1. Scheda di rilevazione dati del progetto di consulenza finanziaria
   "DARE CREDITO ALL'IDEA" (sezioni A-I);
2. Rapporto Tecnico CHECK UP - Percorso di consulenza 2A.11.1
   (visita aziendale, quadri del Bilancio Semplificato, indici,
   criticita' e opportunita').

Le sezioni A e B vengono precompilate con i dati estratti dal
Fascicolo Aziendale tramite le funzioni del modulo estrazione_fascicolo.
"""

from fpdf import FPDF
from fpdf.fonts import FontFace

CB = "[  ]"
FONT_SMALL = 7.5


class SchedaRilevazionePDF(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=16)

    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(0, 100, 0)
        self.cell(0, 6, "SCHEDA DI RILEVAZIONE DATI - DARE CREDITO ALL'IDEA / CHECK UP 2A.11.1", 0, 1, "C")
        self.set_draw_color(0, 100, 0)
        self.line(10, self.get_y() + 1, 200, self.get_y() + 1)
        self.ln(4)
        self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-13)
        self.set_font("Helvetica", "I", 7.5)
        self.set_text_color(128)
        self.cell(0, 8, f"Pagina {self.page_no()}/{{nb}}", 0, 0, "C")
        self.set_text_color(0, 0, 0)

    def titolo_sezione(self, titolo):
        self.ln(2)
        self.set_font("Helvetica", "B", 10)
        self.set_fill_color(225, 240, 225)
        self.set_draw_color(0, 100, 0)
        self.cell(0, 7, f"  {titolo}", 0, 1, "L", fill=True)
        self.ln(2)

    def sotto_titolo(self, titolo):
        self.set_font("Helvetica", "B", 9)
        self.cell(0, 5.5, titolo, 0, 1, "L")
        self.ln(0.5)

    def riga_campo(self, etichetta, valore, larghezza_etichetta=52):
        self.set_font("Helvetica", "B", 8.5)
        self.cell(larghezza_etichetta, 6, etichetta, 1, 0, "L")
        self.set_font("Helvetica", "", 8.5)
        self.cell(0, 6, f" {valore}", 1, 1, "L")

    def linea_checkbox(self, testo):
        self.set_font("Helvetica", "", 8.5)
        self.multi_cell(0, 5, testo)
        self.ln(0.5)

    def linea_liberi(self, testo):
        self.set_font("Helvetica", "I", 8.5)
        self.multi_cell(0, 5, testo)
        self.ln(0.5)


def _tabella(pdf, intestazioni, righe, larghezze):
    stile_intestazioni = FontFace(emphasis="BOLD", fill_color=(235, 245, 235))
    with pdf.table(
        col_widths=larghezze,
        text_align="LEFT",
        line_height=4.6,
        borders_layout="ALL",
        first_row_as_headings=True,
        headings_style=stile_intestazioni,
    ) as table:
        riga_header = table.row()
        for h in intestazioni:
            riga_header.cell(h)
        for riga in righe:
            r = table.row()
            for cella in riga:
                r.cell("" if cella is None else str(cella))
    pdf.ln(2)


def _valore(valore):
    return "________________" if not valore or valore == "N/D" else str(valore)


def genera_scheda(dati, out_path="Scheda_Rilevazione_Dati.pdf",
                  n_visita="", data_visita="____/____/____",
                  ora_entrata="", ora_uscita="", nome_consulente=""):
    """Genera la Scheda di Rilevazione Dati precompilata dal Fascicolo Aziendale.

    dati: dizionario restituito da estrazione_fascicolo.estrai_dati_fascicolo().
    """
    pdf = SchedaRilevazionePDF()
    pdf.add_page()
    pdf.alias_nb_pages()

    anag = dati.get("anagrafica", {})
    zoo = dati.get("zootecnia", [])
    appz = dati.get("particelle", [])
    utilizzi = dati.get("riepilogo_utilizzi", {})
    comuni = dati.get("riepilogo_comuni", {})
    sup_totale = dati.get("superficie_totale_ha", 0.0)
    totale_capi = dati.get("totale_capi", 0)

    denominazione = anag.get("denominazione", "N/D")
    cuaa = anag.get("cuaa", "N/D")
    piva = anag.get("partita_iva", "N/D")

    # ------------------------------------------------------------------ TESTATA
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(0, 100, 0)
    pdf.cell(0, 8, "SCHEDA DI RILEVAZIONE DATI", 0, 1, "C")
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, 'Progetto di consulenza finanziaria "DARE CREDITO ALL\'IDEA"', 0, 1, "C")
    pdf.set_font("Helvetica", "I", 9)
    pdf.cell(0, 5, "Percorso di consulenza 2A.11.1 - RAPPORTO TECNICO CHECK UP", 0, 1, "C")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)
    _tabella(
        pdf,
        ["Azienda", "CUAA", "Consulente", "Data rilevazione"],
        [[denominazione, cuaa, nome_consulente or "________________", data_visita]],
        [62, 40, 48, 40],
    )
    _tabella(
        pdf,
        ["N. visita aziendale", "Data visita", "Ora entrata", "Ora uscita", "Nome OC"],
        [[n_visita or "____", data_visita, ora_entrata or "____", ora_uscita or "____", "________________"]],
        [32, 32, 30, 30, 66],
    )
    pdf.linea_checkbox(
        f"Rilevatore/fonti: {CB} Fascicolo Aziendale AGEA   {CB} BDN   {CB} dati azienda   "
        f"{CB} CRIF   {CB} banche   {CB} altre: ______________________"
    )
    pdf.linea_liberi(
        "Istruzioni: le voci gia' compilate dal Fascicolo Aziendale AGEA vanno solo verificate "
        "(barrare [  ] -> [ X] nella colonna Verif.). Le altre richiedono il rilevamento in azienda o presso gli enti. "
        "Per ogni voce indicare la fonte e completare il valore."
    )

    # ------------------------------------------------------------------ SEZIONE A
    pdf.titolo_sezione("SEZIONE A - DATI ANAGRAFICI E INQUADRAMENTO (da Fascicolo AGEA)")
    _tabella(
        pdf,
        ["Voce", "Valore", "Fonte", "Verif."],
        [
            ["Denominazione", denominazione, "Fascicolo AGEA", CB],
            ["Partita IVA", piva, "Fascicolo AGEA", CB],
            ["CUAA", cuaa, "Fascicolo AGEA", CB],
            ["Sede / indirizzo", anag.get("indirizzo", "________________"), "Fascicolo AGEA", CB],
            ["Comune", _valore(anag.get("comune")), "Fascicolo AGEA", CB],
            ["Forma giuridica", _valore(anag.get("forma_giuridica")), "Fascicolo AGEA", CB],
            ["PEC", _valore(anag.get("pec")), "Fascicolo AGEA", CB],
            ["Telefono", _valore(anag.get("telefono")), "Dati azienda", CB],
            ["Codice ATECO", _valore(anag.get("ateco")), "Fascicolo AGEA", CB],
            ["OTE", _valore(anag.get("ote")), "Fascicolo AGEA", CB],
            ["Data inizio attivita'", _valore(anag.get("data_inizio_attivita")), "Fascicolo AGEA", CB],
            ["Matricola INPS", _valore(anag.get("matricola_inps")), "Fascicolo AGEA", CB],
            ["Mandato CAA", _valore(anag.get("mandato_caa")), "Fascicolo AGEA", CB],
        ],
        [38, 92, 42, 18],
    )

    # ------------------------------------------------------------------ SEZIONE B
    pdf.titolo_sezione("SEZIONE B - STRUTTURA FONDIARIA E PRODUTTIVA (da Fascicolo AGEA)")
    pdf.riga_campo("Superficie dichiarata", "________ ha")
    pdf.riga_campo("Superficie riscontrata AGEA",
                   f"{sup_totale:.2f} ha su {len(appz)} particelle - comuni: " + ", ".join(comuni.keys()))

    pdf.sotto_titolo("B1 - Composizione delle colture (Produzione Standard totale: ____________ EUR)")
    righe_utilizzi = [[uso, f"{sup:.2f}", "________", CB] for uso, sup in utilizzi.items()] or \
                     [["N/D", "0,00", "________", CB]]
    _tabella(pdf, ["Coltura / Utilizzo", "Superficie (ha)", "Produzione Standard (EUR)", "Verif."],
             righe_utilizzi, [88, 32, 52, 18])

    pdf.sotto_titolo("B2 - Patrimonio zootecnico (da Fascicolo / BDN)")
    if zoo:
        righe_zoo = []
        for idx, z in enumerate(zoo):
            righe_zoo.append([
                z.get("specie_allevata", "N/D"),
                z.get("tipo_produzione", "N/D"),
                z.get("dettaglio_capi_str", "Nessun dettaglio"),
                str(totale_capi) if idx == 0 else "____",
                "____",
                CB,
            ])
        _tabella(pdf, ["Specie", "Produzione", "Dettaglio capi (fascicolo)", "N. capi", "Capi reali", "Verif."],
                 righe_zoo, [22, 22, 78, 16, 22, 16])
    else:
        pdf.linea_liberi("Nessun dato zootecnico rilevato nel fascicolo aziendale.")
    pdf.linea_checkbox(
        f"Allevamento/i (codice, indirizzo, sistema): ______________________________   "
        f"Forma di allevamento: {CB} semiestensivo   {CB} intensivo   {CB} estensivo"
    )

    pdf.sotto_titolo("B3 - Registro degli affitti e conduzione (da Fascicolo AGEA)")
    affitti = dati.get("affitti", [])
    righe_affitti = [
        [str(i + 1), a.get("protocollo", ""), a.get("forma", ""), a.get("controparte", ""),
         a.get("comuni", ""), a.get("inizio", ""), a.get("fine", ""),
         str(a["n_particelle"]) if a.get("n_particelle") else "",
         f"{a['superficie_ha']:.2f}" if a.get("superficie_ha") else "",
         a.get("canone", ""), CB]
        for i, a in enumerate(affitti)
    ]
    n_libere = max(4 - len(righe_affitti), 2)
    righe_affitti += [[str(len(righe_affitti) + i + 1), "", "", "", "", "", "", "", "", "", CB] for i in range(n_libere)]
    _tabella(pdf, ["#", "Protocollo AGEA", "Forma", "Proprietario / Controparte", "Comune", "Inizio", "Fine",
                   "N. part.", "Sup. (ha)", "Canone (EUR)", "Verif."],
             righe_affitti, [7, 30, 16, 30, 26, 15, 15, 12, 14, 16, 9])
    if not affitti:
        pdf.linea_liberi("Nessun contratto di affitto individuato nel fascicolo: inserire i contratti in essere "
                         "o scaduti nell'ultimo anno (protocollo, controparte, comuni, date, canone).")
    sup_affitto = sum(a["superficie_ha"] for a in affitti if a.get("forma", "").upper().startswith("AFFITTO"))
    sup_proprieta = sum(a["superficie_ha"] for a in affitti if a.get("forma", "").upper().startswith("PROPRIETA"))
    pdf.linea_checkbox(
        f"Conduzione: {CB} proprieta'   {CB} affitto   {CB} comodato   {CB} altra forma.   "
        "Contratti in scadenza nei prossimi 24 mesi (fattore di rischio continuita' produttiva): ______________________"
    )
    pdf.linea_liberi(f"Superficie totale in affitto {sup_affitto:.2f} ha; in proprieta' {sup_proprieta:.2f} ha; "
                     "canoni annui complessivi ________ EUR "
                     "(voce di costo rilevante per conto economico e cash flow del business plan).")

    # ------------------------------------------------------------------ SEZIONE C
    pdf.titolo_sezione("SEZIONE C - DATI ECONOMICO-FINANZIARI (da dichiarazioni e contabilita')")
    voci_ce = ["Ricavi / PLV dichiarata (EUR)", "Contributi PAC (EUR)", "Costi totali (EUR)",
               "EBITDA (EUR)", "Risultato netto (EUR)", "Posizione fiscale (debiti tributari)",
               "Posizione contributiva INPS (debiti)"]
    righe_ce = [[voce, "________", "________", "________", CB, CB] for voce in voci_ce]
    _tabella(pdf, ["Voce", "Anno -3", "Anno -2", "Anno -1", "Fonte", "Acquisito"],
             righe_ce, [56, 24, 24, 24, 36, 20])
    pdf.linea_checkbox(
        f"Documenti da acquisire: {CB} Dichiarazioni Redditi 3 anni   {CB} Bilanci/prospetti gestionali   "
        f"{CB} Ricevute versamenti IRPEF/IVA/INPS   {CB} Situazione AGEA (pagamenti e sanzioni)"
    )

    # ------------------------------------------------------------------ SEZIONE D
    pdf.titolo_sezione("SEZIONE D - SITUAZIONE DEBITORIA (da contratti, banche, CRIF)")
    pdf.sotto_titolo("D1 - Mutui e finanziamenti in essere")
    righe_mutui = [[""] * 7 + [CB] for _ in range(3)]
    _tabella(pdf, ["Banca", "Forma tecnica", "Importo orig. (EUR)", "Debito residuo (EUR)", "Tasso", "Rata (EUR) / frequenza", "Scadenza", "Consolidare?"],
             righe_mutui, [26, 26, 24, 24, 22, 30, 20, 16])
    pdf.linea_checkbox(
        f"Documenti: {CB} Contratti mutui   {CB} Delibere   {CB} Tabella ammortamento   {CB} Estratti conto 6-12 mesi"
    )
    pdf.sotto_titolo("D2 - Affidamenti e operativita'")
    righe_affidamenti = [[""] * 5 for _ in range(3)]
    _tabella(pdf, ["Banca", "Forma", "Affidamento (EUR)", "Utilizzato (EUR)", "Sconfini/ritardi ultimi 12 mesi"],
             righe_affidamenti, [40, 30, 34, 34, 52])
    pdf.sotto_titolo("D3 - Centrale Rischi")
    _tabella(
        pdf,
        ["Voce", "Valore", "Acquisito"],
        [
            ["Estratto CRIF (data)", "________", CB],
            ["Esposizione totale segnalata (EUR)", "________", CB],
            ["Posizioni in mora o pretese", "________", CB],
            ["Anomalie da chiarire", "________", CB],
            ["Cessioni del quinto / prestiti personali", "________", CB],
            ["Consenso al riscontro CRIF firmato", CB, CB],
        ],
        [90, 78, 18],
    )

    # ------------------------------------------------------------------ SEZIONE E
    pdf.titolo_sezione("SEZIONE E - OPERAZIONE RICHIESTA (dall'azienda)")
    _tabella(
        pdf,
        ["Voce", "Valore / opzioni"],
        [
            ["Motivazione", f"{CB} Liquidita' e consolidamento debiti   {CB} Sviluppo/investimento   {CB} Altra: ________"],
            ["Importo richiesto (EUR)", "________"],
            ["Destinazione della liquidita'", f"{CB} Rinegoziazione mutuo   {CB} Estinzione posizioni (elencare in D1)   "
                                              f"{CB} Investimento: ________   {CB} Circolante"],
            ["Investimento previsto (EUR) e descrizione", "________"],
            ["Garanzie disponibili", f"{CB} Terreni in proprieta' (~ ________ ha)   {CB} Fondo di garanzia ISMEA   "
                                     f"{CB} Altro: ________"],
            ["Agevolazioni gia' godute (PSR, ISMEA, ecc.)", "________"],
            ["Importo rata sostenibile dichiarata (EUR/mese)", "________"],
        ],
        [62, 128],
    )

    # ------------------------------------------------------------------ SEZIONE F (CHECK UP 2A.11.1)
    pdf.titolo_sezione("SEZIONE F - VISITA AZIENDALE E RACCOLTA INFORMAZIONI (Rapporto Tecnico Check Up 2A.11.1)")
    pdf.sotto_titolo("F1 - Preliminarmente alla visita sono state raccolte informazioni e dati utili a preparare la visita")
    pdf.linea_checkbox(f"F1.1 {CB} SI - Da:   {CB} 1.1.1 Fascicolo aziendale   {CB} 1.1.2 BDN   "
                       f"{CB} 1.1.3 altre fonti (specificare): ________________")
    pdf.linea_checkbox(f"F1.2 {CB} NO")
    pdf.sotto_titolo("F2 - Nel corso della visita e' stata eseguita un'esplorazione dell'azienda")
    pdf.linea_checkbox(
        f"F2.1 {CB} SI - con particolare riguardo a:   {CB} fabbricati   {CB} impianti di produzione   "
        f"{CB} corpi aziendali   {CB} parco macchine   {CB} altro (specificare): ________________"
    )
    pdf.sotto_titolo("F3 - Esplorazione non eseguita perche':")
    pdf.linea_checkbox(
        f"{CB} gia' realizzata in precedenti visite   {CB} sara' realizzata nelle successive visite   "
        f"{CB} situazione azienda gia' conosciuta dal consulente   {CB} dati fascicolo/banche dati sufficienti   "
        f"{CB} altra motivazione: ________________"
    )
    pdf.sotto_titolo("F4 - Alla data attuale la compilazione del Bilancio Semplificato (BS) e':")
    pdf.linea_checkbox(f"{CB} in corso di stesura   {CB} completata")

    quadri_bs = [
        "Dati azienda", "Conduttore/i", "Terreni", "Piantagioni", "Fabbricati e manufatti",
        "Macchine e attrezzature", "Crediti", "Cassa e conto corrente", "Debiti di funzionamento",
        "Debiti di finanziamento", "Quote, diritti immateriali, Brevetti, Marchi", "Allevamenti",
        "Colture erbacee", "Manodopera familiare, dipendente ed avventizia", "Produzioni",
        "Dettaglio contributi", "Attivita' connesse e Altri ricavi aziendali",
    ]
    pdf.sotto_titolo("F5 - Quadri del BS illustrati dal consulente con dati raccolti presso banche dati e archivi")
    for i in range(0, len(quadri_bs), 2):
        riga = ""
        for j in (i, i + 1):
            if j < len(quadri_bs):
                riga += f"{CB} 5.{j + 1} {quadri_bs[j]}    "
        pdf.linea_checkbox(riga)
    pdf.linea_checkbox(f"{CB} 5.18 Nessuna, non sono state raccolte informazioni utili al BS    "
                       f"{CB} 5.19 Nessuna, illustrazione avvenuta durante la precedente visita")
    pdf.sotto_titolo("F6 - Quadri del BS per i quali l'imprenditore ha fornito informazioni e dati")
    for i in range(0, len(quadri_bs), 2):
        riga = ""
        for j in (i, i + 1):
            if j < len(quadri_bs):
                riga += f"{CB} 6.{j + 1} {quadri_bs[j]}    "
        pdf.linea_checkbox(riga)
    pdf.linea_checkbox(f"{CB} 6.18 Nessuno, dati del consulente esaustivi e corretti    "
                       f"{CB} 6.19 Nessuno, forniti esaurientemente durante la precedente visita")
    pdf.sotto_titolo("F7 - Documenti di sintesi del BS esaminati con l'agricoltore")
    pdf.linea_checkbox(
        f"{CB} scheda conto economico   {CB} scheda stato patrimoniale   "
        f"{CB} scheda riassuntiva indici di bilancio   {CB} nessuno, BS non ancora completato"
    )

    # ------------------------------------------------------------------ SEZIONE G (INDICI)
    pdf.titolo_sezione("SEZIONE G - INDICI TECNICI, PATRIMONIALI, ECONOMICI E DI REDDITIVITA' DEL BS")
    pdf.linea_liberi("Indicare il valore dell'indice e barrare con X se l'indice e' inferiore (<) o superiore (>) al gruppo "
                     "di riferimento. Per gli indici significativi descrivere in sintesi l'interpretazione del dato, "
                     "le criticita' e/o le opportunita'.")
    indici = [
        ("8.1 - INDICI TECNICI", [
            ("8.1.1 SAU/ULT", "grado di intensivizzazione della terra"),
            ("8.1.2 SATP/SAT", "incidenza dei terreni in proprieta'"),
            ("8.1.3 OLT/SAU", "intensita' del lavoro"),
            ("8.1.4 UBA/ULT", "grado intensita' zootecnica"),
            ("8.1.5 UBA/SAU", "carico bestiame"),
            ("8.1.6 SAF/SAU", "disponibilita' foraggera"),
            ("8.1.7 ULF/ULT", "incidenza manodopera familiare"),
            ("8.1.8 KW/SAU", "grado di meccanizzazione dei terreni"),
            ("8.1.9 KW/ULT", "intensita' di meccanizzazione"),
        ]),
        ("8.2 - INDICI PATRIMONIALI", [
            ("8.2.1 KF/ULT", "capitalizzazione fondiaria del lavoro"),
            ("8.2.2 KF/SAU", "intensita' fondiaria"),
            ("8.2.3 KA/VA", "indice efficienza del capitale agrario"),
            ("8.2.4 KA/SAU", "intensita' agraria"),
            ("8.2.5 KM/SAU", "livello di meccanizzazione"),
        ]),
        ("8.3 - INDICI ECONOMICI", [
            ("8.3.1 RTA/ULT", "produttivita' lorda del lavoro"),
            ("8.3.2 PLV/SAU", "produttivita' lorda della terra"),
            ("8.3.3 RTA/KFIX", "efficienza del capitale fisso"),
            ("8.3.4 CC/RTA", "incidenza dei costi diretti"),
            ("8.3.5 CP/RTA", "incidenza dei costi fissi"),
            ("8.3.6 VA/SAU", "produttivita' netta della terra"),
            ("8.3.7 VA/KA", "efficienza del capitale agrario"),
        ]),
        ("8.4 - INDICI REDDITIVITA'", [
            ("8.4.1 VA/ULT", "rendimento del lavoro aziendale"),
            ("8.4.2 PN/RTA", "redditivita' dei ricavi aziendali"),
            ("8.4.3 RO/ULT", "redditivita' netta del lavoro aziendale"),
            ("8.4.4 RO/ULF", "redditivita' netta del lavoro familiare"),
            ("8.4.5 RO/SAU", "redditivita' netta della terra"),
        ]),
    ]
    larghezze_indici = [24, 78, 26, 26, 26]
    for blocco, voci_indici in indici:
        pdf.sotto_titolo(blocco)
        _tabella(pdf, ["Indice", "Significato", "Valore", "< Gruppo rif.", "> Gruppo rif."],
                 [[nome, significato, "________", CB, CB] for nome, significato in voci_indici],
                 larghezze_indici)

    # ------------------------------------------------------------------ SEZIONE H (CRITICITA')
    pdf.titolo_sezione("SEZIONE H - ANALISI DELLE CRITICITA' INDIVIDUATE E DELLE OPPORTUNITA' DA SVILUPPARE")
    for n in range(1, 4):
        pdf.riga_campo(f"Criticita' {n}", "____________________________________________________", larghezza_etichetta=32)
    for n in range(1, 4):
        pdf.riga_campo(f"Opportunita' {n}", "____________________________________________________", larghezza_etichetta=32)

    # ------------------------------------------------------------------ SEZIONE I (VALIDAZIONE)
    pdf.titolo_sezione("SEZIONE I - VALIDAZIONE E FIRME")
    _tabella(
        pdf,
        ["Ruolo", "Nome", "Data", "Firma"],
        [
            ["Titolare azienda", "________________", "____/____/____", "________________"],
            ["Consulente", nome_consulente or "________________", "____/____/____", "________________"],
        ],
        [40, 60, 40, 50],
    )
    pdf.riga_campo("Luogo e data", "________________________________", larghezza_etichetta=32)
    pdf.linea_checkbox(
        f"Checklist di consegna: {CB} Sezioni A-B verificate   {CB} Sezione C completata (3 anni)   "
        f"{CB} Sezione D completata (CRIF + contratti)   {CB} Sezione E compilata   "
        f"{CB} Check up 2A.11.1 compilato   {CB} Scheda scansionata/caricata con i documenti di supporto"
    )
    pdf.linea_liberi("Al ricevimento della scheda compilata viene elaborato il dossier completo: Report Centrale Rischi e "
                     "Rating, Business Plan bancabile a 5 anni (DSCR e cash flow) e Roadmap finanziaria.")

    pdf.output(out_path)
    return out_path
