#!/usr/bin/env python3
"""Convert a Bhasha Bharati Gujarati scripture PDF XML into Hextra bilingual Markdown articles."""

import argparse
import os
import re
import xml.etree.ElementTree as ET

from bb_decoder import decode_bb
from guj_to_iast import GUJ_DIGITS, TO_GUJ_DIGITS, guj_to_iast


def clean_gujarati_typos(s: str) -> str:
    s = s.replace('ેે', 'ે').replace('ોે', 'ો').replace('ૃૃ', 'ૃ').replace('ુુ', 'ુ')
    s = s.replace('ાુ', 'ા').replace('ૈૈ', 'ૈ').replace('ૌૈૈ', 'ૌ')
    s = s.replace('સજીિંવાડે', 'સંજીવાડે')
    return re.sub(r'\s+', ' ', s).strip()


def parse_xml_pages(xml_path: str, header_top: int = 95, colophon_font: str = 'Ajanta'):
    tree = ET.parse(xml_path)
    root = tree.getroot()
    fmap = {}
    pages = {}
    for page in root.findall('page'):
        pnum = int(page.attrib['number'])
        for fs in page.findall('fontspec'):
            fmap[fs.attrib['id']] = fs.attrib['family']
        items = []
        for t in page.findall('text'):
            fam = fmap[t.attrib['font']]
            top = int(t.attrib['top'])
            left = int(t.attrib['left'])
            if 'Symbol' in fam or 'B_Bharati05' in fam or 'Kautilya' in fam:
                continue
            txt = ''.join(t.itertext())
            if not txt.strip():
                continue
            if txt.strip() == 'H' and top < 150:
                continue
            items.append((top, left, fam, txt))

        # Deduplicate faux-bold overlapping spans
        dedup = []
        for top, left, fam, txt in items:
            if any(abs(dt - top) <= 3 and abs(dl - left) <= 3 and dtxt.strip() == txt.strip()
                   for dt, dl, _, dtxt in dedup):
                continue
            dedup.append((top, left, fam, txt))

        dedup.sort(key=lambda x: (x[0], x[1]))
        lines = []
        for top, left, fam, txt in dedup:
            if lines and abs(lines[-1][0] - top) <= 6:
                lines[-1][1].append((left, fam, txt))
            else:
                lines.append([top, [(left, fam, txt)]])

        page_lines = []
        for top, spans in lines:
            spans.sort(key=lambda x: x[0])
            is_header = (top < header_top)
            is_colophon = any(colophon_font in s[1] for s in spans)
            is_final = any('Ajuba' in s[1] for s in spans)
            has_meter = (not is_header) and (not is_colophon) and any('Alok' in s[1] for s in spans)
            meter_text = ''
            body_text = ''
            if has_meter:
                meter_spans = [s for s in spans if 'Alok' in s[1]]
                other_spans = [s for s in spans if 'Alok' not in s[1]]
                meter_text = clean_gujarati_typos(decode_bb(' '.join(s[2].strip() for s in meter_spans)))
                body_text = clean_gujarati_typos(decode_bb(' '.join(s[2].strip() for s in other_spans)))
            full_raw = ' '.join(s[2].strip() for s in spans)
            dec = clean_gujarati_typos(decode_bb(full_raw))
            if dec:
                page_lines.append({
                    'pnum': pnum,
                    'top': top,
                    'is_header': is_header,
                    'is_colophon': is_colophon,
                    'is_final': is_final,
                    'has_meter': has_meter,
                    'meter_text': meter_text,
                    'body_text': body_text,
                    'text': dec,
                })
        pages[pnum] = page_lines
    return pages


def scan_anomalies(pages: dict, start_page: int) -> list:
    anomalies = []
    for pnum in sorted(pages):
        if pnum < start_page:
            continue
        for ln in pages[pnum]:
            if ln['is_header']:
                continue
            for m in re.finditer(r'[A-Za-z]|[\u0ABE-\u0ACC]{2,}|[\u0ACD][\u0ABE-\u0ACC]', ln['text']):
                anomalies.append((pnum, m.group(0), ln['text']))
    return anomalies


