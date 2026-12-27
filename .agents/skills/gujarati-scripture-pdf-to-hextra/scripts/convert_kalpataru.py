#!/usr/bin/env python3
"""Convert the 4-part Shriharilila Kalpataru PDF XMLs into a single merged bilingual Hextra book."""

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from gopika_decoder import decode_gopika
from guj_to_iast import DEV_DIGITS, GUJ_DIGITS, TO_GUJ_DIGITS, guj_to_iast
from kautilya_decoder import decode_kautilya

# (slug, part, body_start, body_end, avataranika_end, toc_pages, expected_adhyays, gj_title, en_title, weight)
SECTIONS = [
    ('mahatmya', 1, 50, 109, 0, (44, 44), 14, 'શ્રીહરિલીલાકલ્પતરુ માહાત્મ્ય', 'Śrīharilīlā Kalpataru Māhātmya', 1),
    ('skandha-01', 1, 110, 235, 0, (44, 46), 29, 'પ્રથમ સ્કંધ', 'Pratham Skandha (Book 1)', 2),
    ('skandha-02', 1, 236, 617, 0, (46, 49), 65, 'દ્વિતીય સ્કંધ', 'Dvitīya Skandha (Book 2)', 3),
    ('skandha-03', 2, 22, 358, 0, (12, 15), 76, 'તૃતીય સ્કંધ', 'Tṛtīya Skandha (Book 3)', 4),
    ('skandha-04', 2, 360, 602, 0, (15, 18), 61, 'ચતુર્થ સ્કંધ', 'Caturtha Skandha (Book 4)', 5),
    ('skandha-05', 2, 604, 857, 0, (18, 21), 70, 'પંચમ સ્કંધ', 'Pañcama Skandha (Book 5)', 6),
    ('skandha-06', 3, 22, 146, 21, (12, 13), 29, 'ષષ્ઠ સ્કંધ', 'Ṣaṣṭha Skandha (Book 6)', 7),
    ('skandha-07', 3, 150, 482, 149, (13, 16), 79, 'સપ્તમ સ્કંધ', 'Saptama Skandha (Book 7)', 8),
    ('skandha-08', 3, 486, 735, 485, (16, 19), 60, 'અષ્ટમ સ્કંધ', 'Aṣṭama Skandha (Book 8)', 9),
    ('skandha-09', 4, 22, 170, 21, (12, 14), 38, 'નવમ સ્કંધ', 'Navama Skandha (Book 9)', 10),
    ('skandha-10', 4, 174, 375, 173, (14, 16), 49, 'દશમ સ્કંધ', 'Daśama Skandha (Book 10)', 11),
    ('skandha-11', 4, 380, 607, 379, (16, 19), 64, 'એકાદશ સ્કંધ', 'Ekādaśa Skandha (Book 11)', 12),
    ('skandha-12', 4, 612, 662, 611, (19, 19), 14, 'દ્વાદશ સ્કંધ', 'Dvādaśa Skandha (Book 12)', 13),
]

TOC_SECTION_HEADERS = {
    'mahatmya': 'શ્રીહરિલીલાકલ્પતરુ માહાત્મ્ય',
    'skandha-01': 'પ્રથમ-સ્કંધ',
    'skandha-02': 'દ્વિતીય-સ્કંધ',
    'skandha-03': 'તૃતીય-સ્કંધ',
    'skandha-04': 'ચતુર્થ-સ્કંધ',
    'skandha-05': 'પંચમ-સ્કંધ',
    'skandha-06': 'છઠ્ઠો-સ્કંધ',
    'skandha-07': 'સપ્તમ-સ્કંધ',
    'skandha-08': 'અષ્ટમ-સ્કંધ',
    'skandha-09': 'નવમ-સ્કંધ',
    'skandha-10': 'દશમ-સ્કંધ',
    'skandha-11': 'અગિયારમો-સ્કંધ',
    'skandha-12': 'બારમો-સ્કંધ',
}


