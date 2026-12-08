import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '..', '..'))
sys.path.insert(0, SCRIPT_DIR)

import shree_decoder as sd
from guj_to_iast import guj_to_iast, GUJ_DIGITS, TO_GUJ_DIGITS

DEFAULT_GJ_ROOT = os.path.join(REPO_ROOT, 'content', 'gj', 'vachnamrut')
DEFAULT_EN_ROOT = os.path.join(REPO_ROOT, 'content', 'en', 'vachnamrut')
GJ_ROOT = DEFAULT_GJ_ROOT
EN_ROOT = DEFAULT_EN_ROOT
FONT_FAM = {}

PRAKARAN_META = [
    # (page_start, page_end, slug, gj_title, en_title, weight, expected_count)
    (94, 257, 'gadhda-pratham', 'ગઢડા પ્રથમ પ્રકરણ', 'Gaḍhaḍā Pratham Prakaraṇ', 2, 78),
    (258, 300, 'sarangpur', 'સારંગપુર પ્રકરણ', 'Sāraṅgapur Prakaraṇ', 3, 18),
    (301, 331, 'kariyani', 'કારિયાણી પ્રકરણ', 'Kāriyāṇī Prakaraṇ', 4, 12),
    (332, 401, 'loya', 'લોયા પ્રકરણ', 'Loyā Prakaraṇ', 5, 18),
    (402, 431, 'panchala', 'પંચાળા પ્રકરણ', 'Pañcāḷā Prakaraṇ', 6, 7),
    (432, 581, 'gadhda-madhya', 'ગઢડા મધ્ય પ્રકરણ', 'Gaḍhaḍā Madhya Prakaraṇ', 7, 67),
    (582, 621, 'vartal', 'વરતાલ પ્રકરણ', 'Varatāl Prakaraṇ', 8, 20),
    (622, 628, 'amdavad', 'અમદાવાદ પ્રકરણ', 'Amadāvād Prakaraṇ', 9, 3),
    (629, 727, 'gadhda-antya', 'ગઢડા અંત્ય પ્રકરણ', 'Gaḍhaḍā Antya Prakaraṇ', 10, 39),
]


def to_guj_num(n: int) -> str:
    return str(n).translate(TO_GUJ_DIGITS)


def clean_yaml_str(s: str) -> str:
    s = re.sub(r'\s+', ' ', s).strip()
    return s.replace('\\', '\\\\').replace('"', '\\"')


def decode_line_spans(spans):
    """Decode sorted XML spans on one visual line, joining adjacent same-script spans."""
    cleaned = []
    for l, wd, fam, txt in spans:
        if '0769' in fam and wd <= 20 and cleaned and l < cleaned[-1][0] + cleaned[-1][1]:
            continue
        cleaned.append((l, wd, fam, txt))
    if not cleaned:
        return '', set(), 0
    fams = {c[2] for c in cleaned}
    x0 = cleaned[0][0]
    buf_fam = None
    buf_txt = []
    parts = []
    for l, wd, fam, txt in cleaned:
        kind = 'DEV' if 'DEV' in fam else 'GUJ'
        if buf_fam == kind:
            buf_txt.append(txt)
        else:
            if buf_txt:
                raw = ''.join(buf_txt)
                parts.append(sd.decode_shree_dev7(raw) if buf_fam == 'DEV' else sd.decode_shree_guj7(raw))
            buf_fam = kind
            buf_txt = [txt]
    if buf_txt:
        raw = ''.join(buf_txt)
        parts.append(sd.decode_shree_dev7(raw) if buf_fam == 'DEV' else sd.decode_shree_guj7(raw))
    line = ''.join(parts)
    line = re.sub(r'\s+', ' ', line).strip()
    return line, fams, x0


