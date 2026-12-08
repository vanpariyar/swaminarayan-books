---
name: gujarati-scripture-pdf-to-hextra
description: >-
  Convert Gujarati scripture PDFs (including legacy non-Unicode Bhasha Bharati /
  GopikaTwo / AlokTwo / AjantaTwo and Shree-Lipi SHREE-GUJ7 / SHREE-DEV7 fonts)
  into bilingual Hugo Hextra book sections with one Adhyay/Prakaran per article
  in both Gujarati Unicode and Romanized IAST English transliteration, plus
  book-scoped FlexSearch indexing. Use when the user provides a PDF of a
  Swaminarayan or Gujarati scripture to add to this Hextra library.
---

# Gujarati Scripture PDF to Hextra

Use this workflow whenever adding a new Gujarati scripture PDF to this Hugo
Hextra repository (`content/gj/<book>/` and `content/en/<book>/`).

## Prerequisites & Tools

- Poppler utilities (`pdfinfo`, `pdffonts`, `pdftohtml`, `pdftoppm`)
- `python3`
- Node dependencies & Hugo Extended `>= 0.146.0` (`npm run build`, `npm test`)

> Note: If the source PDF is outside the workspace (for example in `~/Downloads`),
> run `pdffonts`, `pdftohtml`, and `pdftoppm` with `BypassSandbox: true` to export
> the XML into scratch or `/tmp`, then process the XML inside the sandbox.

## Step 1: Inspect the PDF Encoding & Structure

1. Check page count and embedded fonts:
   ```bash
   pdfinfo /path/to/book.pdf
   pdffonts /path/to/book.pdf
   ```
2. Determine the encoding:
   - **Legacy Bhasha Bharati / GopikaTwo** (`BBharatiGopikaTwo`, `BBharatiAlokTwo`,
     `BBharatiAjantaTwo`, `BBharatiAjubaTwo`, `B_Bharati05`, `B_BharatiSymbol10`):
     Supported directly by [scripts/bb_decoder.py](./scripts/bb_decoder.py) and [scripts/convert_pdf.py](./scripts/convert_pdf.py).
   - **Legacy Shree-Lipi (`SHREE-GUJ7-*` + `SHREE-DEV7-*`, e.g. CorelDRAW PDFs like Vachnamrut)**:
     Supported by [scripts/shree_decoder.py](./scripts/shree_decoder.py) (`decode_shree_guj7`, `decode_shree_dev7`) and [scripts/convert_vachnamrut.py](./scripts/convert_vachnamrut.py). Filter out CorelDRAW 2-up spread bleed outside `0 <= left < page_width`, sort spans on each line by `left`, and drop overlapping duplicate `0769` spans (`width <= 20`).
   - **Other legacy fonts or Unicode**: Extract XML first and inspect sample lines;
     extend or replace the decoder before generating articles.
3. Convert the PDF to coordinate-annotated XML:
   ```bash
   pdftohtml -xml -i /path/to/book.pdf /tmp/book.xml
   ```
4. Inspect the XML to find:
   - **Body start page** (`--start-page`): first page of Adhyay/Prakaran 1.
   - **TOC pages** (`--toc-start` .. `--toc-end`), if present, for chapter summaries.
   - **Header cutoff** (`top < 95` typically holds running page numbers and book/chapter headers).
   - **Chapter separator**: e.g. colophon spans in `AjantaTwo` (`ઇતિ ... પ્રકરણમ્ ॥N॥`) or heading regex (`અધ્યાય`, `પ્રકરણ`).
   - **Faux-bold overlays**: PageMaker often prints meter labels (like `સામેરી`, `પૂર્વછાયો`, `ચોપાઈ`) 4–5 times within 1–3 px; deduplicate spans with matching text at nearly identical `(top, left)` coordinates.

## Step 2: Check for Unmapped Glyphs & Anomalies

Before generating Markdown, scan the entire book XML using
[scripts/convert_pdf.py](./scripts/convert_pdf.py) with `--scan-only`:

```bash
python3 .agents/skills/gujarati-scripture-pdf-to-hextra/scripts/convert_pdf.py \
  --xml /tmp/book.xml \
  --start-page 49 \
  --scan-only
```