def clean_gujarati_typos(s: str) -> str:
    """Fix repeated combining matras and whitespace artifacts in decoded Gujarati."""
    s = re.sub(r'ોે+', 'ો', s)
    s = re.sub(r'ે+', 'ે', s)
    s = re.sub(r'ા+', 'ા', s)
    s = re.sub(r'ુ+', 'ુ', s)
    s = re.sub(r'ૂૃ*', 'ૂ', s)
    s = re.sub(r'ૃ+', 'ૃ', s)
    s = s.replace('ીે', 'ી').replace('ાુ', 'ા').replace('ૈૈ', 'ૈ').replace('ૌૈૈ', 'ૌ')
    return re.sub(r'\s+', ' ', s).strip()


def clean_devanagari_typos(s: str) -> str:
    """Fix repeated combining matras and punctuation artifacts in decoded Sanskrit."""
    s = re.sub(r'ोे+', 'ो', s)
    s = re.sub(r'े+', 'े', s)
    s = re.sub(r'ा+', 'ा', s)
    s = re.sub(r'ुृ*', 'ु', s)
    s = re.sub(r'ूृ*', 'ू', s)
    s = re.sub(r'ै+', 'ै', s)
    s = re.sub(r'ौै+', 'ौ', s)
    s = re.sub(r'ृ+', 'ृ', s)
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
    """Prevent unintended Markdown emphasis, list items, or HTML tags inside prose/verse."""
    s = s.replace('*', '\\*').replace('_', '\\_')
    s = s.replace('<', '&lt;').replace('>', '&gt;')
    s = re.sub(r'^-\s+', '— ', s)
    s = re.sub(r'^(\d+)\.\s+', r'\1\\. ', s)
    return s.strip()


def load_xmls(xml_paths: dict):
    """Parse all 4 PDF XMLs once and cache font maps."""
    trees = {}
    fmaps = {}
    for part, path in xml_paths.items():
        tree = ET.parse(path)
        trees[part] = tree
        fmap = {}
        for p in tree.getroot().findall('page'):
            for fs in p.findall('fontspec'):
                fmap[fs.attrib['id']] = fs.attrib['family']
        fmaps[part] = fmap
    return trees, fmaps


def extract_toc_all(trees: dict, fmaps: dict) -> dict:
    """Extract chapter summaries keyed by (section_slug, chapter_num) from TOC pages."""
    toc_ranges = [(1, 44, 49), (2, 12, 21), (3, 12, 19), (4, 12, 19)]
    hdr_to_slug = {v: k for k, v in TOC_SECTION_HEADERS.items()}
    entries = {}
    curr_slug = None
    curr_num = None
    buf = []

    def flush():
        nonlocal curr_num, buf
        if curr_slug and curr_num is not None and buf:
            txt = ' '.join(buf)
            txt = re.sub(r'\.{2,}\s*[૦-૯0-9\s]*$', '', txt).strip()
            txt = re.sub(r'\s+[૦-૯0-9]{1,3}\s*$', '', txt).strip()
            txt = clean_gujarati_typos(txt)
            entries[(curr_slug, curr_num)] = txt
        curr_num = None
        buf = []

    for part, s, e in toc_ranges:
        fmap = fmaps[part]
        for p in trees[part].getroot().findall('page'):
            pn = int(p.attrib['number'])
            if not (s <= pn <= e):
                continue
            items = []
            for t in p.findall('text'):
                fam = fmap[t.attrib['font']].split('+')[-1]
                top = int(t.attrib['top'])
                left = int(t.attrib['left'])
                txt = ''.join(t.itertext()).strip()
                if not txt or 'Helvetica' in fam or 'Zapf' in fam or top < 100 or top >= 1140:
                    continue
                items.append((top, left, fam, decode_gopika(txt)))
            items.sort()
            lines = []
            for top, left, fam, dec in items:
                if lines and abs(lines[-1][0] - top) <= 6:
                    lines[-1][1].append((left, fam, dec))
                else:
                    lines.append([top, [(left, fam, dec)]])
            for top, spans in lines:
                spans.sort()
                joined = clean_gujarati_typos(' '.join(x[2] for x in spans))
                if joined in ('અનુક્રમણિકા', 'અધ્યાય વિષય પાના નંબર', 'અધ્યાય', 'વિષય', 'પાના નંબર'):
                    continue
                if re.fullmatch(r'ભાગ-[૧-૪]', joined):
                    continue
                if joined in hdr_to_slug:
                    flush()
                    curr_slug = hdr_to_slug[joined]
                    continue
                if 'તીર્થધામ પરિચય' in joined:
                    flush()
                    curr_slug = None
                    continue
                if curr_slug is None:
                    continue
                m = re.match(r'^\(([૦-૯0-9]+)\)\s*(.*)$', joined)
                if m:
                    flush()
                    curr_num = int(m.group(1).translate(GUJ_DIGITS))
                    if m.group(2):
                        buf.append(m.group(2))
                elif joined.startswith('*') or 'અવતરણિકા' in joined or 'પ્રસ્તાવના' in joined or 'સંશોધક' in joined or 'જીવન' in joined:
                    flush()
                elif curr_num is not None:
                    buf.append(joined)
    flush()
    return entries