def extract_toc(pages: dict, toc_start: int, toc_end: int) -> dict:
    if toc_start <= 0 or toc_end < toc_start:
        return {}
    toc_raw = []
    for pnum in range(toc_start, toc_end + 1):
        for ln in pages.get(pnum, []):
            if ln['is_header']:
                continue
            t = ln['text']
            if t in ('વિષયાનુક્રમણિકા સમાપ્તા.', 'વિષયાનુક્રમણિકા') or t.startswith('અનુક્રમણિકા'):
                continue
            toc_raw.append(t)

    entries = {}
    curr_n = None
    buf = []
    for ln in toc_raw:
        m = re.match(r'^([૦-૯0-9]+)\.\s*(.*)$', ln)
        if m:
            if curr_n is not None:
                entries[curr_n] = ' '.join(buf)
            curr_n = int(m.group(1).translate(GUJ_DIGITS))
            buf = [m.group(2)]
        elif curr_n is not None:
            buf.append(ln)
    if curr_n is not None:
        entries[curr_n] = ' '.join(buf)

    for k, v in list(entries.items()):
        v = re.sub(r'\s*[૦-૯0-9]+\s*$', '', v).strip()
        v = re.sub(r'‘‘[^’]*’’', '', v)
        entries[k] = re.sub(r'\s+', ' ', v).strip()
    return entries


def split_prakarans(pages: dict, start_page: int, end_page: int) -> list:
    prakarans = []
    curr_lines = []
    in_colophon = False
    colophon_buf = []
    for pnum in range(start_page, end_page + 1):
        for ln in pages.get(pnum, []):
            if ln['is_header'] or ln['is_final']:
                continue
            if ln['is_colophon']:
                in_colophon = True
                colophon_buf.append(ln['text'])
            else:
                if in_colophon:
                    prakarans.append((curr_lines, ' '.join(colophon_buf)))
                    curr_lines = []
                    colophon_buf = []
                    in_colophon = False
                curr_lines.append(ln)
    if in_colophon or curr_lines:
        prakarans.append((curr_lines, ' '.join(colophon_buf)))
    return prakarans


def shorten(s: str, limit: int = 55) -> str:
    if len(s) <= limit:
        return s
    return s[:limit - 3].rsplit(' ', 1)[0] + '...'


def yaml_escape(s: str) -> str:
    return s.replace('\\', '\\\\').replace('"', '\\"')


def extract_short_title(colophon: str, num: int, toc_desc: str) -> str:
    m = re.search(r'મધ્યે\s+(.*?)\s*(?:એ\s*)?નામે', colophon)
    if m and m.group(1).strip():
        return m.group(1).strip()
    if toc_desc:
        first = re.split(r'[,.\u0964]', toc_desc)[0].strip()
        if first:
            return shorten(first, 60)
    return f'પ્રકરણ {str(num).translate(TO_GUJ_DIGITS)}'


def format_body(lines: list, is_english: bool) -> str:
    blocks = []
    curr_verse = []
    for ln in lines:
        if is_english:
            if ln['has_meter'] and ln['meter_text']:
                meter = guj_to_iast(ln['meter_text'])
                body = guj_to_iast(ln['body_text']) if ln['body_text'] else ''
                line_out = f'**{meter}** {body}' if body.startswith('-') else (f'**{meter}** - {body}' if body else f'**{meter}**')
            else:
                line_out = guj_to_iast(ln['text'])
        else:
            if ln['has_meter'] and ln['meter_text']:
                meter = ln['meter_text']
                body = ln['body_text']
                line_out = f'**{meter}** {body}' if body.startswith('-') else (f'**{meter}** - {body}' if body else f'**{meter}**')
            else:
                line_out = ln['text']

        curr_verse.append(line_out)
        if re.search(r'(?:॥|\|\|)\s*[૦-૯0-9]+\s*(?:॥|\|\|)\s*$', line_out):
            blocks.append('  \n'.join(curr_verse))
            curr_verse = []
    if curr_verse:
        blocks.append('  \n'.join(curr_verse))
    return '\n\n'.join(blocks)