If any unmapped ASCII letters, symbols, or suspect matra combinations appear:
1. Render the offending page with `pdftoppm -png -r 120 -f <page> -l <page> /path/to/book.pdf /tmp/check_p<page>`.
2. View the PNG with `read_file` to verify the exact visual Gujarati glyph/conjunct.
3. Add the mapping to [scripts/bb_decoder.py](./scripts/bb_decoder.py) and re-run `--scan-only`.

## Step 3: Generate Gujarati & English (IAST) Articles

Run [scripts/convert_pdf.py](./scripts/convert_pdf.py) (for Bhasha Bharati PDFs) or [scripts/convert_vachnamrut.py](./scripts/convert_vachnamrut.py) (for Shree-Lipi multi-Prakaran Vachnamrut PDFs) to emit one Markdown file per
Adhyay/Prakaran/Vachnamrut in both `content/gj/<book-slug>/` and `content/en/<book-slug>/`:

```bash
python3 .agents/skills/gujarati-scripture-pdf-to-hextra/scripts/convert_pdf.py \
  --xml /tmp/book.xml \
  --book-slug <book-slug> \
  --title-gj "<Gujarati Title>" \
  --title-en "<English Title>" \
  --author-gj "<Author Gujarati>" \
  --author-en "<Author IAST>" \
  --start-page <start_page> \
  --toc-start <toc_start> \
  --toc-end <toc_end>
```

Conventions enforced by the generator (and required by `markdownlint` + Hextra):
- **Matching file slugs** (`prakran-001.md` or `adhyay-001.md` via `--unit-slug`) in both `content/gj/<book-slug>/` and `content/en/<book-slug>/` so Hextra's language switcher links directly between languages. Use `prakran-` when the scripture uses Prakrans directly (e.g. Bhakta Chintamani).
- **`_index.md`** sets `cascade: { type: docs }` so Hextra provides the left chapter sidebar, right TOC, breadcrumbs, and prev/next Adhyay pager.
- **`linkTitle`** uses short numbered labels (`૧. ...` / `1. ...`) and `weight: <n>` for numeric sidebar ordering.
- **Verse formatting**: Each numbered couplet/stanza is a paragraph with two trailing spaces (`  \n`) between half-lines, and closing colophons use blockquotes (`> *...*`) so `markdownlint` rule `MD036` passes.
- **IAST Transliteration** ([scripts/guj_to_iast.py](./scripts/guj_to_iast.py)): Uses standard diacritics (`ā, ī, ū, ṛ, ḷ, ṅ, ñ, ṇ, ṁ, ś, ṣ, ṭ, ḍ`), Gujarati final schwa deletion on multi-syllable non-conjunct words, `dev_word_to_iast` for embedded Devanagari Sanskrit shlokas (preserving final `a`), nasal assimilation, `|` / `||1||` verse delimiters, and proper-noun capitalization.

## Step 4: Wire Navigation & Search

1. Add the book to `menu.main` for both `gj` and `en` languages in [hugo.yaml](../../../../hugo.yaml).
2. Add a `<card>` link on [content/gj/_index.md](../../../../content/gj/_index.md) and [content/en/_index.md](../../../../content/en/_index.md).
3. Scoped per-book search ([assets/js/flexsearch.js](../../../../assets/js/flexsearch.js) + [layouts/_partials/components/search-dialog.html](../../../../layouts/_partials/components/search-dialog.html)) automatically discovers every top-level book under `site.Home.Sections.ByWeight`, builds `<lang>.<book-slug>.search-data.json`, and exposes a book-selector pill bar inside the search modal with plain-English ASCII matching (`normalize('NFD')` + phonetic normalization) alongside Gujarati `\u{0A80}-\u{0AFF}`.

## Step 5: Build & Verify

Run the full lint and production build:

```bash
npm test
npm run build
```

Then confirm:
- `public/<lang>.<book-slug>.search-data.min.*.json` exists and contains only that book's routes.
- The search modal renders the book selector bar and both Gujarati and English (ASCII and IAST) queries return hits in FlexSearch.
- Generated HTML pages in `public/<book-slug>/.../index.html` and `public/en/<book-slug>/.../index.html` cross-link via the language switcher.