def extract_streams(tree, fmap: dict, pstart: int, pend: int):
    """Extract separate Sanskrit (Kautilya) and Gujarati (GopikaTwo/TitleTwo/SwastikTwo) streams."""
    san_lines = []
    guj_lines = []
    for p in tree.getroot().findall('page'):
        pn = int(p.attrib['number'])
        if not (pstart <= pn <= pend):
            continue
        items = []
        for t in p.findall('text'):
            fam = fmap[t.attrib['font']].split('+')[-1]
            top = int(t.attrib['top'])
            left = int(t.attrib['left'])
            txt = ''.join(t.itertext())
            if not txt.strip():
                continue
            if 'Zapf' in fam or 'Helvetica' in fam or 'Courier' in fam:
                continue
            if top < 105 or top >= 1140:
                continue
            items.append((top, left, fam, txt))
        # Deduplicate faux-bold overlapping spans
        dedup = []
        for top, left, fam, txt in items:
            if any(abs(dt - top) <= 3 and abs(dl - left) <= 3 and dtxt.strip() == txt.strip()
                   for dt, dl, _, dtxt in dedup):
                continue
            dedup.append((top, left, fam, txt))
        dedup.sort()
        lines = []
        for top, left, fam, txt in dedup:
            if lines and abs(lines[-1][0] - top) <= 6:
                lines[-1][1].append((left, fam, txt))
            else:
                lines.append([top, [(left, fam, txt)]])

        for top, spans in lines:
            spans.sort()
            fams = {s[1] for s in spans}
            raw_join = ' '.join(s[2].strip() for s in spans)
            # Skip bottom-of-page editorial notes / variant reading footnotes
            if top >= 1095 and (
                raw_join.lstrip().startswith('*')
                or 'નોંધ' in decode_gopika(raw_join)
                or 'પાઠાન્તર' in decode_kautilya(raw_join)
                or 'पाठान्तर' in decode_kautilya(raw_join)
            ):
                continue
            # Also skip Kautilya variant-reading footnotes mid/bottom marked with leading '*'
            if raw_join.lstrip().startswith('*') and any('Kautilya' in f for f in fams):
                if 'पाठान्तर' in decode_kautilya(raw_join) or 'इति' in decode_kautilya(raw_join):
                    continue

            has_kautilya = any('Kautilya' in s[1] for s in spans)
            has_gopika = any(x in s[1] for s in spans for x in ('GopikaTwo', 'TitleTwo', 'SwastikTwo'))

            if has_kautilya and not has_gopika:
                parts = []
                for _, fam, raw in spans:
                    if 'Kautilya' in fam:
                        parts.append(decode_kautilya(raw))
                    else:
                        parts.append(raw)
                dec = clean_devanagari_typos(' '.join(parts))
                if dec:
                    san_lines.append((pn, top, spans[0][1], dec))
            elif has_gopika:
                parts = []
                for _, fam, raw in spans:
                    if 'Kautilya' in fam:
                        parts.append(decode_kautilya(raw))
                    elif any(x in fam for x in ('GopikaTwo', 'TitleTwo', 'SwastikTwo')):
                        parts.append(decode_gopika(raw))
                    else:
                        parts.append(raw)
                dec = clean_gujarati_typos(' '.join(parts))
                if dec:
                    guj_lines.append((pn, top, fams, dec))
    return san_lines, guj_lines


