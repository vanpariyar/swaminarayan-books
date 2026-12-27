#!/usr/bin/env python3
"""Convert bal-charitra.pdf XML into bilingual Hextra Markdown articles."""

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from bb_decoder import decode_bb
from guj_to_iast import GUJ_DIGITS, TO_GUJ_DIGITS, guj_to_iast
from kautilya_decoder import decode_kautilya

CP1252_TRANS = str.maketrans(
    {chr(b): bytes([b]).decode('cp1252', errors='replace') for b in range(0x80, 0xA0)}
)

# B.Bharati.KautilyaBold / SurajTwoBold swaps 4 codes relative to standard Kautilya
BB_DEV_TRANS = str.maketrans({'¢': 'æ', 'æ': '¢', '„': '¨', '¼': '„'})


def decode_bb_line(raw: str) -> str:
    return decode_bb(raw.translate(CP1252_TRANS))


def decode_bb_dev(raw: str) -> str:
    return decode_kautilya(raw.translate(CP1252_TRANS).translate(BB_DEV_TRANS))


def clean_gujarati_typos(s: str) -> str:
    s = re.sub(r'ોે+', 'ો', s)
    s = re.sub(r'ે+', 'ે', s)
    s = re.sub(r'ા+', 'ા', s)
    s = re.sub(r'ુ+', 'ુ', s)
    s = re.sub(r'ૂૃ*', 'ૂ', s)
    s = re.sub(r'ૃ+', 'ૃ', s)
    s = s.replace('અìે', 'એ').replace('ેા', 'ો').replace('ીે', 'ી').replace('ાુ', 'ા').replace('ૈૈ', 'ૈ').replace('ૌૈૈ', 'ૌ')
    return re.sub(r'\s+', ' ', s).strip()


def clean_devanagari_typos(s: str) -> str:
    s = re.sub(r'ोे+', 'ो', s)
    s = re.sub(r'े+', 'े', s)
    s = re.sub(r'ा+', 'ा', s)
    s = re.sub(r'ु+', 'ु', s)
    s = re.sub(r'्+', '्', s)
    s = s.replace('।।', '॥')
    return re.sub(r'\s+', ' ', s).strip()


def yaml_escape(s: str) -> str:
    s = re.sub(r'\s+', ' ', s).strip()
    return s.replace('\\', '\\\\').replace('"', '\\"')


def shorten(s: str, limit: int = 55) -> str:
    s = re.sub(r'\s+', ' ', s).strip()
    if len(s) <= limit:
        return s
    return s[:limit - 3].rsplit(' ', 1)[0] + '...'


def md_escape_inline(s: str) -> str:
    s = s.replace('*', '\\*').replace('_', '\\_')
    s = s.replace('<', '&lt;').replace('>', '&gt;')
    s = re.sub(r'^-\s+', '— ', s)
    s = re.sub(r'^(\d+)\.\s+', r'\1\\. ', s)
    return s.strip()


def parse_pages(xml_path: str):
    tree = ET.parse(xml_path)
    root = tree.getroot()
    fmap = {}
    pages = {}
    for p in root.findall('page'):
        pn = int(p.attrib['number'])
        for fs in p.findall('fontspec'):
            fmap[fs.attrib['id']] = fs.attrib['family']
        items = []
        for t in p.findall('text'):
            fam = fmap[t.attrib['font']].split('+')[-1]
            top = int(t.attrib['top'])
            left = int(t.attrib['left'])
            raw = ''.join(t.itertext()).translate(CP1252_TRANS)
            if not raw.strip():
                continue
            if top < 120:
                continue
            if re.fullmatch(r'[\-\s]+', raw):
                continue
            if 'GopikaTwo0400' in fam and raw.strip() == 'H':
                continue
            items.append((top, left, fam, raw))
        # Deduplicate faux-bold overlaps
        dedup = []
        for top, left, fam, raw in items:
            if any(abs(dt - top) <= 3 and abs(dl - left) <= 3 and dr.strip() == raw.strip()
                   for dt, dl, _, dr in dedup):
                continue
            dedup.append((top, left, fam, raw))
        dedup.sort()
        lines = []
        for top, left, fam, raw in dedup:
            if lines and abs(lines[-1][0] - top) <= 6:
                lines[-1][1].append((left, fam, raw))
            else:
                lines.append([top, [(left, fam, raw)]])
        page_lines = []
        for top, spans in lines:
            spans.sort()
            fams = {s[1] for s in spans}
            parts = []
            is_dev = False
            for _, fam, raw in spans:
                if 'Kautilya' in fam or 'Suraj' in fam:
                    parts.append(clean_devanagari_typos(decode_bb_dev(raw)))
                    is_dev = True
                else:
                    parts.append(clean_gujarati_typos(decode_bb(raw)))
            txt = re.sub(r'\s+', ' ', ' '.join(parts)).strip()
            if txt:
                page_lines.append({
                    'pn': pn,
                    'top': top,
                    'fams': fams,
                    'is_dev': is_dev,
                    'is_ajuba': any('Ajuba' in f for f in fams),
                    'is_arati': any('Arati' in f for f in fams),
                    'is_azhar': any('Azhar' in f for f in fams),
                    'text': txt,
                })
        pages[pn] = page_lines
    return pages


