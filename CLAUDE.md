# CLAUDE.md — Luceroteka (`web/library`)

Personal library app: books + loans. **One self-contained HTML file** (`library.html`) that the user opens by double-click on a PC or phone. No build, no dependencies, no network, no server. UI is in **Spanish**. The root `CLAUDE.md` applies (Android/iOS rules there do not; this is a web-only project outside `android/` and `ios/`).

## Product requirements (from the user)
- List of books, add book, loans with status **Prestado / Devuelto / Retrasado**, loan date, expected return date and actual return date.
- Portable and local: all data stays on the user's machine. They currently use Excel and dislike it, so CSV import/export is a first-class feature.
- Must work well on a **phone** (user tests from the phone's file viewer) and on a **PC**.
- Library may hold **hundreds of books**: never use a `<select>` or a long list for choosing a book.

## Architecture (all in `library.html`)
- Plain JS, no framework. State is one object `db = { books: [], loans: [], readers: [] }`; `save()` persists it, `render()` redraws everything.
  - Book: `{ id, title, author, collection, note }` (`collection` optional)
  - Reader: `{ id, name, course }` (`course` optional). Linked to loans **by name** (`norm(l.who)`), `who` stays plain text in the loan. `ensureReader`/`ensureReaders` auto-create readers (on load, loan save, CSV import).
  - Loan: `{ id, bookId, who, date, due, returned|null }` (dates are `YYYY-MM-DD` strings)
- **Status is computed, never stored** (`status(l)`): `returned` if `l.returned`, else `late` if `l.due < today()`, else `loaned`. Labels in `LABEL`.
- A book with an open loan (`activeLoan`) cannot be lent again or deleted.
- Date helpers use **local** dates (`ymd`, `today`, `addDays`, `daysBetween` at noon) — do not use `toISOString()` for "today" (timezone bug).

## Storage
1. `localStorage` key `library.v1` (always; per browser + file location).
2. Optional **File System Access API** (Chrome/Edge desktop only): "Nuevo archivo de datos" / "Sincronizar archivo" links a **CSV** file (same format as "Exportar todo"), handle kept in IndexedDB (`library-fs`); every `save()` rewrites it (debounced 250 ms, `writeFile`). On startup `loadFromHandle` **merges** the file into the browser data (`importText`, nothing is lost) and rewrites the file with the result. After a browser restart the permission may need one click: a banner offers "Reconectar". Not available in Firefox/Safari/phone viewers; there `library.html` shows a banner "Última copia hace N días" (>=7) with an "Exportar todo" button (`library.lastBackup`); `libros.html` has no backup banner (removed on purpose).
3. Manual CSV export ("Exportar todo") / import in the **⚙ Datos** sheet. There is no JSON backup anymore.
4. Duplicated books are allowed (several copies of the same title); books show a "duplicado" tag when title+author repeat. The CSV has an `ID` column (book id) so copies survive the round trip; without IDs (hand-written Excel) same-title rows become separate copies.

CSV columns: Título, Autor, Colección, Notas, Prestado a, Curso, Fecha préstamo, Devolución prevista, Fecha devolución, Estado, ID. Old CSVs (without Colección/Curso) still import (header-based). Readers without loans export as extra rows with empty Título. CSV: export has a `sep=,` first line + BOM so Excel opens it in any locale. Import (`importCSV`) auto-detects `,` `;` or tab, matches headers through `ALIASES` (English + Spanish, accent-insensitive via `norm`), accepts `YYYY-MM-DD` or day-first `DD/MM/YYYY`, creates missing books by title, and treats a file with a "who/Prestado a" column as loans. Add aliases there if the user's real Excel headers differ (we have not seen their sheet yet).

## UI decisions worth keeping
- **Tabs:** Libros / Préstamos / Lectores/as. All lists are **paginated** (`PAGE_SIZE` 25, `paginate(list,key)`, `goPage`; reset `PAGE[key]=0` on search/filter/sort). Loans default filter = `'open'` ("Sin devolver" = prestado + retrasado).
- **Auto-create:** a loan for a book title that doesn't exist (typed in `#lSearchBook`, "➕ Crear…" option or just submit) creates the book; a borrower name that doesn't exist creates the reader.
- **Idioma (es/gl):** `tr('texto en español', {vars})` traduce con el diccionario `GL`; el español es la clave. `setLang` / `applyLang`, guardado en `localStorage` `library.lang`. Texto nuevo → envolver con `tr()` y añadir su versión a `GL`. Los mensajes de estado de fichero usan `fstat(() => tr(...))` para retraducirse. El CSV exportado siempre en español (`LABEL_ES`).
- **No `alert/confirm/prompt`.** The phone's file viewer silently blocks them (this broke "Marcar devuelto" once). Use `dlgAlert`, `dlgConfirm` (Promise) and the bottom-sheet modal `openSheet/closeSheet`.
- Mobile = cards, floating **+** button (adds book or loan by active tab), bottom-sheet forms, 16px inputs (avoid iOS zoom), 44px touch targets.
- Desktop = **sortable tables** (`SORT`, `th`, `sortBy`) in `body.desk`. Header button **🖥 PC / 📱 Móvil** toggles (`toggleView`, stored in `localStorage` `library.view`); on a phone, PC mode sets the viewport to `width=1100` so the user can preview the desktop layout. Default = desktop when `screen.width >= 1000`.
- Loan form picks the book with a **search box** (`#lSearchBook`): shows nothing until typing, max 6 results, accent-insensitive over title/author/notes. Borrower input has a `<datalist>` of past borrowers.
- Light/dark follows `prefers-color-scheme` through CSS variables on `:root`.

## Testing
No test suite. Verify with Playwright (preinstalled; `require('playwright')`) against `file:///home/user/apps/web/library/library.html`:
- Mobile: `devices['Pixel 7']`; desktop: viewport 1440×900, `deviceScaleFactor: 2` for screenshots.
- Listen to `pageerror` and fail on any native `dialog` event.
- Seed quickly with `page.evaluate(d => { db = d; save(); render(); }, data)`.
- Check: no horizontal overflow on mobile (`scrollWidth > innerWidth`), return flow, CSV round-trip (semicolon + Spanish headers), reload persistence.

## Conventions
- Keep it a single file with no external assets or CDN links (must work offline from `file://`).
- All user-visible text in Spanish. Escape every interpolated string with `esc()`.
- Commit on the session branch and push; do not open PRs or subscribe to PR activity unless asked.

## Ideas not done yet
- Spreadsheet-like inline editing; choose visible columns; extra fields (category, ISBN as its own column).
- "Due soon" highlight, loan history per book/person, printable list.
- Table view is desktop only; phone always shows cards.

## `libros.html` (versión para casa)
Variante personal de `library.html` (mismas reglas: un solo fichero, sin dependencias, es/gl). Sin préstamos: `db = { books, readers, reads }`, read = `{ id, bookId, who, date }` (un libro puede leerlo varias personas; `who` opcional, texto, ligado a `readers` por nombre; `ensureReader` los da de alta solo). **Estado por lector/a** (no por libro): `db.states = [{ id, bookId, who, state: 'want'|'reading' }]` (uno por libro+lector, `setState`), «Leído» sale de `reads`. `whoStates(bookId)` da un estado por lector/a (si relee, manda «Leyendo»); un lector que no tocó el libro no aparece. Libro sin lecturas ni estados = «Sin estado» (antes «Pendiente»). Chips: Todos / Sin estado / Quiero leer / Leyendo / Leídos (un libro entra si algún lector/a tiene ese estado). Filtros de la lista (barra `.bfil`: buscador por título/colección/notas, sin autor; en PC una fila, en móvil buscador arriba): fechas de lectura (`BF`, `#bDates`, `bookRange`/`setBookF`; atajos compartidos con estadísticas vía `rangeOf`/`rangeChips`/`inRange`): solo cuentan las lecturas del periodo, así «Quiero leer/Leyendo» (sin fecha) no salen con fechas puestas. Autor (`#fAuthor`, texto con datalist de autores sueltos, coincide por parte del nombre; en la tabla, pulsar el autor filtra) y Lector/a (`#fWho`, select): con lector/a los estados cuentan solo para esa persona, «Todos» = sus libros y «Sin estado» = los que no tocó. Hoja «Lectura o estado» (`readSheet`): lector/a + estado (+ fecha si Leído); terminarlo quita su «Quiero leer/Leyendo». Al crear un libro se puede dar estado + lector/a. Claves de almacenamiento propias (`libros.*`). Libro = `{ id, title, author, collection, genre, lang, note }` (`genre` = Estilo, `lang` = Idioma; opcionales, con datalist de valores ya usados, columnas en tabla y tarjetas de estadísticas). CSV: Título, Autor, Colección, Estilo, Idioma, Estado, Notas, Lector, Fecha lectura, ID (una fila por lectura con Estado «Leído» y otra por estado «Quiero leer»/«Leyendo»; libro sin nada, una fila con Estado vacío; lectores sin nada en filas sin título). Import entiende Goodreads (`Exclusive Shelf` to-read/currently-reading, `Date Read` AAAA/MM/DD). Alias de import: Tipo/Género→Estilo, Serie→Colección, Fecha→Fecha lectura; al importar un libro que ya existe se rellenan Colección/Estilo/Idioma vacíos. **Fuente local `libros.csv`** (mismo formato, una fila por lectura, varios lectores): como `file://` no deja leer ficheros vecinos, `python3 csv-a-js.py libros.csv` genera `libros.js` (`window.LIBROS_FUENTES.push({ nombre, csv })`), que `libros.html` carga con `<script src="libros.js">`. `importSources()` lo importa al arrancar solo si su hash cambió (`localStorage` `libros.fuentes` = `{ nombre: { h, k } }`, `k` = claves título|lector|fecha de sus lecturas), así un borrado manual no reaparece hasta que el CSV cambie. El CSV manda sobre sus lecturas: una fila quitada del CSV borra esa lectura en la página (el libro queda, como Pendiente). Sin duplicados: una lectura por libro y lector. Si falta `libros.js` no pasa nada. Ambos están en el repo (público): solo llevan el nombre del lector. El primer contenido vino de la hoja de Drive «Libros Iván» (Tipo, Idioma, Serie, Título, Fecha) con Lector=Iván. Después se añadió la exportación de Goodreads (`goodreads_library_export.csv`, no está en el repo) con Lector=Sergio: título sin «(… Edition)», serie «(Serie, #n)» → Colección (variantes de Dragonlance → «Dragonlance»), estantes → Estilo, ISBN13 → Notas, to-read → Quiero leer, currently-reading → Leyendo; los leídos sin `Date Read` llevan 2000-01-01 (decisión del usuario). Al importar, un título sin autor se une al mismo título con autor (y se rellena el autor). Si una versión nueva del CSV ya no trae un libro (título corregido) y se queda sin lecturas ni estados, `importSources` lo borra. El formato anterior (una `Fecha lectura` por libro, sin Lector) sigue importándose, y los datos guardados con `book.read` se migran a `reads`.

### Estadísticas (ambas páginas) y Firebase (`libros.html`)
- `libros.html` no tiene las tarjetas «Estado de los libros» ni «Libros más leídos» (quitadas a petición).
- Filtros de estadísticas en `libros.html` (`STATF`, `statFilters`, `setStatF`, `statRange`): lector/a (`<select>`, son pocos), desde/hasta y atajos Todo / Este año / Año pasado / Últimos 12 meses. No se guardan. Siempre las mismas cajas (4 KPIs + 6 tarjetas) con o sin filtro; sin datos, la tarjeta dice «Sin datos todavía.». «Pendientes» es global (no depende del filtro).
- Sección 📊 con selector de vista **Rosca / Barras / Tabla** (`STATVIEW`, `setStatView`, `statCard`; se recuerda en `localStorage` `<página>.statview`). Los datos de cada tarjeta son los mismos (top 5 + «Otros»).
- `libros.html` puede sincronizar con **Firestore sin login** (⚙ Datos → Sincronización): un documento `libros/<código secreto>` = `{ data: JSON de db, rev }`; reglas recomendadas `allow get, create, update: if true` (sin `list`), así la seguridad es el código largo, que solo está en los dispositivos del usuario (la página no se publica). SDK `firebase-*-compat` cargado por CDN solo si hay configuración; sin red la app sigue en `localStorage`. Cambios en dos sitios se **unen** (`fbMerge`, un borrado puede reaparecer). Probado solo contra un mock de Firestore, no contra un proyecto real.

- Loans are editable (`editLoan`: borrower, dates, actual return; the book itself is not changeable). Click a row (PC) or the title (phone).
- No demo-data button on purpose. To try the app/stats, import `ejemplo.csv` (51 books, 15 readers with course, 150 loans; dates are absolute, generated 2026-11-28) from **⚙ Datos → Importar CSV**.
- Estadísticas de `library.html`: buscador de lector/a o libro (`statSearchInput`, `statPick`, `statDetail`) que muestra su ficha (KPIs, historial de préstamos editable al pulsar, gráficos propios). Los ejemplares del mismo título+autor se agrupan.