def split_sanskrit_chapters(san_lines: list, slug: str) -> list:
    """Split Sanskrit line stream into [(body_lines, colophon_text), ...] by Kautilya colophon blocks."""
    chaps = []
    cur = []
    col_buf = []
    in_col = False
    for pn, top, fam, txt in san_lines:
        # Skip front-matter title banners in Mahatmya p.50
        if slug == 'mahatmya' and pn == 50 and any(k in txt for k in ('विजयतेतराम्', 'परमात्मने नमः', 'माहात्म्यम्', 'विरचितम्')):
            continue
        # Skip Skandha-end banner like '॥ समाप्तः प्रथमः स्कन्धः ॥'
        if re.match(r'^॥\s*समाप्त[ः:].*स्कन्ध', txt):
            continue
        # Strip '॥ इति श्रीहरिलीलाकल्पतरु माहात्म्यं सम्पूर्णम् ॥' banner at end of mahatmya
        if 'माहात्म्यं सम्पूर्णम्' in txt:
            continue

        if fam == 'Kautilya' and (re.match(r'^इति\s+श्री', txt) or in_col):
            in_col = True
            col_buf.append(txt)
            if re.search(r'॥\s*[०-९0-9]+\s*॥\s*$', txt):
                chaps.append((cur, clean_devanagari_typos(' '.join(col_buf))))
                cur = []
                col_buf = []
                in_col = False
        else:
            if in_col:
                chaps.append((cur, clean_devanagari_typos(' '.join(col_buf))))
                cur = []
                col_buf = []
                in_col = False
            cur.append((pn, top, fam, txt))
    if col_buf:
        chaps.append((cur, clean_devanagari_typos(' '.join(col_buf))))
    return chaps


def split_gujarati_chapters(guj_lines: list, slug: str) -> list:
    """Split Gujarati line stream into [(body_lines, colophon_text), ...] by Swastik/Title colophons."""
    chaps = []
    cur = []
    col_buf = []
    in_col = False
    for pn, top, fams, txt in guj_lines:
        if slug == 'mahatmya' and pn == 50 and any(k in txt for k in ('પવિત્રાનંદસ્વામી રચિત', 'શ્રીહરિલીલાકલ્પતરુ માહાત્મ્ય', 'સર્વાવતારી પ્રત્યક્ષ', 'વેદાંતાચાર્ય', 'ગુજરાતી ભાષાંતર સહિત')):
            continue
        if re.match(r'^॥.*સ્કંધ\s+સમાપ્ત.*॥$', txt) or re.match(r'^॥\s*ઇતિ\s+.*માહાત્મ્ય\s+સંપૂર્ણ\s*॥$', txt) or 'માહાત્મ્ય સંપૂર્ણ ॥' in txt:
            continue

        is_sw = any('Swastik' in f for f in fams)
        is_title_col = any('TitleTwo' in f for f in fams) and (
            'અધ્યાય સંપૂર્ણ' in txt
            or (slug == 'mahatmya' and pn == 109 and ('ઇતિ ' in txt or 'ઈતિ ' in txt or 'નામે ચૌદમો અધ્યાય' in txt))
        )
        if is_sw or is_title_col or in_col:
            if not in_col:
                in_col = True
            col_buf.append(txt)
            if 'સંપૂર્ણ' in txt or (slug == 'mahatmya' and pn == 109 and 'ચૌદમો અધ્યાય' in txt):
                chaps.append((cur, clean_gujarati_typos(' '.join(col_buf))))
                cur = []
                col_buf = []
                in_col = False
        else:
            cur.append((pn, top, fams, txt))
    if col_buf:
        chaps.append((cur, clean_gujarati_typos(' '.join(col_buf))))
    return chaps