def extract_page_lines(page):
    w = int(page.attrib['width'])
    lines = defaultdict(list)
    for t in page.findall('text'):
        l = int(t.attrib['left'])
        top = int(t.attrib['top'])
        wd = int(t.attrib['width'])
        fam = FONT_FAM.get(t.attrib.get('font', ''), '')
        if 0 <= l < w and top >= 68 and 'BrushScript' not in fam:
            lines[round(top / 5)].append((l, wd, fam, ''.join(t.itertext())))
    res = []
    for k in sorted(lines):
        sp = sorted(lines[k], key=lambda x: x[0])
        txt, fams, x0 = decode_line_spans(sp)
        if txt:
            res.append((k * 5, x0, fams, txt))
    return res


def is_prakaran_banner(txt, fams):
    if 'પ્રકરણ' in txt and 'ઇતિ' not in txt and 'સમાપ્ત' not in txt and 'શ્રીહરિ' not in txt:
        if any('0769' in f or '3315' in f for f in fams):
            return True
    if txt in ('ભગવાન શ્રીસ્વામિનારાયણનાં વચનામૃત', '॥ श्रीस्वामिनारायणो विजयतेतराम् ॥'):
        return True
    return False


def format_blocks(raw_lines):
    """Convert raw (y, x0, fams, text) lines into clean markdown blocks for prose, verses, and colophons."""
    blocks = []
    cur_para = []
    cur_type = None  # 'prose', 'verse', 'heading'
    prev_y = None

    def flush():
        nonlocal cur_para, cur_type
        if not cur_para:
            return
        if cur_type == 'verse':
            joined = []
            for v in cur_para:
                joined.append('> ' + v)
            blocks.append('  \n'.join(joined))
        else:
            # Join prose lines, smoothing hyphen breaks across PDF line wraps
            merged = ''
            for ln in cur_para:
                if not merged:
                    merged = ln
                elif merged.endswith('-'):
                    merged = merged[:-1] + ln
                elif ln.startswith('-'):
                    merged = merged + ln
                else:
                    merged += ' ' + ln
            merged = re.sub(r'\s+', ' ', merged).strip()
            if merged:
                blocks.append(merged)
        cur_para = []
        cur_type = None

    for pnum, y, x0, fams, txt in raw_lines:
        if is_prakaran_banner(txt, fams):
            prev_y = y
            continue
        # Detect closing colophon line (॥ ઇતિ વચનામૃતમ્ ॥ ...)
        if 'ઇતિ વચનામૃતમ્' in txt or 'પ્રકરણમ્ સમાપ્તમ્' in txt or 'ઉપોદ્ઘાત-પ્રકરણમ્' in txt or 'वचनामृतानि संपुर्णानि' in txt:
            # Split inline prose before ॥ ઇતિ વચનામૃતમ્
            idx = txt.find('॥')
            if idx == -1:
                idx = txt.find('ઇતિ વચનામૃતમ્')
            before = txt[:idx].strip()
            after = txt[idx:].strip()
            if before:
                if cur_type == 'verse':
                    flush()
                    cur_type = 'prose'
                elif not cur_type:
                    cur_type = 'prose'
                cur_para.append(before)
            flush()
            # Separate trailing प्रકરણ સમાપ્ત lines cleanly
            blocks.append(f'> *{after}*')
            prev_y = y
            continue

        is_dev = any('DEV' in f for f in fams) and not any('GUJ' in f for f in fams)
        looks_verse = (
            is_dev
            or (x0 >= 66 and (txt.endswith('।') or txt.endswith('॥') or '॥' in txt))
            or (any('3315' in f for f in fams) and ('।' in txt or '॥' in txt))
        )
        new_page_or_gap = prev_y is not None and (y < prev_y or y - prev_y >= 28)
        new_indent = x0 >= 66 and not looks_verse

        if looks_verse:
            if cur_type != 'verse':
                flush()
                cur_type = 'verse'
            cur_para.append(txt)
        else:
            if cur_type == 'verse':
                flush()
                cur_type = 'prose'
            elif cur_type == 'prose' and (new_indent or (new_page_or_gap and y >= prev_y and x0 >= 64)):
                flush()
                cur_type = 'prose'
            elif not cur_type:
                cur_type = 'prose'
            cur_para.append(txt)
        prev_y = y

    flush()
    # Prevent consecutive blockquote blocks from triggering MD028/no-blanks-blockquote
    cleaned_blocks = []
    for blk in blocks:
        if cleaned_blocks and cleaned_blocks[-1].startswith('>') and blk.startswith('>'):
            cleaned_blocks.append('---')
        cleaned_blocks.append(blk)
    return cleaned_blocks