def extract_toc(pages: dict, toc_start: int = 13, toc_end: int = 16) -> dict:
    entries = {}
    curr_n = None
    buf = []
    for pn in range(toc_start, toc_end + 1):
        for ln in pages.get(pn, []):
            t = ln['text']
            if t in ('અધ્યાય. વિગત', 'અધ્યાય.', 'વિગત') or re.fullmatch(r'[૦-૯0-9]+', t):
                continue
            # Remove trailing page numbers merged onto same line
            t = re.sub(r'\s+[૦-૯0-9]{1,3}\s*$', '', t).strip()
            m = re.match(r'^([૦-૯0-9]+)\.\s*(.*)$', t)
            if m:
                if curr_n is not None and buf:
                    entries[curr_n] = clean_gujarati_typos(' '.join(buf))
                curr_n = int(m.group(1).translate(GUJ_DIGITS))
                buf = [m.group(2)] if m.group(2) else []
            elif curr_n is not None and t:
                buf.append(t)
    if curr_n is not None and buf:
        entries[curr_n] = clean_gujarati_typos(' '.join(buf))
    return entries


def split_chapters(pages: dict, start_page: int = 17, end_page: int = 496) -> list:
    chapters = []
    curr = None
    for pn in range(start_page, end_page + 1):
        for ln in pages.get(pn, []):
            txt = ln['text']
            if ln['is_ajuba']:
                m = re.match(r'^અધ્યાય[\s\-:]*([૦-૯0-9]+)(?:\s*[-:]+\s*(.*))?$', txt)
                if m:
                    if curr is not None:
                        chapters.append(curr)
                    num = int(m.group(1).translate(GUJ_DIGITS))
                    sub = (m.group(2) or '').strip()
                    curr = {
                        'num': num,
                        'subtitle_lines': [sub] if sub else [],
                        'body_lines': [],
                        'colophon_lines': [],
                    }
                    continue
                if txt in ('શ્રીબાલચરિત્ર', 'સમાપ્ત'):
                    continue
                if curr is not None and not curr['body_lines']:
                    curr['subtitle_lines'].append(txt)
                    continue
            if curr is None:
                continue
            if ln['is_arati']:
                curr['colophon_lines'].append(txt)
            else:
                curr['body_lines'].append(ln)
    if curr is not None:
        chapters.append(curr)
    return chapters


def format_body(lines: list, is_english: bool) -> str:
    blocks = []
    para = []
    verse_buf = []

    def flush_para():
        nonlocal para
        if para:
            blocks.append(' '.join(para))
            para = []

    def flush_verse():
        nonlocal verse_buf
        if verse_buf:
            blocks.append('  \n'.join(verse_buf))
            verse_buf = []

    for ln in lines:
        txt = ln['text']
        if ln['is_azhar'] or re.match(r'^॥\s*(?:શ્રી અક્ષરાધિપતિ|અથ શ્રી)', txt):
            continue
        # Check verse line ending in ॥ or ॥N॥ or sanskrit sloka line
        is_verse = ln['is_dev'] or bool(re.search(r'(?:॥\s*[૦-૯0-9]*\s*॥|।\s*)$', txt)) or bool(verse_buf)
        out = md_escape_inline(guj_to_iast(txt) if is_english else txt)
        if not out:
            continue
        if ln['is_dev']:
            flush_para()
            verse_buf.append(out)
            if re.search(r'(?:\|\|\s*[0-9]*\s*\|\||॥\s*[૦-૯0-9]*\s*॥)\s*$', out):
                flush_verse()
            continue

        if verse_buf:
            flush_verse()

        # Heading inside prose (ending in :-)
        if txt.endswith(':-') and len(txt) < 80:
            flush_para()
            clean_h = re.sub(r'\s*[:-]+\s*$', '', txt).strip()
            h_out = md_escape_inline(guj_to_iast(clean_h) if is_english else clean_h)
            if h_out:
                blocks.append(f'### {h_out}')
            continue

        para.append(out)
        # Break paragraphs naturally at verse/sentence endings or numbered couplets
        if re.search(r'(?:॥\s*[૦-૯0-9]+\s*॥|\([૦-૯0-9]+\))\s*$', txt) or (len(para) >= 6 and txt.endswith('.')):
            flush_para()

    flush_verse()
    flush_para()
    return '\n\n'.join(blocks)