def format_sanskrit_verses(lines: list, is_english: bool) -> str:
    """Group Sanskrit lines into shloka stanzas ending at ॥N॥."""
    blocks = []
    curr = []
    for pn, top, fam, txt in lines:
        # Skip chapter banner '॥ अथ प्रथमोऽध्यायः ॥' (already in page title)
        if re.match(r'^॥\s*अथ\s+.*(?:ध्याय|प्रथम|द्वितीय|तृतीय|चतुर्थ|पञ्चम).*॥$', txt):
            continue
        if fam == 'Kautilya' and ('उवाच' in txt or 'ऊचुः' in txt):
            if curr:
                blocks.append('  \n'.join(curr))
                curr = []
            # Split speaker cue from any verse text on the same line
            m = re.match(r'^(.+?(?:उवाच|ऊचुः))\s*[-—:]*\s*(.*)$', txt)
            if m:
                sp_raw, rest_raw = m.group(1).strip(), m.group(2).strip()
                sp = md_escape_inline(guj_to_iast(sp_raw) if is_english else sp_raw)
                rest = md_escape_inline(guj_to_iast(rest_raw) if is_english else rest_raw) if rest_raw else ''
                line_out = f'**{sp} —** {rest}' if rest else f'**{sp} —**'
            else:
                sp = md_escape_inline(guj_to_iast(txt) if is_english else txt)
                line_out = f'**{sp}**'
            curr.append(line_out)
            if re.search(r'(?:॥|\|\|)\s*[०-९0-9]+\s*(?:॥|\|\|)\s*$', line_out):
                blocks.append('  \n'.join(curr))
                curr = []
            continue

        out_txt = md_escape_inline(guj_to_iast(txt) if is_english else txt)
        if not out_txt:
            continue
        curr.append(out_txt)
        if re.search(r'(?:॥|\|\|)\s*[०-९0-9]+\s*(?:॥|\|\|)\s*$', out_txt):
            blocks.append('  \n'.join(curr))
            curr = []
    if curr:
        # Avoid standalone emphasis-only block (MD036)
        if len(curr) == 1 and curr[0].startswith('**') and curr[0].endswith('**'):
            curr[0] = curr[0][2:-2].strip()
        blocks.append('  \n'.join(curr))
    return '\n\n'.join(blocks)


def format_gujarati_lines(lines: list, is_english: bool) -> tuple:
    """Return (summary_line, body_markdown) from Gujarati translation lines."""
    summary_parts = []
    idx = 0
    # Skip leading 'અધ્યાય : N' and optional TitleTwo summary block at start of chapter
    if idx < len(lines) and re.match(r'^અધ્યાય\s*:\s*[૦-૯0-9]+$', lines[idx][3]):
        idx += 1
        while idx < len(lines):
            _, _, fams, txt = lines[idx]
            # Summary lines are pure TitleTwo without ':-' speaker cue
            if fams == {'TitleTwo'} and not txt.endswith(':-') and not txt.endswith(':'):
                summary_parts.append(txt)
                idx += 1
            else:
                break
    body_lines = lines[idx:]

    paragraphs = []
    curr = []
    for pn, top, fams, txt in body_lines:
        # Standalone TitleTwo topic heading ending in ':-' or ':'
        is_heading = (fams == {'TitleTwo'} and (txt.endswith(':-') or txt.endswith(':')))
        if is_heading:
            if curr:
                paragraphs.append(' '.join(curr))
                curr = []
            clean_h = re.sub(r'\s*[:-]+\s*$', '', txt).strip()
            h_txt = md_escape_inline(guj_to_iast(clean_h) if is_english else clean_h)
            if h_txt:
                paragraphs.append(f'### {h_txt}')
            continue

        out_txt = md_escape_inline(guj_to_iast(txt) if is_english else txt)
        if not out_txt:
            continue
        curr.append(out_txt)
        if re.search(r'\([૦-૯0-9,\-\s]+\)\s*$', out_txt):
            paragraphs.append(' '.join(curr))
            curr = []
    if curr:
        paragraphs.append(' '.join(curr))

    summary_txt = clean_gujarati_typos(' '.join(summary_parts))
    if is_english and summary_txt:
        summary_txt = guj_to_iast(summary_txt)
    return summary_txt, '\n\n'.join(paragraphs)


def extract_short_title(colophon_gj: str, toc_desc: str, num: int) -> str:
    """Extract clean short Gujarati chapter title from colophon or TOC."""
    # Pattern: '... ’ નામે Nમો અધ્યાય સંપૂર્ણ
    m = re.search(r"[‘']([^'’]{3,80})['’]\s*(?:એ\s*)?નામ[ેનો]*\s+", colophon_gj)
    if m:
        t = m.group(1).strip().strip('.,;:')
        if t:
            return shorten(t, 60)
    if toc_desc:
        first = re.split(r'[,.\u0964]', toc_desc)[0].strip()
        if first:
            return shorten(first, 60)
    return f'અધ્યાય {str(num).translate(TO_GUJ_DIGITS)}'


