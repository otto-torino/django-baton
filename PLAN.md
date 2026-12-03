# Baton 6 – modernizzazione completa di UI/UX dell'admin

Branch: `ui-modernization` (creato da `master` @ 6ef20b77, con `master` unito fino alla 5.13.2). **Solo locale: niente push, niente upstream.**
Commit per fase, messaggi di una sola riga senza body e senza trailer; il bundle compilato va in commit separati `chore(dist): …` come oggi.

## Contesto

Baton oggi è un tema "a posteriori": Django renderizza il suo admin con il suo CSS (`base.css`, `forms.css`, `changelists.css`, `dark_mode.css`… tutti ancora caricati), poi `baton.min.js` riscrive il DOM a runtime (Menu ricostruisce la griglia della pagina, Tabs sposta i fieldset nei pannelli, ChangeList sposta i filtri in un modal, Login clona gli input, Navbar ricostruisce `#user-tools` tre volte), con jQuery + Bootstrap 5 e uno SCSS iniettato da `style-loader`. Conseguenze:
- la pagina parte con `body { opacity: 0 }` + `.baton-startup-overlay` fino alla fine del JS; il menu arriva dopo una XHR (`onMenuReady` scatta dopo `onReady`);
- 151 `!important`, ~146 variabili `--bs-baton-*` in `baton/static/baton/css/root.css` (alcune invalide, come `darken()` in CSS puro), due sistemi di temi (`data-bs-theme` di Baton e `data-theme` di Django) sincronizzati male;
- `setTimeout` per aspettare select2/TinyMCE/SelectFilter, codice morto (`Template.js`, `Utils.js`, font MerriweatherSans, Font Awesome mai caricato), icone e font da CDN Google.