def format_front_matter(pages: dict, start_page: int = 1, end_page: int = 12, is_english: bool = False) -> str:
    sections = []
    curr_sec = None
    para = []

    def flush_para():
        nonlocal para
        if para:
            sections.append(' '.join(para))
            para = []

    for pn in range(start_page, end_page + 1):
        for ln in pages.get(pn, []):
            txt = ln['text']
            if pn == 1 and txt == 'પ્રસ્તાવના':
                flush_para()
                sections.append('## ' + ('Prastāvanā (Introduction)' if is_english else 'પ્રસ્તાવના'))
                continue
            if pn == 6 and txt.startswith('સ.ગુ. ભૂમાનંદ સ્વામીનું જીવન'):
                flush_para()
                sections.append('## ' + (guj_to_iast(txt) if is_english else md_escape_inline(txt)))
                continue
            if pn == 10 and txt.startswith('શ્રી હરિનાં ચરણચિહ્નોનું'):
                flush_para()
                sections.append('## ' + (guj_to_iast(txt) if is_english else md_escape_inline(txt)))
                continue
            out = md_escape_inline(guj_to_iast(txt) if is_english else txt)
            if not out:
                continue
            if re.match(r'^([૦-૯0-9]+)\.\s+', txt) and ':-' in txt:
                flush_para()
            para.append(out)
            if len(para) >= 7 and txt.endswith('.'):
                flush_para()
    flush_para()
    return '\n\n'.join(sections)