def parse_vachnamrut_heading(txt: str):
    """Parse 'વચનામૃત ૧ : અખંડ વૃત્તિનું' / 'ચનામૃત ૫' / 'વચનામતૃ ૨૬મું : ...'."""
    t = re.sub(r'^(?:વચનામૃત|વચનામતૃ|ચનામૃત)\s*[-\u2013]?\s*', '', txt).strip()
    if ':' in t:
        left, right = t.split(':', 1)
    else:
        left, right = t, ''
    # Map ordinal words પહેલું..બાવીસમું? PDF mostly uses બીજું (2), ૧ (1), etc.
    ord_map = {'પહેલું': 1, 'બીજું': 2, 'ત્રીજું': 3, 'ચોથું': 4}
    left_s = left.strip()
    num = None
    for k, v in ord_map.items():
        if k in left_s:
            num = v
            break
    if num is None:
        m = re.search(r'([૦-૯0-9]+)', left_s)
        if m:
            num = int(m.group(1).translate(GUJ_DIGITS))
    subtitle = re.sub(r'^[\-\s:]+', '', right).strip()
    return num, subtitle


def translate_blocks_to_en(blocks):
    en_blocks = []
    for b in blocks:
        if b.startswith('> *') and b.endswith('*'):
            inner = b[3:-1].strip()
            en_blocks.append(f'> *{guj_to_iast(inner)}*')
        elif b.startswith('> '):
            lines = [ln[2:] if ln.startswith('> ') else ln for ln in b.split('  \n')]
            en_blocks.append('  \n'.join('> ' + guj_to_iast(ln) for ln in lines))
        else:
            en_blocks.append(guj_to_iast(b))
    return en_blocks