def main():
    parser = argparse.ArgumentParser(description='Convert 4-part Shriharilila Kalpataru XMLs to Hextra Markdown.')
    parser.add_argument('--xml-dir', default='/tmp', help='Directory containing hlk_1.xml..hlk_4.xml')
    parser.add_argument('--book-slug', default='shriharilila-kalpataru')
    parser.add_argument('--repo-root', default='.')
    parser.add_argument('--dry-run', action='store_true', help='Verify counts and splits without writing files')
    args = parser.parse_args()

    xml_paths = {i: os.path.join(args.xml_dir, f'hlk_{i}.xml') for i in range(1, 5)}
    trees, fmaps = load_xmls(xml_paths)
    toc_map = extract_toc_all(trees, fmaps)
    print(f'Extracted {len(toc_map)} TOC descriptions.')

    gj_book_dir = os.path.join(args.repo_root, 'content', 'gj', args.book_slug)
    en_book_dir = os.path.join(args.repo_root, 'content', 'en', args.book_slug)

    book_gj_rows = []
    book_en_rows = []
    total_written = 0

    for slug, part, bstart, bend, av_end, _, expected, gj_sec_title, en_sec_title, weight in SECTIONS:
        san_lines, guj_lines = extract_streams(trees[part], fmaps[part], bstart, bend)
        san_chaps = split_sanskrit_chapters(san_lines, slug)
        guj_chaps = split_gujarati_chapters(guj_lines, slug)

        assert len(san_chaps) == expected, f'{slug}: san_chaps={len(san_chaps)} != {expected}'
        assert len(guj_chaps) == expected, f'{slug}: guj_chaps={len(guj_chaps)} != {expected}'

        # Extract Avataranika if present
        av_san_md_gj = av_guj_md_gj = av_san_md_en = av_guj_md_en = ''
        if av_end > 0:
            av_start = av_end - 1
            av_san, av_guj = extract_streams(trees[part], fmaps[part], av_start, av_end)
            # Filter out title headers in Avataranika
            av_san = [x for x in av_san if not any(k in x[3] for k in ('विजयतेतराम्', 'स्वामिने नमः', 'भगवते नमः', 'कल्पतरु', 'गुर्जरभाषानुवाद'))]
            av_guj = [x for x in av_guj if 'અવતરણિકા' not in x[3]]
            av_san_md_gj = format_sanskrit_verses(av_san, False)
            _, av_guj_md_gj = format_gujarati_lines(av_guj, False)
            av_san_md_en = format_sanskrit_verses(av_san, True)
            _, av_guj_md_en = format_gujarati_lines(av_guj, True)

        print(f'  {slug:11s}: verified {expected:2d} Adhyays (TOC hits: {sum(1 for i in range(1, expected+1) if (slug, i) in toc_map)}/{expected})')

        if args.dry_run:
            continue

        gj_sec_dir = os.path.join(gj_book_dir, slug)
        en_sec_dir = os.path.join(en_book_dir, slug)
        os.makedirs(gj_sec_dir, exist_ok=True)
        os.makedirs(en_sec_dir, exist_ok=True)

        gj_rows = []
        en_rows = []

        for idx in range(1, expected + 1):
            s_lines, s_col = san_chaps[idx - 1]
            g_lines, g_col = guj_chaps[idx - 1]
            num_gj = str(idx).translate(TO_GUJ_DIGITS)

            toc_gj = toc_map.get((slug, idx), '')
            short_gj = extract_short_title(g_col, toc_gj, idx)
            short_en = guj_to_iast(short_gj)
            if short_en:
                short_en = short_en[0].upper() + short_en[1:]

            summary_gj, g_body_gj = format_gujarati_lines(g_lines, False)
            summary_en, g_body_en = format_gujarati_lines(g_lines, True)
            desc_gj = toc_gj or summary_gj or short_gj
            desc_en = guj_to_iast(desc_gj)

            s_body_gj = format_sanskrit_verses(s_lines, False)
            s_body_en = format_sanskrit_verses(s_lines, True)

            s_col_en = guj_to_iast(s_col) if s_col else ''
            g_col_en = guj_to_iast(g_col) if g_col else ''

            if slug == 'mahatmya':
                title_gj = f'માહાત્મ્ય {num_gj} | {short_gj}'
                title_en = f'Māhātmya {idx} | {short_en}'
            else:
                sk_num = int(slug.split('-')[1])
                sk_num_gj = str(sk_num).translate(TO_GUJ_DIGITS)
                title_gj = f'સ્કંધ {sk_num_gj}, અધ્યાય {num_gj} | {short_gj}'
                title_en = f'Skandha {sk_num}, Adhyāya {idx} | {short_en}'

            file_slug = f'adhyay-{idx:03d}'

            gj_parts = [
                f'''---
title: "{yaml_escape(title_gj)}"
linkTitle: "{yaml_escape(f'{num_gj}. {shorten(short_gj, 48)}')}"
description: "{yaml_escape(desc_gj)}"
weight: {idx}
---'''
            ]
            if desc_gj:
                gj_parts.append(f'> {md_escape_inline(desc_gj)}')
            if s_body_gj:
                gj_parts.append('## સંસ્કૃત શ્લોક\n\n' + s_body_gj)
            if s_col:
                gj_parts.append(f'> *{md_escape_inline(s_col).strip()}*')
            if g_body_gj:
                gj_parts.append('## ગુજરાતી અનુવાદ\n\n' + g_body_gj)
            if g_col:
                gj_parts.append(f'> *{md_escape_inline(g_col).strip()}*')

            en_parts = [
                f'''---
title: "{yaml_escape(title_en)}"
linkTitle: "{yaml_escape(f'{idx}. {shorten(short_en, 48)}')}"
description: "{yaml_escape(desc_en)}"
weight: {idx}
---'''
            ]
            if desc_en:
                en_parts.append(f'> {md_escape_inline(desc_en).strip()}')
            if s_body_en:
                en_parts.append('## Sanskrit Verses (IAST)\n\n' + s_body_en)
            if s_col_en:
                en_parts.append(f'> *{s_col_en.replace("*", "").strip()}*')
            if g_body_en:
                en_parts.append('## Gujarati Translation (IAST)\n\n' + g_body_en)
            if g_col_en:
                en_parts.append(f'> *{g_col_en.replace("*", "").strip()}*')

            gj_content = re.sub(r'\n{3,}', '\n\n', '\n\n'.join(gj_parts)).rstrip() + '\n'
            en_content = re.sub(r'\n{3,}', '\n\n', '\n\n'.join(en_parts)).rstrip() + '\n'

            with open(os.path.join(gj_sec_dir, f'{file_slug}.md'), 'w', encoding='utf-8') as f:
                f.write(gj_content)
            with open(os.path.join(en_sec_dir, f'{file_slug}.md'), 'w', encoding='utf-8') as f:
                f.write(en_content)

            gj_rows.append(f'| {num_gj} | [{md_escape_inline(short_gj)}]({file_slug}/) | {md_escape_inline(shorten(desc_gj, 90))} |')
            en_rows.append(f'| {idx} | [{md_escape_inline(short_en)}]({file_slug}/) | {md_escape_inline(shorten(desc_en, 90))} |')
            total_written += 1

        # Section _index.md (with optional Avataranika)
        gj_sec_parts = [
            f'''---
title: "{yaml_escape(gj_sec_title)}"
linkTitle: "{yaml_escape(gj_sec_title)}"
description: "શ્રીહરિલીલાકલ્પતરુ — {yaml_escape(gj_sec_title)} ({str(expected).translate(TO_GUJ_DIGITS)} અધ્યાય)"
weight: {weight}
cascade:
  type: docs
---'''
        ]
        if av_san_md_gj or av_guj_md_gj:
            gj_sec_parts.append('## અવતરણિકા')
            if av_san_md_gj:
                gj_sec_parts.append('### સંસ્કૃત શ્લોક\n\n' + av_san_md_gj)
            if av_guj_md_gj:
                gj_sec_parts.append('### ગુજરાતી અનુવાદ\n\n' + av_guj_md_gj)
        gj_sec_parts.append(f'## અધ્યાય સૂચિ\n\n| ક્રમ | અધ્યાય | વિષય |\n| --- | --- | --- |\n' + '\n'.join(gj_rows))

        en_sec_parts = [
            f'''---
title: "{yaml_escape(en_sec_title)}"
linkTitle: "{yaml_escape(en_sec_title)}"
description: "Śrīharilīlā Kalpataru — {yaml_escape(en_sec_title)} ({expected} Adhyāyas)"
weight: {weight}
cascade:
  type: docs
---'''
        ]
        if av_san_md_en or av_guj_md_en:
            en_sec_parts.append('## Avataraṇikā (Introduction)')
            if av_san_md_en:
                en_sec_parts.append('### Sanskrit Verses (IAST)\n\n' + av_san_md_en)
            if av_guj_md_en:
                en_sec_parts.append('### Gujarati Translation (IAST)\n\n' + av_guj_md_en)
        en_sec_parts.append(f'## Index of Adhyāyas\n\n| # | Adhyāya | Summary |\n| --- | --- | --- |\n' + '\n'.join(en_rows))

        with open(os.path.join(gj_sec_dir, '_index.md'), 'w', encoding='utf-8') as f:
            f.write(re.sub(r'\n{3,}', '\n\n', '\n\n'.join(gj_sec_parts)).rstrip() + '\n')
        with open(os.path.join(en_sec_dir, '_index.md'), 'w', encoding='utf-8') as f:
            f.write(re.sub(r'\n{3,}', '\n\n', '\n\n'.join(en_sec_parts)).rstrip() + '\n')

        book_gj_rows.append(f'| {str(weight).translate(TO_GUJ_DIGITS)} | [{gj_sec_title}]({slug}/) | {str(expected).translate(TO_GUJ_DIGITS)} |')
        book_en_rows.append(f'| {weight} | [{en_sec_title}]({slug}/) | {expected} |')

    if not args.dry_run:
        with open(os.path.join(gj_book_dir, '_index.md'), 'w', encoding='utf-8') as f:
            f.write(f'''---
title: "શ્રીહરિલીલા કલ્પતરુ"
linkTitle: "શ્રીહરિલીલા કલ્પતરુ"
description: "આદિ આચાર્ય શ્રી રઘુવીરજી મહારાજ વિરચિત (ભાગ ૧ થી ૪ સંપૂર્ણ — ૧૨ સ્કંધ તથા માહાત્મ્ય)"
weight: 4
cascade:
  type: docs
---

આદિ આચાર્ય **શ્રી રઘુવીરજી મહારાજ** વિરચિત **શ્રીહરિલીલા કલ્પતરુ** (સંપૂર્ણ ચાર ભાગ — માહાત્મ્ય સહિત બાર સ્કંધ, કુલ ૬૪૮ અધ્યાય) અહીં સંસ્કૃત શ્લોક તથા ગુજરાતી અનુવાદ સહિત અધ્યાયવાર વાંચી અને શોધી શકાય છે.

## સ્કંધ સૂચિ

| ક્રમ | વિભાગ | અધ્યાય |
| --- | --- | --- |
{chr(10).join(book_gj_rows)}
''')
        with open(os.path.join(en_book_dir, '_index.md'), 'w', encoding='utf-8') as f:
            f.write(f'''---
title: "Shriharilila Kalpataru"
linkTitle: "Shriharilila Kalpataru"
description: "Composed by Ādi Ācārya Śrī Raghuvīrajī Mahārāj (Complete Parts 1–4 — Māhātmya & 12 Skandhas in IAST)"
weight: 4
cascade:
  type: docs
---

Read and search the complete **Śrīharilīlā Kalpataru** composed by **Ādi Ācārya Śrī Raghuvīrajī Mahārāj** (Parts 1–4 merged: Māhātmya and all 12 Skandhas, 648 Adhyāyas) with Sanskrit verses and Gujarati translation in Romanized (IAST) English transliteration.

## Index of Skandhas

| # | Section | Adhyāyas |
| --- | --- | --- |
{chr(10).join(book_en_rows)}
''')
        print(f'Successfully wrote {total_written} Adhyays (bilingual) to {gj_book_dir} and {en_book_dir}')


if __name__ == '__main__':
    main()