def main():
    parser = argparse.ArgumentParser(description='Convert bal-charitra.pdf XML to bilingual Hextra Markdown.')
    parser.add_argument('--xml', default='/tmp/bal_charitra.xml')
    parser.add_argument('--book-slug', default='bal-charitra')
    parser.add_argument('--repo-root', default='.')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    pages = parse_pages(args.xml)
    toc = extract_toc(pages, 13, 16)
    chapters = split_chapters(pages, 17, 496)
    print(f'Parsed {len(pages)} pages, {len(toc)} TOC entries, {len(chapters)} chapters.')
    assert len(chapters) == 101, f'Expected 101 chapters, got {len(chapters)}'
    for i, ch in enumerate(chapters, 1):
        assert ch['num'] == i, f'Chapter mismatch at index {i}: got {ch["num"]}'
        assert ch['body_lines'], f'Empty body in chapter {i}'

    # Verify zero unmapped characters
    leaks = []
    for pn, lns in pages.items():
        for ln in lns:
            for m in re.finditer(r'[A-Za-z]|[^\u0900-\u097F\u0A80-\u0AFF\x00-\x7F‘’“”–—…]', ln['text']):
                leaks.append((pn, m.group(0), ln['text'][:50]))
    print(f'Unmapped/weird characters in text: {len(leaks)}')
    for x in leaks[:10]:
        print(' ', x)

    if args.dry_run:
        return

    gj_dir = os.path.join(args.repo_root, 'content', 'gj', args.book_slug)
    en_dir = os.path.join(args.repo_root, 'content', 'en', args.book_slug)
    os.makedirs(gj_dir, exist_ok=True)
    os.makedirs(en_dir, exist_ok=True)

    # Write Prastavana (Intro + Bio + Charan Chihna)
    intro_gj = format_front_matter(pages, 1, 12, False)
    intro_en = format_front_matter(pages, 1, 12, True)
    with open(os.path.join(gj_dir, 'prastavana.md'), 'w', encoding='utf-8') as f:
        f.write(f'''---
title: "પ્રસ્તાવના | ગ્રંથકર્તા જીવનચરિત્ર અને ચરણચિહ્ન"
linkTitle: "૦. પ્રસ્તાવના અને ચરણચિહ્ન"
description: "સદ્ગુરુ ભૂમાનંદ સ્વામી વિરચિત બાલચરિત્રની પ્રસ્તાવના, જીવનચરિત્ર તથા ચરણચિહ્ન ચિંતન."
weight: 0
---

{intro_gj}
''')
    with open(os.path.join(en_dir, 'prastavana.md'), 'w', encoding='utf-8') as f:
        f.write(f'''---
title: "Prastāvanā | Author Biography & Caraṇ-Cihna"
linkTitle: "0. Prastāvanā & Caraṇ-Cihna"
description: "Introduction, biography of Sadguru Bhūmānand Svāmī, and meditation on Śrīhari's Caraṇ-Cihna."
weight: 0
---

{intro_en}
''')

    gj_rows = ['| ૦ | [પ્રસ્તાવના અને ચરણચિહ્ન](prastavana/) | ગ્રંથ પ્રસ્તાવના, જીવનચરિત્ર તથા ચરણચિહ્ન ચિંતન |']
    en_rows = ['| 0 | [Prastāvanā & Caraṇ-Cihna](prastavana/) | Introduction, author biography, and Caraṇ-Cihna meditation |']

    for ch in chapters:
        idx = ch['num']
        num_gj = str(idx).translate(TO_GUJ_DIGITS)
        sub_gj = clean_gujarati_typos(' '.join(ch['subtitle_lines'])).rstrip('.')
        toc_gj = toc.get(idx, '')
        short_gj = sub_gj or (re.split(r'[,.\u0964]', toc_gj)[0].strip() if toc_gj else f'અધ્યાય {num_gj}')
        short_gj = shorten(short_gj, 60)
        desc_gj = toc_gj or sub_gj or short_gj

        short_en = guj_to_iast(short_gj)
        if short_en:
            short_en = short_en[0].upper() + short_en[1:]
        desc_en = guj_to_iast(desc_gj)

        body_gj = format_body(ch['body_lines'], False)
        body_en = format_body(ch['body_lines'], True)
        col_gj = clean_gujarati_typos(' '.join(ch['colophon_lines']))
        col_en = guj_to_iast(col_gj) if col_gj else ''

        slug = f'adhyay-{idx:03d}'

        gj_parts = [f'''---
title: "{yaml_escape(f'અધ્યાય {num_gj} | {short_gj}')}"
linkTitle: "{yaml_escape(f'{num_gj}. {shorten(short_gj, 48)}')}"
description: "{yaml_escape(desc_gj)}"
weight: {idx}
---''', body_gj]
        if col_gj:
            gj_parts.append(f'---\n\n> *{md_escape_inline(col_gj).strip()}*')

        en_parts = [f'''---
title: "{yaml_escape(f'Adhyāya {idx} | {short_en}')}"
linkTitle: "{yaml_escape(f'{idx}. {shorten(short_en, 48)}')}"
description: "{yaml_escape(desc_en)}"
weight: {idx}
---''', body_en]
        if col_en:
            en_parts.append(f'---\n\n> *{col_en.replace("*", "").strip()}*')

        with open(os.path.join(gj_dir, f'{slug}.md'), 'w', encoding='utf-8') as f:
            f.write(re.sub(r'\n{3,}', '\n\n', '\n\n'.join(gj_parts)).rstrip() + '\n')
        with open(os.path.join(en_dir, f'{slug}.md'), 'w', encoding='utf-8') as f:
            f.write(re.sub(r'\n{3,}', '\n\n', '\n\n'.join(en_parts)).rstrip() + '\n')

        gj_rows.append(f'| {num_gj} | [{md_escape_inline(short_gj)}]({slug}/) | {md_escape_inline(shorten(desc_gj, 90))} |')
        en_rows.append(f'| {idx} | [{md_escape_inline(short_en)}]({slug}/) | {md_escape_inline(shorten(desc_en, 90))} |')

    with open(os.path.join(gj_dir, '_index.md'), 'w', encoding='utf-8') as f:
        f.write(f'''---
title: "બાલચરિત્ર"
linkTitle: "બાલચરિત્ર"
description: "સદ્ગુરુ ભૂમાનંદ સ્વામી વિરચિત (૧૦૧ અધ્યાય)"
weight: 5
cascade:
  type: docs
---

સદ્ગુરુ **ભૂમાનંદ સ્વામી** વિરચિત **બાલચરિત્ર** (સંપૂર્ણ ૧૦૧ અધ્યાય, પ્રસ્તાવના અને ચરણચિહ્ન ચિંતન સહિત) અહીં અધ્યાયવાર વાંચી અને શોધી શકાય છે.

## અધ્યાય સૂચિ

| ક્રમ | અધ્યાય | વિગત |
| --- | --- | --- |
{chr(10).join(gj_rows)}
''')

    with open(os.path.join(en_dir, '_index.md'), 'w', encoding='utf-8') as f:
        f.write(f'''---
title: "Bal Charitra"
linkTitle: "Bal Charitra"
description: "Composed by Sadguru Bhūmānand Svāmī (101 Adhyāyas in IAST)"
weight: 5
cascade:
  type: docs
---

Read and search the complete **Bāl Caritra** composed by **Sadguru Bhūmānand Svāmī** (all 101 Adhyāyas plus Prastāvanā and Caraṇ-Cihna meditation) in Romanized (IAST) English transliteration.

## Index of Adhyāyas

| # | Adhyāya | Summary |
| --- | --- | --- |
{chr(10).join(en_rows)}
''')
    print(f'Wrote {len(chapters)} Adhyays + Prastavana to {gj_dir} and {en_dir}')


if __name__ == '__main__':
    main()