def main():
    global GJ_ROOT, EN_ROOT, FONT_FAM
    parser = argparse.ArgumentParser(description='Convert Shree-Lipi Vachnamrut XML to bilingual Hextra Markdown.')
    parser.add_argument('--xml', required=True, help='Path to pdftohtml -xml output of Vachnamrut.pdf')
    parser.add_argument('--gj-out', default=DEFAULT_GJ_ROOT, help='Gujarati output directory')
    parser.add_argument('--en-out', default=DEFAULT_EN_ROOT, help='English IAST output directory')
    parser.add_argument('--dry-run', action='store_true', help='Parse and print stats without writing files')
    args = parser.parse_args()

    GJ_ROOT = args.gj_out
    EN_ROOT = args.en_out
    dry_run = args.dry_run

    tree = ET.parse(args.xml)
    root = tree.getroot()
    FONT_FAM = {fs.attrib['id']: fs.attrib.get('family', '') for fs in root.findall('.//fontspec')}
    pages_by_num = {}
    for page in root.findall('page'):
        pnum = int(page.attrib['number'])
        if 56 <= pnum <= 734:
            pages_by_num[pnum] = extract_page_lines(page)

    # 1. Paratharo (p. 56..93)
    paratharo_lines = []
    for p in range(56, 94):
        for y, x0, fams, txt in pages_by_num[p]:
            if txt == 'વચનામૃત પરથારો':
                continue
            paratharo_lines.append((p, y, x0, fams, txt))
    paratharo_blocks = format_blocks(paratharo_lines)

    # 2. Nine Prakarans (p. 94..727)
    prakarans = []
    for p_start, p_end, slug, gj_title, en_title, weight, exp_count in PRAKARAN_META:
        all_lines = []
        for p in range(p_start, p_end + 1):
            for y, x0, fams, txt in pages_by_num[p]:
                all_lines.append((p, y, x0, fams, txt))

        # Split into discourses by 0769 heading matching Vachnamrut N
        discourses = []
        cur_disc = None
        for p, y, x0, fams, txt in all_lines:
            is_h = (
                any('0769' in f or '3315' in f for f in fams)
                and re.match(r'^(?:વચનામૃત|વચનામતૃ|ચનામૃત)(?=\s|[-\u2013:૦-૯0-9])', txt)
                and 'ઇતિ વચનામૃત' not in txt
                and 'પ્રકરણ' not in txt
            )
            if is_h:
                # Special split check for p.726-727 closing verses after ગઢડા અંત્ય ૩૯
                num, subtitle = parse_vachnamrut_heading(txt)
                if cur_disc:
                    discourses.append(cur_disc)
                cur_disc = {'num': num or (len(discourses) + 1), 'subtitle': subtitle, 'lines': []}
            else:
                if cur_disc is not None:
                    cur_disc['lines'].append((p, y, x0, fams, txt))
        if cur_disc:
            discourses.append(cur_disc)

        # In ગઢડા અંત્ય 39, move p.727 Sanskrit Granthotpatti shlokas after સમાપ્તમ્? Keep them or move cleanly.
        assert len(discourses) == exp_count, f'{slug}: got {len(discourses)} expected {exp_count}'
        prakarans.append((slug, gj_title, en_title, weight, discourses))

    # 3. Khagol Bhugol (p. 728..734)
    khagol_lines = []
    for p in range(728, 735):
        for y, x0, fams, txt in pages_by_num[p]:
            if 'ખગોળ ભૂગોળ' in txt:
                continue
            khagol_lines.append((p, y, x0, fams, txt))
    khagol_blocks = format_blocks(khagol_lines)

    print(f'Parsed cleanly: Paratharo ({len(paratharo_blocks)} blocks), '
          f'{sum(len(d[4]) for d in prakarans)} discourses across {len(prakarans)} Prakarans, '
          f'Khagol Bhugol ({len(khagol_blocks)} blocks).')

    if dry_run:
        print('Sample Gadhda Pratham 1 GJ first 3 blocks:')
        b1 = format_blocks(prakarans[0][4][0]['lines'])
        for b in b1[:3]:
            print('  ---', b[:140])
        print('Sample Gadhda Pratham 1 EN first 3 blocks:')
        for b in translate_blocks_to_en(b1[:3]):
            print('  ---', b[:140])
        return

    # Remove old stub files in gadhda-pratham/
    gp_dir = os.path.join(GJ_ROOT, 'gadhda-pratham')
    if os.path.isdir(gp_dir):
        for fn in os.listdir(gp_dir):
            if fn.startswith('gadhda-pratham-'):
                os.remove(os.path.join(gp_dir, fn))

    os.makedirs(GJ_ROOT, exist_ok=True)
    os.makedirs(EN_ROOT, exist_ok=True)

    # Write Paratharo
    for lang, root_dir, title, desc, blks in [
        (
            'gj', GJ_ROOT,
            'વચનામૃત પરથારો (ઉપોદ્ઘાત)',
            'શ્રીહરિ જીવનવૃત્તાંત અને વચનામૃત ઉપોદ્ઘાત પ્રકરણ',
            paratharo_blocks,
        ),
        (
            'en', EN_ROOT,
            'Vacanāmṛt Parathāro (Upodghāt)',
            'Śrīhari Jīvanavṛttānt and Vacanāmṛt Upodghāt Prakaraṇ',
            translate_blocks_to_en(paratharo_blocks),
        ),
    ]:
        with open(os.path.join(root_dir, 'paratharo.md'), 'w', encoding='utf-8') as f:
            f.write(
                f'---\ntitle: "{clean_yaml_str(title)}"\nlinkTitle: "{clean_yaml_str(title)}"\n'
                f'description: "{clean_yaml_str(desc)}"\nweight: 1\n---\n\n'
                + '\n\n'.join(blks) + '\n'
            )

    # Write Khagol Bhugol
    for lang, root_dir, title, desc, blks in [
        (
            'gj', GJ_ROOT,
            'ખગોળ ભૂગોળનું વચનામૃત',
            'ચૌદ લોક, જંબૂદ્વીપ, ભારતવર્ષ અને કાળગણનાનું વર્ણન',
            khagol_blocks,
        ),
        (
            'en', EN_ROOT,
            'Khagoḷ Bhūgoḷnuṁ Vacanāmṛt',
            'Caud Lok, Jambūdvīp, Bhāratavarṣa and kāḷagaṇanānuṁ varṇan',
            translate_blocks_to_en(khagol_blocks),
        ),
    ]:
        with open(os.path.join(root_dir, 'khagol-bhugol.md'), 'w', encoding='utf-8') as f:
            f.write(
                f'---\ntitle: "{clean_yaml_str(title)}"\nlinkTitle: "{clean_yaml_str(title)}"\n'
                f'description: "{clean_yaml_str(desc)}"\nweight: 11\n---\n\n'
                + '\n\n'.join(blks) + '\n'
            )

    # Write Prakarans & Discourses
    gj_book_rows = ['| ૧ | [વચનામૃત પરથારો (ઉપોદ્ઘાત)](paratharo/) | ૧ (ઉપોદ્ઘાત) |']
    en_book_rows = ['| 1 | [Vacanāmṛt Parathāro (Upodghāt)](paratharo/) | Intro |']

    for slug, gj_title, en_title, weight, discourses in prakarans:
        gj_sec = os.path.join(GJ_ROOT, slug)
        en_sec = os.path.join(EN_ROOT, slug)
        os.makedirs(gj_sec, exist_ok=True)
        os.makedirs(en_sec, exist_ok=True)

        gj_rows = []
        en_rows = []

        for d in discourses:
            num = d['num']
            gj_sub = d['subtitle'] or f'વચનામૃત {to_guj_num(num)}'
            en_sub = guj_to_iast(gj_sub)
            blocks = format_blocks(d['lines'])
            en_blocks = translate_blocks_to_en(blocks)

            gj_num = to_guj_num(num)
            gj_short = gj_title.replace(' પ્રકરણ', '')
            en_short = en_title.replace(' Prakaraṇ', '')

            gj_doc_title = f'{gj_short} {gj_num} | {gj_sub}'
            gj_link_title = f'{gj_num}. {gj_sub}'
            en_doc_title = f'{en_short} {num} | {en_sub}'
            en_link_title = f'{num}. {en_sub}'

            fname = f'vachnamrut-{num:03d}.md'
            # First prose snippet as concise description
            gj_desc = next((b for b in blocks if not b.startswith('>')), gj_sub)[:180]
            en_desc = next((b for b in en_blocks if not b.startswith('>')), en_sub)[:180]

            with open(os.path.join(gj_sec, fname), 'w', encoding='utf-8') as f:
                f.write(
                    f'---\ntitle: "{clean_yaml_str(gj_doc_title)}"\n'
                    f'linkTitle: "{clean_yaml_str(gj_link_title)}"\n'
                    f'description: "{clean_yaml_str(gj_desc)}"\n'
                    f'weight: {num}\n---\n\n'
                    + '\n\n'.join(blocks) + '\n'
                )
            with open(os.path.join(en_sec, fname), 'w', encoding='utf-8') as f:
                f.write(
                    f'---\ntitle: "{clean_yaml_str(en_doc_title)}"\n'
                    f'linkTitle: "{clean_yaml_str(en_link_title)}"\n'
                    f'description: "{clean_yaml_str(en_desc)}"\n'
                    f'weight: {num}\n---\n\n'
                    + '\n\n'.join(en_blocks) + '\n'
                )

            safe_gj_sub = gj_sub.replace('|', '\\|')
            safe_en_sub = en_sub.replace('|', '\\|')
            gj_rows.append(f'| {gj_num} | [{safe_gj_sub}](vachnamrut-{num:03d}/) |')
            en_rows.append(f'| {num} | [{safe_en_sub}](vachnamrut-{num:03d}/) |')

        # Prakaran _index.md
        with open(os.path.join(gj_sec, '_index.md'), 'w', encoding='utf-8') as f:
            f.write(
                f'---\ntitle: "{clean_yaml_str(gj_title)}"\n'
                f'linkTitle: "{clean_yaml_str(gj_title)}"\n'
                f'description: "શ્રીમદ્ સત્સંગિજીવન પરમહંસ સંહિતા અંતર્ગત {gj_title} ({to_guj_num(len(discourses))} વચનામૃત)"\n'
                f'weight: {weight}\n---\n\n'
                f'**{gj_title}**નાં {to_guj_num(len(discourses))} વચનામૃત અહીં વાંચી અને શોધી શકાય છે.\n\n'
                f'## વચનામૃત સૂચિ\n\n| ક્રમ | વચનામૃત |\n| --- | --- |\n'
                + '\n'.join(gj_rows) + '\n'
            )
        with open(os.path.join(en_sec, '_index.md'), 'w', encoding='utf-8') as f:
            f.write(
                f'---\ntitle: "{clean_yaml_str(en_title)}"\n'
                f'linkTitle: "{clean_yaml_str(en_title)}"\n'
                f'description: "{clean_yaml_str(en_title)} ({len(discourses)} discourses in IAST transliteration)"\n'
                f'weight: {weight}\n---\n\n'
                f'Read all {len(discourses)} discourses of **{en_title}** in Romanized (IAST) English transliteration.\n\n'
                f'## Index of Discourses\n\n| # | Discourse |\n| --- | --- |\n'
                + '\n'.join(en_rows) + '\n'
            )

        gj_book_rows.append(f'| {to_guj_num(weight)} | [{gj_title}]({slug}/) | {to_guj_num(len(discourses))} |')
        en_book_rows.append(f'| {weight} | [{en_title}]({slug}/) | {len(discourses)} |')

    gj_book_rows.append('| ૧૧ | [ખગોળ ભૂગોળનું વચનામૃત](khagol-bhugol/) | ૧ |')
    en_book_rows.append('| 11 | [Khagoḷ Bhūgoḷnuṁ Vacanāmṛt](khagol-bhugol/) | 1 |')

    # Book root _index.md
    with open(os.path.join(GJ_ROOT, '_index.md'), 'w', encoding='utf-8') as f:
        f.write(
            '---\ntitle: "વચનામૃત"\nlinkTitle: "વચનામૃત"\n'
            'description: "ભગવાન શ્રીસ્વામિનારાયણનાં ૨૬૨ વચનામૃત (ઉપોદ્ઘાત-પરથારો તથા ખગોળ-ભૂગોળ સહિત)"\n'
            'weight: 3\ncascade:\n  type: docs\n---\n\n'
            'ભગવાન **શ્રીસ્વામિનારાયણ**નાં ઉપદેશામૃત સમાન **૨૬૨ વચનામૃત**, ઉપોદ્ઘાત (પરથારો) તથા ખગોળ-ભૂગોળનું વચનામૃત અહીં પ્રકરણવાર વાંચી અને શોધી શકાય છે.\n\n'
            '## પ્રકરણ સૂચિ\n\n| ક્રમ | પ્રકરણ | વચનામૃત |\n| --- | --- | --- |\n'
            + '\n'.join(gj_book_rows) + '\n'
        )
    with open(os.path.join(EN_ROOT, '_index.md'), 'w', encoding='utf-8') as f:
        f.write(
            '---\ntitle: "Vachnamrut"\nlinkTitle: "Vachnamrut"\n'
            'description: "262 discourses of Bhagavān Śrī Svāminārāyaṇ (with Parathāro & Khagoḷ-Bhūgoḷ in IAST transliteration)"\n'
            'weight: 3\ncascade:\n  type: docs\n---\n\n'
            'Read and search all **262 discourses** of Bhagavān Śrī Svāminārāyaṇ in **Vacanāmṛt** (including Upodghāt Parathāro and Khagoḷ-Bhūgoḷ) in Romanized (IAST) English transliteration.\n\n'
            '## Index of Prakaraṇs\n\n| # | Prakaraṇ | Discourses |\n| --- | --- | --- |\n'
            + '\n'.join(en_book_rows) + '\n'
        )
    print('Wrote all Vachnamrut GJ & EN Markdown files successfully.')


if __name__ == '__main__':
    main()