def main():
    parser = argparse.ArgumentParser(description='Convert Bhasha Bharati PDF XML to bilingual Hextra Markdown.')
    parser.add_argument('--xml', required=True, help='Path to pdftohtml -xml output')
    parser.add_argument('--start-page', type=int, required=True, help='First PDF page of Adhyay 1')
    parser.add_argument('--end-page', type=int, default=0, help='Last PDF page (0 = last page in XML)')
    parser.add_argument('--toc-start', type=int, default=0, help='First PDF page of TOC')
    parser.add_argument('--toc-end', type=int, default=0, help='Last PDF page of TOC')
    parser.add_argument('--book-slug', default='book', help='Directory slug under content/<lang>/')
    parser.add_argument('--title-gj', default='ગ્રંથ', help='Gujarati book title')
    parser.add_argument('--title-en', default='Scripture', help='English book title')
    parser.add_argument('--author-gj', default='', help='Gujarati author attribution')
    parser.add_argument('--author-en', default='', help='English author attribution')
    parser.add_argument('--unit-slug', default='prakran', help='Filename prefix for chapters (e.g. prakran or adhyay)')
    parser.add_argument('--unit-label-gj', default='પ્રકરણ', help='Gujarati chapter unit label')
    parser.add_argument('--unit-label-en', default='Prakran', help='English chapter unit label')
    parser.add_argument('--repo-root', default='.', help='Hugo site root directory')
    parser.add_argument('--scan-only', action='store_true', help='Only scan for unmapped chars/anomalies')
    args = parser.parse_args()

    pages = parse_xml_pages(args.xml)
    max_page = max(pages) if pages else 0
    end_page = args.end_page or max_page

    anomalies = scan_anomalies(pages, args.start_page)
    print(f'Parsed {len(pages)} pages. Anomalies found: {len(anomalies)}')
    for p, g, line in anomalies[:25]:
        print(f'  p.{p} {repr(g)}: {line[:70]}')
    if args.scan_only:
        return

    toc = extract_toc(pages, args.toc_start, args.toc_end)
    prakarans = split_prakarans(pages, args.start_page, end_page)
    print(f'Extracted {len(prakarans)} chapters and {len(toc)} TOC entries.')

    gj_dir = os.path.join(args.repo_root, 'content', 'gj', args.book_slug)
    en_dir = os.path.join(args.repo_root, 'content', 'en', args.book_slug)
    os.makedirs(gj_dir, exist_ok=True)
    os.makedirs(en_dir, exist_ok=True)

    gj_rows, en_rows = [], []
    for idx, (lines, col) in enumerate(prakarans, 1):
        num_gj = str(idx).translate(TO_GUJ_DIGITS)
        toc_gj = toc.get(idx, '')
        toc_en = guj_to_iast(toc_gj) if toc_gj else ''
        short_gj = extract_short_title(col, idx, toc_gj)
        short_en = guj_to_iast(short_gj)
        if short_en:
            short_en = short_en[0].upper() + short_en[1:]

        slug = f'{args.unit_slug}-{idx:03d}'
        col_en = guj_to_iast(col) if col else ''

        gj_md = f'''---
title: "{yaml_escape(f'{args.unit_label_gj} {num_gj} | {short_gj}')}"
linkTitle: "{yaml_escape(f'{num_gj}. {shorten(short_gj, 48)}')}"
description: "{yaml_escape(toc_gj)}"
weight: {idx}
---

{format_body(lines, False)}
'''
        if col:
            gj_md += f'\n---\n\n> *{col}*\n'

        en_md = f'''---
title: "{yaml_escape(f'{args.unit_label_en} {idx} | {short_en}')}"
linkTitle: "{yaml_escape(f'{idx}. {shorten(short_en, 48)}')}"
description: "{yaml_escape(toc_en)}"
weight: {idx}
---

{format_body(lines, True)}
'''
        if col_en:
            en_md += f'\n---\n\n> *{col_en}*\n'

        with open(os.path.join(gj_dir, f'{slug}.md'), 'w', encoding='utf-8') as f:
            f.write(gj_md)
        with open(os.path.join(en_dir, f'{slug}.md'), 'w', encoding='utf-8') as f:
            f.write(en_md)

        gj_rows.append(f'| {num_gj} | [{short_gj}]({slug}/) | {shorten(toc_gj, 90)} |')
        en_rows.append(f'| {idx} | [{short_en}]({slug}/) | {shorten(toc_en, 90)} |')

    with open(os.path.join(gj_dir, '_index.md'), 'w', encoding='utf-8') as f:
        f.write(f'''---
title: "{yaml_escape(args.title_gj)}"
linkTitle: "{yaml_escape(args.title_gj)}"
description: "{yaml_escape(args.author_gj)}"
cascade:
  type: docs
---

| ક્રમ | પ્રકરણ | વિષય |
| --- | --- | --- |
{chr(10).join(gj_rows)}
''')

    with open(os.path.join(en_dir, '_index.md'), 'w', encoding='utf-8') as f:
        f.write(f'''---
title: "{yaml_escape(args.title_en)}"
linkTitle: "{yaml_escape(args.title_en)}"
description: "{yaml_escape(args.author_en)}"
cascade:
  type: docs
---

| # | {args.unit_label_en} | Summary |
| --- | --- | --- |
{chr(10).join(en_rows)}
''')

    print(f'Wrote {len(prakarans)} chapters to {gj_dir} and {en_dir}')


if __name__ == '__main__':
    main()