Obiettivo: una nuova major (Baton 6) con lo stile di **GitHub** (il design system Primer: neutri, bordi sottili, blu per link e selezione, verde per l'azione primaria, alta densità; in scuro la variante "dimmed"; scelto il 2026-11-27 al posto della prima direzione "SaaS minimale"), costruita su **Tailwind**, con libertà totale su config/classi/API, e quattro aree di UX nuove: **command palette ⌘K**, **changelist moderna**, **changeform moderno**, **dashboard e navigazione** ripensate.

## Scelte architetturali

1. **Markup lato server, non riscritto dal JS.** Abbandoniamo il principio "nessun template override": Baton sovrascrive i template admin (`base.html`, `base_site.html`, `index.html`, `change_list.html`, `change_list_results.html`, `search_form.html`, `pagination.html`, `actions.html`, `filter.html`, `date_hierarchy.html`, `change_form.html`, `fieldset.html`, `submit_line.html`, `edit_inline/stacked.html` e `tabular.html`, `login.html`, `delete_confirmation.html`, `object_history.html`, `popup_response`…) con classi Tailwind già nel markup. Il JS diventa solo comportamento (progressive enhancement): niente overlay di startup, niente FOUC, niente spostamento di nodi. Versione minima: **Django 6.1** (deciso il 2026-11-30, al posto di 5.2 LTS): Baton 6 segue solo il markup di Django 6.1, chi è su versioni precedenti resta su Baton 5.
2. **Tailwind v4 + Vite.** Config CSS-first (`@theme` con token in oklch), `@source` su `baton/templates/**` e sui sorgenti JS. Vite (con `@tailwindcss/vite`) sostituisce webpack + sass + style-loader e produce `dist/baton.css` (caricato via `<link>`, quindi CSP-pulito senza `__webpack_nonce__`) e `dist/baton.js` (ES module). Lo SCSS sparisce del tutto.
3. **Niente Bootstrap, niente jQuery nel codice Baton.** Componenti nativi: `<dialog>` per modal/drawer/palette, Popover API + piccolo helper di posizionamento per dropdown e tooltip, tab e accordion in vanilla JS con ARIA corretto. Il JS è organizzato in piccoli "controller" agganciati via `data-baton-*` (`data-baton-controller="changelist-filters"`), riavviabili su `formset:added`. jQuery resta solo dove lo porta Django (`django.jQuery` per select2/autocomplete), che non tocchiamo.
4. **Livello di compatibilità per le pagine di terze parti.** import-export, filer, mptt, admindocs e i template custom degli utenti usano le classi classiche di Django (`.module`, `.button`, `.form-row`, `.aligned`, `.submit-row`, `.object-tools`, `ul.messagelist`, `#changelist`). Non carichiamo più i CSS di Django tranne quelli dei widget (`widgets.css`, `autocomplete.css`, restilizzati); un file `compat.css` dentro `@layer components` riveste quelle classi con `@apply` nel nuovo design. Preflight di Tailwind sta in `@layer base`, quindi qualsiasi CSS non in layer vince senza `!important`.
5. **Icone e font self-hosted.** Lucide come sprite SVG (`{% baton_icon "name" %}` lato template, helper `icon()` lato JS) al posto di Material Symbols da CDN; font di sistema come GitHub (nessun font da scaricare). Niente richieste a Google (anche un tema GDPR).
6. **Menu calcolato in Python e renderizzato nel template.** La logica di `GetAppListJsonView` (`baton/views.py`: voci title/app/model/free, `perms`, `apps`, `re`, `default_open`) viene estratta in una funzione riusabile (`baton/menu.py`) e usata da un tag nel `base.html`; lo stesso dato, serializzato con `json_script`, alimenta la command palette. L'endpoint JSON resta per chi lo usa, ma non serve più al boot.

## Design system

- **Token** (`src/styles/theme.css`, `@theme`): i valori di Primer (light e dark dimmed): `--baton-primary` verde per l'azione principale, `--baton-accent`/`--baton-link` blu per link, focus e selezione, colori semantici (success/warning/danger/info), radius 6px, ombre leggere, controlli da 32px in due densità (`comfortable`, `compact`), font di sistema 14px, `tabular-nums` nelle tabelle.
- **Componenti come Primer:** Button, TextInput, Counter (`b-badge`), Label (`b-tag`), Box (`b-card`, `b-card-header`), ActionList (`b-menu-item`), Overlay (`b-panel`), UnderlineNav per le tab, nav laterale con la barra blu sulla voce attiva.
- **Tema chiaro/scuro/sistema** con un unico attributo `html[data-theme]` (lo stesso di Django, così anche i widget di Django lo seguono), script inline anti-flash in `base.html` come oggi, toggle a tre stati.
- **Personalizzazione**: ~20 variabili CSS pubbliche (`--baton-accent`, `--baton-radius`, `--baton-sidebar-bg`, …) al posto delle 146. `BatonTheme` diventa strutturato (accento, radius, densità, font + campo CSS extra opzionale) con anteprima; `BATON['THEME']` per lo stesso in settings.
- **Componenti di base** (partial template + classi): button (primary/secondary/ghost/danger, sm/md), input/select/textarea/checkbox/switch, badge, card, tabella, dropdown, dialog, drawer, toast, tooltip, empty state, skeleton, kbd. Una pagina "styleguide" nascosta nella testapp per rivederli tutti insieme in chiaro e scuro.

## Fasi

**Ordine di esecuzione** (aggiornato il 2026-11-27): l'admin deve restare usabile a ogni passo, quindi dopo la Fase 0 vengono prima le pagine di lavoro, poi la navigazione: 0 → 3 (changelist) → 4 (changeform e inline) → 1 (shell e navigazione) → 2 (command palette) → 5 → 6 → 7.

Stato (2026-12-01): Fasi 0–7 completate (Baton 6 richiede Django 6.1): traduzioni (it, es, fa), accessibilità (contrasto AA, ARIA, RTL), BatonTheme strutturato con anteprima, selettori di modelli e oggetti nei breadcrumbs, README e docs riscritti per Baton 6 con screenshot nuovi.

Stato (2026-12-02): pronta la **6.0.0b1** (solo locale, nessun tag). Dopo le fasi: `master` (5.13.0–5.13.2) unito nel branch, con il catalogo dei modelli di Baton AI portato nella nuova UI (avvisi sotto il titolo lato server, pulsanti nascosti per le funzionalità senza modello); riepilogo dei campi con errori nel changeform; elenco delle scorciatoie con `?`; widget del progetto nella dashboard (`baton/dashboard.html`); `{% baton_ai_stats %}` riscritto lato server (svg, niente chart.js da CDN).

Stato (2026-12-03): `master` unito fino alla **5.14.0** (le tab Analytics e AI della dashboard, già portate a parte nel branch). Completate le ultime voci del piano: intestazione delle colonne sticky nella changelist (quando la tabella sta in larghezza; una tabella più larga scorre di lato, senza), scorciatoie in dashboard ("Aggiungi …" per i modelli a cui l'utente ha aggiunto di recente; le pagine fissate no, sono già nella sidebar). Tutte le voci delle fasi 0–7 sono fatte, rimandate o decise diversamente (sotto).

**Deciso diversamente dal piano:**
- barra di salvataggio del changeform: tutti i pulsanti in fila, non "Salva + menu con gli altri" (commit 43bb9598);
- cambio lingua nel footer, non nel menu utente;
- attività recenti della dashboard come colonna laterale compatta, non come timeline (commit 48dced2b).

**Rimandato dopo la 6.0** (deciso il 2026-12-02):
- indice laterale delle sezioni con scrollspy nel changeform: si sovrappone alle tab; semmai da valutare come layout automatico per i form lunghi *senza* tab;
- scelta della densità nella toolbar della changelist: la densità è già nel tema (`BatonTheme`, `BATON['THEME']['DENSITY']`);
- `g` + lettera per i preferiti: poco scopribile, la palette copre lo stesso bisogno;
- pagina "styleguide" nella testapp: serve solo allo sviluppo.

**Due versioni in parallelo:** al merge della 6 su `master`, un branch `5.x` dall'ultimo tag della 5 (oggi 5.14.0) per la manutenzione (tag 5.x.y da lì; la worktree `../django-baton-5`); i fix comuni vanno fatti su entrambi (cherry-pick per il Python, a mano per JS e template).

### Fase 0 – Fondamenta
- Vite + Tailwind v4 in `baton/static/baton/app/` (rimozione di webpack, sass, babel, bootstrap, jquery, style-loader dal `package.json`; ESLint flat config aggiornato). Dev server Vite con lo stesso flusso di `npm run dev` (Vite + `runserver`).
- Token, font e sprite di icone; `base.html`/`base_site.html` nuovi che caricano `baton.css` + `baton.js` con nonce e non estendono più i CSS di Django.
- Pulizia del codice morto: `Template.js`, `Utils.js`, font inutilizzati, `_root.scss` duplicato, `root.css`.
- File `MIGRATION.md` nel repo, aggiornato a ogni fase con ogni cambio incompatibile (chiavi config, classi, eventi, API JS).

### Fase 1 – Shell e navigazione
- Layout come GitHub: **header a tutta larghezza** in alto, di un colore più intenso del resto (brand, breadcrumbs come contesto, ricerca ⌘K, avatar con il menu utente a destra); sotto, **sidebar** sticky con il menu e in fondo il pulsante **"Collapse sidebar"** (rail di icone); **footer a tutta larghezza** dopo il contenuto, sotto la viewport; su mobile la sidebar diventa un drawer aperto dal pulsante nell'header.
- Sidebar: gruppi (voci `title`) come sezioni con intestazione piccola, voci con icona, sottomenu espandibili, stato attivo chiaro, **rail a icone** collassata (stato in localStorage) con tooltip e flyout, **Preferiti** (pin di un modello o di una pagina, in localStorage) e **Recenti** (ultimi oggetti visitati).
- Area utente: avatar con iniziali (Gravatar opzionale), menu con tema, lingua, cambio password, logout (POST corretto, senza il finto `<a>` di oggi).
- Toast (riscrittura di `Messages.js` con lo stesso `Baton.notify(level, message)`), messaggi inline come banner quando non sono toast.

### Fase 2 – Command palette (⌘K / Ctrl+K)
- `<dialog>` con input, risultati raggruppati e navigazione da tastiera, ricerca fuzzy lato client.
- Sorgenti: modelli visibili (vai alla lista), "Aggiungi <modello>" se c'è il permesso di add, preferiti e recenti, comandi (tema, lingua, logout, vai al sito), e il `SEARCH_FIELD` esistente come sorgente remota (debounce, risultati renderizzati come testo, non HTML: corregge l'XSS attuale di `Menu.js:291`).
- Estendibile: `Baton.palette.register({ id, group, label, icon, keywords, action | url })`.
- Altre scorciatoie: `/` per la ricerca della changelist, `g` + lettera per i preferiti, `?` per l'elenco delle scorciatoie.

### Fase 3 – Changelist
- Header: titolo + conteggio, pulsante "Aggiungi" primario, object tools come menu secondario.
- Toolbar sticky: ricerca (con tooltip dei campi cercati da `baton_search_fields`), pulsante Filtri con contatore, scelta colonne, densità, per-page.
- Filtri in un **drawer laterale** (sostituisce `CHANGELIST_FILTERS_IN_MODAL`/`ALWAYS_OPEN`/`FORM`: un'unica modalità con "Applica" e reset), filtri attivi come **chip rimovibili** sopra la tabella; supporto di `InputFilter`, `MultipleChoiceListFilter`, dropdown, rangefilter, `date_hierarchy` come chip/segmenti.
- Tabella: header sticky, righe hover, celle numeriche allineate a destra, `list_editable` con input compatti, attributi riga (`baton_cl_rows_attributes`) mappati su varianti di colore, colonne nascoste (`baton_cl_hidden_columns`), ordinamento drag (`BatonSortableMixin`, SortableJS resta).
- **Azioni bulk** in una barra flottante che compare quando ci sono righe selezionate ("3 selezionati · Azione ▾ · Esegui · Deseleziona").
- Empty state e stato "nessun risultato" con reset dei filtri; paginazione compatta.
- Include (`baton_cl_includes`, `baton_cl_filters_includes`, `baton_cl_object_tools_include`) resi direttamente nei punti giusti del template, non più tramite `<template>` + JS.

### Fase 4 – Changeform e inline
- Header: titolo oggetto, stato (nuovo/modificato), link Storia e "Vedi sul sito", object tools; con molte sezioni, **navigazione tra sezioni** (indice laterale con scrollspy) come alternativa alle tab.
- Fieldset come card con titolo e descrizione; righe a 1–2 colonne a seconda del campo (multi-field row di Django), label sopra il campo, help text sotto, campi obbligatori marcati.
- Tab: stessa semantica di classi (`baton-tabs-init`, `baton-tab-fs-*`, `baton-tab-inline-*`, `baton-tab-group-*`, `order-N`) ma rese dal template `change_form.html`, non spostando nodi; deep link nell'hash; badge di errore sulle tab che ne contengono.
- **Barra di salvataggio sticky** in basso: indicatore "modifiche non salvate" (sostituisce il `beforeunload` cieco), Salva primario, gli altri pulsanti in un menu, Elimina separato; ⌘S per salvare.
- Errori: riepilogo in alto con link ai campi, campi evidenziati, focus sul primo errore.
- Widget restilizzati: date/time (calendario di Django rivestito), `filter_horizontal`, autocomplete/select2, file e immagini con anteprima, contatore parole/caratteri delle textarea.
- Inline: porting di `Inlines.js` (è già il codice più moderno: card impilabili, menu riga, drag, delete/undo) al nuovo design; `collapse-entry`/`expand-first` mantenuti.
- Include di form (`baton_form_includes` top/bottom/above/below/right, `baton_form_object_tools_include`) resi lato template.
- **Campi tradotti affiancati** (django-modeltranslation): le versioni di uno stesso campo in lingue diverse (`title_en`, `title_it`…) stanno nella stessa riga, una colonna per lingua, con la lingua indicata accanto all'etichetta. Il raggruppamento avviene lato server nel rendering del fieldset, riconoscendo i campi tradotti dal registro di modeltranslation (se installato) e lasciando intatti nomi e id dei campi; sotto una certa larghezza le colonne vanno a capo. Disattivabile con un'opzione di `BATON` (attivo di default). Vale anche per i campi tradotti negli inline stacked.
- **Icone sulle tab, opzionali**: un'icona Lucide accanto al titolo di una tab, indicata dal ModelAdmin con un attributo (es. `baton_tab_icons = {"main-tab": "file-text", "fs-content": "newspaper", "inline-attachments": "paperclip"}`, con le stesse chiavi delle tab), oppure con una classe sul fieldset della tab (`tab-icon-NAME`). Senza indicazioni, le tab restano solo testo.

### Fase 5 – Dashboard e pagine secondarie
- Dashboard: saluto e scorciatoie (preferiti + "aggiungi" rapidi), griglia delle app come card con i modelli, attività recente come timeline con link agli oggetti; blocco sostituibile da un template del progetto (`baton/dashboard.html`) per chi vuole widget propri.
- Login (split layout con `LOGIN_SPLASH`, mostra/nascondi password), logout, cambio password, conferma eliminazione (riepilogo degli oggetti collegati in modo leggibile), storia dell'oggetto, admindocs, popup (`_popup`) senza shell.

### Fase 6 – AI e immagini
- Porting di `AI.js` (1204 righe) e `ImageInput.js` sui nuovi dialog/toast: niente `alert()`, niente HTML interpolato non escapato (diff delle correzioni compreso), azioni AI come pulsanti nel footer del campo, focal point dell'immagine senza stili inline.
- Mantenere il contratto degli editor adapter (`Baton.AI.registerEditorAdapter`, `getFooter`/`getWidget`) e l'API Python (`baton_summarize_fields`, `baton_vision_fields`, `baton_tag_suggestion_fields`, `BatonAiImageField`), che non hanno motivo di cambiare.

### Fase 7 – Rifinitura
- Accessibilità: contrasto AA in entrambi i temi, focus visibile, ARIA su tab/menu/dialog, `prefers-reduced-motion`, RTL (oggi via `rtl.css` + `rtl.js`; con Tailwind usare proprietà logiche `ms-`/`me-`/`ps-`).
- `BatonTheme` strutturato + `BATON['THEME']`, docs (`README.md`, `docs/*.rst`), screenshot nuovi in `docs/screenshots/`, `MIGRATION.md` completo, `i18n.js` (it/es/fa) aggiornato con le nuove stringhe.

## API pubblica dopo il refactor

Si tiene ciò che è utile e costa poco, il resto si documenta in `MIGRATION.md`:
- **Resta:** `window.Baton` con `Dispatcher` e gli eventi `onReady`, `onMenuReady`, `onTabsReady`, `onTabChanged` (ora con dati), `Modal` (ricostruito su `<dialog>`, stessa interfaccia di base), `notify`, `AI`, `detectPageHook`, `page()`, `translations`, le chiavi `BATON` per testi e AI, `MENU` (con icone Lucide), `SEARCH_FIELD`, le classi dei fieldset per le tab e per gli inline, gli attributi ModelAdmin `baton_*`.
- **Cambia o sparisce:** `Baton.jQuery` e `window.bootstrap`, `onNavbarReady`, le classi Bootstrap nel markup, le variabili `--bs-baton-*`, `CHANGELIST_FILTERS_*` (un'unica modalità drawer), `COLLAPSABLE_USER_AREA`, `MENU_ALWAYS_COLLAPSED` (diventa la preferenza della rail), `GRAVATAR_*` (opzionale), le icone Material.

## Bug trovati sul codice attuale (valgono anche su `master`)

Da sistemare a parte su `master`, se vuoi, perché il nuovo branch li elimina riscrivendo: `i18n.js:339` (confronto con la stringa `'undefined'`), `Menu.js:222` (`this.t` non è una funzione), `Navbar.js:69` (`$('hmtl')`), `ChangeList.js:430` (`onSubmit` su jQuery), XSS nei risultati di `SEARCH_FIELD` (`Menu.js:291`) e nelle icone del menu, `root.css` con `darken()`/`lighten()` non validi, submit row fissa sovrapposta alla sidebar tra lg e xl (`_placeholders.scss:1131`), `multiple_choice_filter.html` con markup rotto, `console.log` in `AI.js:231`, e tre test e2e che la CI non esegue (`test_e2e_notify`, `test_e2e_cl_sortable`, `test_e2e_tabular_inline`).

## Verifica

- A ogni fase: `npm run build` (Vite) e `npm run lint` in `baton/static/baton/app/`, `PYTHONPATH=. mypy` dalla root (il nuovo Python in `baton/`, come `baton/menu.py`, va tipizzato), test non-e2e da `testapp/app`.
- **Test e2e:** la suite Playwright attuale fissa selettori, pixel (rail da 72px, padding h1 16px) e testi Bootstrap/Material, quindi verrà riscritta area per area insieme alla fase che la riguarda, usando ruoli/label ARIA e `data-testid` al posto di classi di stile. Ogni fase chiude con i suoi e2e verdi (shell+menu, palette, changelist, changeform+inline+tab, dashboard/login, AI, CSP); i tre test fuori dalla CI vanno aggiunti alla lista.
- **Revisione visiva:** uno script Playwright nella testapp che salva screenshot delle pagine chiave (dashboard, changelist con filtri attivi e selezione, changeform con tab ed errori, inline, login, palette aperta) in chiaro/scuro e desktop/mobile nello scratchpad, da guardare a ogni fase.
- Prova manuale con `npm run dev` sulla testapp: le pagine di import-export, mptt e admindocs devono risultare coerenti grazie al livello di compatibilità, e la pagina CSP (`test_e2e_csp`) senza violazioni.
