#!/usr/bin/env python3
"""Convert 'શ્રીજી મહારાજના ચરિત્રો.pdf' (Sulekh XML) into bilingual Hugo Hextra articles.

Structure produced under content/{gj,en}/shriji-maharajna-charitro/:
  _index.md                         (book home, overview & section table)
  prastavana.md                     (PDF p. 10–13: પ્રસ્તાવના)
  jivankavan.md                     (PDF p. 14–55: સદ્ગુરુ શ્રીપરમચૈતન્યાનંદસ્વામીનું જીવનકવન)
  darbargadh/
    _index.md                       (દરબારગઢનાં ચરિત્રો — 1–163)
    charitra-001.md .. charitra-163.md
  gadhpur-gam/
    _index.md                       (ગઢપુર ગામનાં ચરિત્રો — 164–252)
    charitra-164.md .. charitra-252.md
  prasadisthan/
    _index.md                       (લીલાની પુરવણી — પ્રસાદીસ્થાન 253–498)
    gadhpur-sim.md                  (253–334: ગઢપુરની સીમનાં પ્રસાદીસ્થાન — 82)
    lakshmivadi.md                  (335–380: લક્ષ્મીવાડીનાં પ્રસાદીસ્થાન — 46)
    ghela-nadi.md                   (381–498: ઘેલા નદીનાં પ્રસાદીસ્થાન — 118)
"""

import argparse
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from sulekh_decoder import (  # noqa: E402
    decode_sulekh_dev,
    decode_sulekh_guj,
    is_devanagari_font,
    is_sulekh_guj_font,
)
from guj_to_iast import guj_to_iast  # noqa: E402

GUJ_DIGITS = str.maketrans('0123456789', '૦૧૨૩૪૫૬૭૮૯')
ASC_DIGITS = str.maketrans('૦૧૨૩૪૫૬૭૮૯', '0123456789')


def to_guj_num(n) -> str:
    return str(n).translate(GUJ_DIGITS)


def to_int(s: str) -> int:
    return int(s.translate(ASC_DIGITS))


def yaml_escape(s: str) -> str:
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ').strip()


def clean_guj_text(text: str) -> str:
    # Fix common PDF typist digit-for-letter substitutions (e.g. '૫ર' -> 'પર', '૫ડ' -> 'પડ')
    text = re.sub(r'૫([રડણતમસવલકગચજધનભહશષ])', r'પ\1', text)
    text = re.sub(r'([અ-હ])૫([ાિીુૂૃેૈોૌં]?)', r'\1પ\2', text)
    # Collapse excess spaces
    text = re.sub(r'[ \t]{2,}', ' ', text)
    # Fix spacing around punctuation and quotes
    text = re.sub(r' +([,;:.!?।॥)])', r'\1', text)
    text = re.sub(r'\( +', '(', text)
    # Strip trailing colons inside standalone stray spaces
    text = text.replace('“ ', '“').replace(' ”', '”')
    text = text.replace('‘ ', '‘').replace(' ’', '’')
    # Normalize curly quote mismatch where Sulekh used " on open and ' on close
    return text.strip()


def is_bold_family(fam: str) -> bool:
    return any(k in fam for k in ('bold', 'Bold', 'XtraBold', 'Heading', 'Saral_Bold', 'EE_Bold', 'NN_Bold', 'GG_Bold'))


def is_skip_family(fam: str) -> bool:
    return any(k in fam for k in ('BORDER', 'Arial-Black', 'ArialBlack', 'MinionPro'))


def classify_span(fam: str) -> str:
    """Return semantic role of a span's font family."""
    if 'EE_Bold' in fam:
        return 'location'
    if 'JJ_XtraBold' in fam:
        return 'title'
    if 'Heading' in fam or 'Saral_Bold' in fam:
        return 'heading'
    if 'NN_Bold' in fam or 'GG_Bold' in fam:
        return 'note'
    if is_devanagari_font(fam):
        return 'dev'
    if 'Regular_Bold' in fam or 'Regular_SULEKH' in fam:
        return 'verse'
    return 'body'


@dataclass
class Span:
    top: int
    left: int
    width: int
    fam: str
    role: str
    text: str
    is_bold: bool
    is_dev: bool


@dataclass
class Line:
    page: int
    top: int
    left: int
    role: str
    is_dev: bool
    is_bold: bool
    text: str
    spans: list = field(default_factory=list)


def extract_page_lines(page_el, page_num: int, fontspec: dict, header_cutoff: int = 75) -> list[Line]:
    raw_spans: list[Span] = []
    seen_coords = set()

    for t in page_el.findall('text'):
        top = int(t.attrib.get('top', 0))
        left = int(t.attrib.get('left', 0))
        width = int(t.attrib.get('width', 0))
        fam = fontspec.get(t.attrib.get('font', ''), '')
        if is_skip_family(fam):
            continue
        if top < header_cutoff:
            continue
        raw = ''.join(t.itertext())
        if not raw.strip():
            continue
        # Skip standalone page numbers from TimesNewRoman
        if 'TimesNewRoman' in fam and raw.strip().isdigit():
            continue
        # Deduplicate faux-bold overlays
        key = (round(top / 3), round(left / 3), raw.strip())
        if key in seen_coords:
            continue
        seen_coords.add(key)

        if is_devanagari_font(fam):
            dec = decode_sulekh_dev(raw)
            is_dev = True
        elif is_sulekh_guj_font(fam):
            dec = decode_sulekh_guj(raw)
            is_dev = False
        else:
            dec = raw
            is_dev = False

        if not dec.strip():
            continue
        # Drop pure decorative bullet dots or tiny dashes used between sections
        if dec.strip() in ('•', '—', '–', '-', '…', '.'):
            continue

        raw_spans.append(Span(
            top=top,
            left=left,
            width=width,
            fam=fam,
            role=classify_span(fam),
            text=dec,
            is_bold=is_bold_family(fam),
            is_dev=is_dev,
        ))

    if not raw_spans:
        return []

    # Group spans into horizontal visual lines (tolerance 12 px)
    raw_spans.sort(key=lambda s: (s.top, s.left))
    groups: list[list[Span]] = []
    for sp in raw_spans:
        if groups and abs(sp.top - groups[-1][0].top) <= 12:
            groups[-1].append(sp)
        else:
            groups.append([sp])

    lines: list[Line] = []
    for grp in groups:
        grp.sort(key=lambda s: s.left)
        # Merge text respecting spacing
        pieces = []
        for idx, sp in enumerate(grp):
            txt = sp.text
            if idx > 0:
                prev = grp[idx - 1]
                gap = sp.left - (prev.left + prev.width)
                if not pieces[-1].endswith((' ', '\n', '“', '‘', '(')) and not txt.startswith((' ', ',', ';', ':', '.', '!', '?', '।', '॥', ')', '”', '’')):
                    if gap >= 2 or prev.is_bold != sp.is_bold:
                        pieces.append(' ')
            pieces.append(txt)
        full_text = clean_guj_text(''.join(pieces))
        if not full_text:
            continue

        # Determine dominant role for the line
        roles = [s.role for s in grp]
        if 'location' in roles and len([s for s in grp if s.role == 'location']) >= len(grp) / 2:
            role = 'location'
        elif 'title' in roles:
            role = 'title'
        elif 'heading' in roles:
            role = 'heading'
        elif 'dev' in roles and all(s.is_dev or len(s.text.strip()) <= 2 for s in grp):
            role = 'dev'
        elif 'verse' in roles:
            role = 'verse'
        else:
            role = 'body'

        lines.append(Line(
            page=page_num,
            top=grp[0].top,
            left=grp[0].left,
            role=role,
            is_dev=all(s.is_dev for s in grp),
            is_bold=all(s.is_bold for s in grp),
            text=full_text,
            spans=grp,
        ))
    return lines


def format_inline_bold(line: Line) -> str:
    """Format a body line, keeping genuinely inline bold spans wrapped in **...**."""
    if line.is_bold or line.role != 'body' or not any(s.is_bold for s in line.spans):
        return line.text

    # Avoid bolding single punctuation marks or lone numbers that leak from formatting
    parts = []
    for idx, sp in enumerate(line.spans):
        txt = sp.text
        if idx > 0:
            prev = line.spans[idx - 1]
            gap = sp.left - (prev.left + prev.width)
            if not parts[-1][0].endswith((' ', '“', '‘', '(')) and not txt.startswith((' ', ',', ';', ':', '.', '!', '?', '।', '॥', ')', '”', '’')):
                if gap >= 2 or prev.is_bold != sp.is_bold:
                    parts.append((' ', False))
        use_bold = sp.is_bold and len(re.sub(r'[\s\W]+', '', txt)) >= 2
        parts.append((txt, use_bold))

    # Merge adjacent segments with same bold state
    merged = []
    for txt, b in parts:
        if merged and merged[-1][1] == b:
            merged[-1] = (merged[-1][0] + txt, b)
        else:
            merged.append((txt, b))

    out = []
    for txt, b in merged:
        if b:
            lead = txt[:len(txt) - len(txt.lstrip())]
            trail = txt[len(txt.rstrip()):]
            core = clean_guj_text(txt)
            if core:
                out.append(f'{lead}**{core}**{trail}')
        else:
            out.append(txt)
    return clean_guj_text(''.join(out))


def fix_line_break_join(prev: str, curr: str) -> str:
    if prev.endswith('-') and len(prev) >= 2 and prev[-2] != ' ':
        joined = prev[:-1] + curr
    else:
        joined = prev + ' ' + curr
    # Merge adjacent bold markers split across wrapped PDF lines (e.g. "**foo** **bar**" -> "**foo bar**")
    return re.sub(r'\*\*\s+\*\*', ' ', joined)


def join_markdown_blocks(blocks: list[tuple[str, str]]) -> str:
    """Render typed blocks into clean markdownlint-compliant Markdown."""
    out = []
    for kind, content in blocks:
        content = content.strip()
        if not content:
            continue
        if kind == 'location':
            out.append(f'> **સ્થળનિર્દેશ:** {content}')
        elif kind == 'h2':
            out.append(f'## {content}')
        elif kind == 'verse':
            # Use blockquote for single-line emphasized verse so markdownlint MD036 passes
            if '  \n' not in content and content.startswith('*') and content.endswith('*'):
                out.append(f'> {content}')
            else:
                out.append(content)
        elif kind == 'note':
            out.append(f'> *{content}*')
        else:
            out.append(re.sub(r'^(\d+)\.\s+', r'\1\\. ', content))
    return '\n\n'.join(out).strip() + '\n'


def render_blocks_en(blocks: list[tuple[str, str]]) -> str:
    """Render typed Gujarati blocks into clean Romanized IAST English Markdown."""
    out = []
    for kind, content in blocks:
        content = content.strip()
        if not content:
            continue
        if kind == 'location':
            out.append(f'> **Location:** {translit_md(content)}')
        elif kind == 'h2':
            out.append(f'## {translit_md(content)}')
        elif kind == 'verse':
            lines = [f'*{guj_to_iast(ln.strip().strip("*"), cap_after_dash=False)}*' for ln in content.split('  \n') if ln.strip()]
            if len(lines) == 1:
                out.append(f'> {lines[0]}')
            else:
                out.append('  \n'.join(lines))
        elif kind == 'note':
            out.append(f'> *{translit_md(content)}*')
        else:
            text = translit_md(content)
            out.append(re.sub(r'^(\d+)\.\s+', r'\1\\. ', text))
    return '\n\n'.join(out).strip() + '\n'


def translit_md(text: str) -> str:
    """Transliterate text while preserving Markdown **...** and *...* markers."""
    parts = re.split(r'(\*\*.*?\*\*|\*[^*]+\*)', text)
    out = []
    for p in parts:
        if p.startswith('**') and p.endswith('**') and len(p) > 4:
            out.append(f'**{guj_to_iast(p[2:-2], cap_after_dash=False)}**')
        elif p.startswith('*') and p.endswith('*') and len(p) > 2:
            out.append(f'*{guj_to_iast(p[1:-1], cap_after_dash=False)}*')
        else:
            out.append(guj_to_iast(p, cap_after_dash=False))
    return ''.join(out)


def lines_to_blocks(lines: list[Line], indent_threshold: int = 108) -> list[tuple[str, str]]:
    """Convert a sequence of lines into structured Markdown blocks."""
    blocks: list[tuple[str, str]] = []
    buf: list[str] = []
    buf_kind: str | None = None

    def flush():
        nonlocal buf, buf_kind
        if not buf or buf_kind is None:
            buf = []
            buf_kind = None
            return
        if buf_kind == 'verse':
            content = '  \n'.join(buf)
        elif buf_kind == 'location':
            joined = buf[0]
            for b in buf[1:]:
                joined = fix_line_break_join(joined, b)
            content = joined
        else:
            joined = buf[0]
            for b in buf[1:]:
                joined = fix_line_break_join(joined, b)
            content = joined
        blocks.append((buf_kind, content))
        buf = []
        buf_kind = None

    for ln in lines:
        txt = ln.text.strip()
        if not txt:
            continue
        if ln.role == 'location':
            if buf_kind != 'location':
                flush()
                buf_kind = 'location'
            buf.append(txt)
            continue
        if ln.role == 'heading':
            flush()
            blocks.append(('h2', txt.rstrip(':').strip()))
            continue
        if ln.role in ('dev', 'verse'):
            if buf_kind != 'verse':
                flush()
                buf_kind = 'verse'
            # Avoid wrapping bare "दोहा:" label in italics separately — keep clean
            buf.append(f'*{txt}*' if ln.role == 'dev' and not txt.startswith('*') else txt)
            continue
        if ln.role == 'note':
            flush()
            blocks.append(('note', txt))
            continue

        # Regular body line
        formatted = format_inline_bold(ln)
        if not formatted:
            continue
        # Detect paragraph break by left indent (or after colophon/danda-number closing)
        new_para = (
            buf_kind != 'body'
            or ln.left >= indent_threshold
            or (buf and re.search(r'॥[૦-૯0-9\-]+॥\s*$', buf[-1]))
        )
        if new_para:
            flush()
            buf_kind = 'body'
        buf.append(formatted)

    flush()
    return blocks


def parse_charitros(all_lines: list[Line]) -> list[dict]:
    """Split body lines (p. 108..591) into individual Charitro records."""
    charitros = []
    pending_location: list[Line] = []
    current = None
    in_title = False

    re_char_hdr = re.compile(r'^ચરિત્ર\s*નં\.?\s*([૦-૯0-9]+)(?:\s*-\s*([૦-૯0-9]+))?$')

    for ln in all_lines:
        txt = ln.text.strip()
        if not txt:
            continue
        # Stop at "॥ સમાપ્ત॥"
        if 'સમાપ્ત' in txt and ln.role == 'title':
            break
        # Skip intro banner on p. 108
        if ln.page == 108 and ln.top < 560:
            continue
        if ln.page == 108 and txt == 'અક્ષરઓરડીનાં ચરિત્રો':
            continue

        m = re_char_hdr.match(txt)
        if ln.role == 'heading' and m:
            if current is not None:
                charitros.append(current)
            start_n = to_int(m.group(1))
            end_n = to_int(m.group(2)) if m.group(2) else start_n
            current = {
                'start': start_n,
                'end': end_n,
                'location_lines': pending_location,
                'title_lines': [],
                'body_lines': [],
                'page': ln.page,
            }
            pending_location = []
            in_title = True
            continue

        # Location header BEFORE the next "ચરિત્ર નં.X"
        if ln.role == 'location':
            if current is None or len(current['body_lines']) > 0:
                pending_location.append(ln)
            else:
                current['location_lines'].append(ln)
            continue

        if current is None:
            continue

        if in_title and ln.role == 'title':
            current['title_lines'].append(txt)
            continue
        else:
            in_title = False

        # Trailing stray title lines right before a new Charitro heading? Keep as h2 if inside body
        if ln.role == 'title':
            current['body_lines'].append(Line(
                page=ln.page, top=ln.top, left=ln.left,
                role='heading', is_dev=False, is_bold=True,
                text=txt, spans=ln.spans,
            ))
            continue

        current['body_lines'].append(ln)

    if current is not None:
        charitros.append(current)
    return charitros


def parse_prasadisthan(all_lines: list[Line]) -> list[dict]:
    """Parse p. 592..628 into 3 Prasadisthan sections (253–334, 335–380, 381–498)."""
    sections = []
    current = None
    re_entry = re.compile(r'^([૦-૯0-9]{3})\.?(?:\s+(.*))?$')

    for ln in all_lines:
        txt = ln.text.strip()
        if not txt:
            continue
        # Stop at the summary count table on p. 628
        if ln.page == 628 and ('દરબારગઢનાં ચરિત્રો' in txt or 'કુલ:' in txt):
            break
        if txt == 'લીલાની પુરવણી':
            continue
        if ln.role == 'heading' and 'ગઢપુરની સીમમાં મહારાજ' in txt:
            current = {
                'slug': 'gadhpur-sim',
                'title_gj': 'ગઢપુરની સીમનાં પ્રસાદીસ્થાન (૨૫૩–૩૩૪)',
                'link_gj': '૧. ગઢપુરની સીમનાં પ્રસાદીસ્થાન',
                'title_en': 'Gaḍhapur-nī Sīm-nāṁ Prasādisthān (253–334)',
                'link_en': '1. Gaḍhapur Sīm Prasādisthān',
                'desc_gj': 'ગઢપુરની સીમમાં મહારાજ જ્યાં જ્યાં હર્યા-ફર્યા તે ૮૨ પ્રસાદીનાં સ્થાનક (નં. ૨૫૩ થી ૩૩૪)',
                'desc_en': 'All 82 sacred Prasādisthān sites around the outskirts of Gaḍhapur (Nos. 253–334)',
                'weight': 1,
                'intro_lines': [],
                'entries': [],
            }
            sections.append(current)
            continue
        if ln.role == 'title' and 'લક્ષ્મીવાડીમાં લીલા' in txt:
            current = {
                'slug': 'lakshmivadi',
                'title_gj': 'લક્ષ્મીવાડીનાં પ્રસાદીસ્થાન (૩૩૫–૩૮૦)',
                'link_gj': '૨. લક્ષ્મીવાડીનાં પ્રસાદીસ્થાન',
                'title_en': 'Lakṣmīvāḍī-nāṁ Prasādisthān (335–380)',
                'link_en': '2. Lakṣmīvāḍī Prasādisthān',
                'desc_gj': 'લક્ષ્મીવાડીમાં લીલા તથા પ્રસાદીનાં ૪૬ સ્થાનક (નં. ૩૩૫ થી ૩૮૦)',
                'desc_en': 'All 46 sacred Prasādisthān sites in Lakṣmīvāḍī (Nos. 335–380)',
                'weight': 2,
                'intro_lines': [],
                'entries': [],
            }
            sections.append(current)
            continue
        if ln.role == 'title' and 'નદીને સામે કાંઠે' in txt:
            current = {
                'slug': 'ghela-nadi',
                'title_gj': 'ઘેલા નદીનાં પ્રસાદીસ્થાન (૩૮૧–૪૯૮)',
                'link_gj': '૩. ઘેલા નદીનાં પ્રસાદીસ્થાન',
                'title_en': 'Ghelā Nadī-nāṁ Prasādisthān (381–498)',
                'link_en': '3. Ghelā Nadī Prasādisthān',
                'desc_gj': 'ઘેલા નદીને સામે કાંઠે મહારાજ વિચર્યા તે ૧૧૮ પ્રસાદીનાં સ્થાનક (નં. ૩૮૧ થી ૪૯૮)',
                'desc_en': 'All 118 sacred Prasādisthān sites along the Ghelā River (Nos. 381–498)',
                'weight': 3,
                'intro_lines': [],
                'entries': [],
            }
            sections.append(current)
            continue
        if current is None:
            continue
        if ln.role == 'title' and 'તે લીલાની વિગત' in txt:
            continue

        m = re_entry.match(txt)
        if m and ln.left <= 95:
            num = to_int(m.group(1))
            if 253 <= num <= 498:
                rest = (m.group(2) or '').lstrip('. ').strip()
                current['entries'].append({
                    'num': num,
                    'lines': [rest] if rest else [],
                })
                continue

        if current['entries']:
            # If the line starts with ". " right after a standalone number span, strip leading dot
            cleaned = txt.lstrip('. ').strip() if not current['entries'][-1]['lines'] else txt
            current['entries'][-1]['lines'].append(cleaned)
        else:
            current['intro_lines'].append(txt)

    return sections


def write_file(path: str, content: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)


def build_frontmatter(title: str, link_title: str, description: str, weight: int, extra: str = '') -> str:
    lines = [
        '---',
        f'title: "{yaml_escape(title)}"',
        f'linkTitle: "{yaml_escape(link_title)}"',
        f'description: "{yaml_escape(description)}"',
        f'weight: {weight}',
    ]
    if extra:
        lines.append(extra.rstrip())
    lines.append('---')
    return '\n'.join(lines) + '\n\n'


def short_label(text: str, max_len: int = 44) -> str:
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) <= max_len:
        return text
    cut = text[:max_len].rsplit(' ', 1)[0]
    return (cut if len(cut) >= 15 else text[:max_len]).rstrip(',;:.') + '…'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--xml', required=True, help='Path to pdftohtml -xml output')
    parser.add_argument('--out-root', default=os.getcwd(), help='Repository root containing content/')
    parser.add_argument('--book-slug', default='shriji-maharajna-charitro')
    args = parser.parse_args()

    tree = ET.parse(args.xml)
    root = tree.getroot()
    pages = root.findall('page')

    fontspec = {}
    for p in pages:
        for fs in p.findall('fontspec'):
            fontspec[fs.attrib['id']] = fs.attrib.get('family', '')

    def page_lines(start_p: int, end_p: int) -> list[Line]:
        out = []
        for pn in range(start_p, end_p + 1):
            out.extend(extract_page_lines(pages[pn - 1], pn, fontspec))
        return out

    gj_root = os.path.join(args.out_root, 'content', 'gj', args.book_slug)
    en_root = os.path.join(args.out_root, 'content', 'en', args.book_slug)

    for d in (gj_root, en_root):
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)

    # 1. Parse Prastavana (p. 10–13)
    prast_lines = [ln for ln in page_lines(10, 13) if ln.text.strip() != 'પ્રસ્તાવના']
    prast_blocks = lines_to_blocks(prast_lines)
    write_file(
        os.path.join(gj_root, 'prastavana.md'),
        build_frontmatter(
            'પ્રસ્તાવના',
            'પ્રસ્તાવના',
            'શ્રીજીમહારાજનાં ચરિત્રો ગ્રંથની પ્રસ્તાવના',
            1,
        ) + join_markdown_blocks(prast_blocks),
    )
    write_file(
        os.path.join(en_root, 'prastavana.md'),
        build_frontmatter(
            'Prastāvanā (Preface)',
            'Prastāvanā',
            'Preface to Śrījī Mahārājanāṁ Caritro',
            1,
        ) + render_blocks_en(prast_blocks),
    )

    # 2. Parse Author Biography (p. 14–55)
    bio_lines = [
        ln for ln in page_lines(14, 55)
        if not (ln.page == 14 and ln.role == 'title')
    ]
    bio_blocks = lines_to_blocks(bio_lines)
    write_file(
        os.path.join(gj_root, 'jivankavan.md'),
        build_frontmatter(
            'સદ્ગુરુ શ્રીપરમચૈતન્યાનંદસ્વામીનું જીવનકવન',
            'લેખક જીવનકવન',
            'ગ્રંથકાર સદ્ગુરુ શ્રીપરમચૈતન્યાનંદસ્વામીનું સંક્ષિપ્ત જીવનચરિત્ર',
            2,
        ) + join_markdown_blocks(bio_blocks),
    )
    write_file(
        os.path.join(en_root, 'jivankavan.md'),
        build_frontmatter(
            'Sadguru Śrī Paramacaitanyānandasvāmī-nuṁ Jīvanakavan',
            'Author Biography',
            'Life sketch of author Sadguru Śrī Paramacaitanyānandasvāmī',
            2,
        ) + render_blocks_en(bio_blocks),
    )

    # 3. Parse Charitros 1–252 (p. 108–591)
    body_lines = page_lines(108, 591)
    charitros = parse_charitros(body_lines)
    darbar = [c for c in charitros if c['end'] <= 163]
    gam = [c for c in charitros if c['start'] >= 164]
    print(f'Parsed {len(charitros)} Charitro articles: {len(darbar)} Darbargadh (1–163), {len(gam)} Gadhpur Gam (164–252)')

    def write_charitro_group(items: list[dict], subdir: str, title_gj: str, title_en: str, desc_gj: str, desc_en: str, weight: int):
        g_dir = os.path.join(gj_root, subdir)
        e_dir = os.path.join(en_root, subdir)
        os.makedirs(g_dir, exist_ok=True)
        os.makedirs(e_dir, exist_ok=True)

        rows_gj = []
        rows_en = []

        for idx, ch in enumerate(items, 1):
            s_n, e_n = ch['start'], ch['end']
            num_gj = to_guj_num(s_n) if s_n == e_n else f'{to_guj_num(s_n)}-{to_guj_num(e_n)}'
            num_en = str(s_n) if s_n == e_n else f'{s_n}-{e_n}'
            slug = f'charitra-{s_n:03d}.md' if s_n == e_n else f'charitra-{s_n:03d}-{e_n:03d}.md'
            link_slug = slug[:-3] + '/'

            raw_title = ' '.join(ch['title_lines']).strip()
            raw_title = re.sub(r'\s+', ' ', raw_title)
            title_ch_gj = f'ચરિત્ર {num_gj}: {raw_title}' if raw_title else f'ચરિત્ર {num_gj}'
            link_ch_gj = f'{num_gj}. {short_label(raw_title)}' if raw_title else f'ચરિત્ર {num_gj}'

            title_en_core = guj_to_iast(raw_title, cap_after_dash=False) if raw_title else ''
            title_ch_en = f'Caritra {num_en}: {title_en_core}' if title_en_core else f'Caritra {num_en}'
            link_ch_en = f'{num_en}. {short_label(title_en_core)}' if title_en_core else f'Caritra {num_en}'

            loc_text = clean_guj_text(' '.join(ln.text for ln in ch['location_lines']))
            body_blocks = lines_to_blocks(ch['body_lines'])
            all_blocks = []
            if loc_text:
                all_blocks.append(('location', loc_text))
            all_blocks.extend(body_blocks)

            desc_ch_gj = raw_title if raw_title else f'શ્રીજીમહારાજનું ચરિત્ર નં. {num_gj}'
            desc_ch_en = title_en_core if title_en_core else f'Śrījī Mahārāj Caritra No. {num_en}'

            write_file(
                os.path.join(g_dir, slug),
                build_frontmatter(title_ch_gj, link_ch_gj, desc_ch_gj, idx)
                + join_markdown_blocks(all_blocks),
            )
            write_file(
                os.path.join(e_dir, slug),
                build_frontmatter(title_ch_en, link_ch_en, desc_ch_en, idx)
                + render_blocks_en(all_blocks),
            )

            rows_gj.append(f'| {num_gj} | [{raw_title or title_ch_gj}]({link_slug}) |')
            rows_en.append(f'| {num_en} | [{title_en_core or title_ch_en}]({link_slug}) |')

        idx_gj = (
            build_frontmatter(title_gj, title_gj, desc_gj, weight)
            + f'{desc_gj}\n\n## ચરિત્ર સૂચિ\n\n| નં. | ચરિત્ર |\n| --- | --- |\n'
            + '\n'.join(rows_gj) + '\n'
        )
        idx_en = (
            build_frontmatter(title_en, title_en, desc_en, weight)
            + f'{desc_en}\n\n## List of Caritras\n\n| No. | Caritra |\n| --- | --- |\n'
            + '\n'.join(rows_en) + '\n'
        )
        write_file(os.path.join(g_dir, '_index.md'), idx_gj)
        write_file(os.path.join(e_dir, '_index.md'), idx_en)

    write_charitro_group(
        darbar, 'darbargadh',
        'દરબારગઢનાં ચરિત્રો', 'Darbārgaḍh-nāṁ Caritro',
        'દાદા ખાચરના દરબારગઢ તથા અક્ષરઓરડીમાં મહારાજે કરેલાં ૧૬૩ ચરિત્રો (નં. ૧ થી ૧૬૩).',
        'All 163 Caritras performed by Śrījī Mahārāj in Dādā Khācar’s Darbārgaḍh and Akṣar Oraḍī (Nos. 1–163).',
        3,
    )
    write_charitro_group(
        gam, 'gadhpur-gam',
        'ગઢપુર ગામનાં ચરિત્રો', 'Gaḍhapur Gām-nāṁ Caritro',
        'ગઢપુર ગામમાં વિવિધ ભક્તોને ઘેર તથા સ્થળોએ મહારાજે કરેલાં ૮૯ ચરિત્રો (નં. ૧૬૪ થી ૨૫૨).',
        'All 89 Caritras performed by Śrījī Mahārāj across homes and sacred sites of Gaḍhapur village (Nos. 164–252).',
        4,
    )

    # 4. Parse Prasadisthan sections (p. 592–628)
    prasad_lines = page_lines(592, 628)
    prasad_sections = parse_prasadisthan(prasad_lines)
    p_gj_dir = os.path.join(gj_root, 'prasadisthan')
    p_en_dir = os.path.join(en_root, 'prasadisthan')
    os.makedirs(p_gj_dir, exist_ok=True)
    os.makedirs(p_en_dir, exist_ok=True)

    p_rows_gj = []
    p_rows_en = []
    for sec in prasad_sections:
        print(f"Parsed Prasadisthan '{sec['slug']}': {len(sec['entries'])} entries")
        parts_gj = []
        parts_en = []
        if sec['intro_lines']:
            intro = clean_guj_text(' '.join(sec['intro_lines']))
            parts_gj.append(intro)
            parts_en.append(guj_to_iast(intro))
        for ent in sec['entries']:
            body = ent['lines'][0] if ent['lines'] else ''
            for b in ent['lines'][1:]:
                body = fix_line_break_join(body, b)
            body = clean_guj_text(body)
            num_gj = to_guj_num(ent['num'])
            parts_gj.append(f"**{num_gj}.** {body}")
            parts_en.append(f"**{ent['num']}.** {guj_to_iast(body, cap_after_dash=False)}")

        write_file(
            os.path.join(p_gj_dir, f"{sec['slug']}.md"),
            build_frontmatter(sec['title_gj'], sec['link_gj'], sec['desc_gj'], sec['weight'])
            + '\n\n'.join(parts_gj) + '\n',
        )
        write_file(
            os.path.join(p_en_dir, f"{sec['slug']}.md"),
            build_frontmatter(sec['title_en'], sec['link_en'], sec['desc_en'], sec['weight'])
            + '\n\n'.join(parts_en) + '\n',
        )
        p_rows_gj.append(f"| {to_guj_num(sec['weight'])} | [{sec['title_gj']}]({sec['slug']}/) | {to_guj_num(len(sec['entries']))} |")
        p_rows_en.append(f"| {sec['weight']} | [{sec['title_en']}]({sec['slug']}/) | {len(sec['entries'])} |")

    write_file(
        os.path.join(p_gj_dir, '_index.md'),
        build_frontmatter(
            'લીલાની પુરવણી (પ્રસાદીસ્થાન)',
            'પ્રસાદીસ્થાન (૨૫૩–૪૯૮)',
            'ગઢપુરની સીમ, લક્ષ્મીવાડી અને ઘેલા નદીનાં ૨૪૬ પ્રસાદીનાં સ્થાનક (નં. ૨૫૩ થી ૪૯૮).',
            5,
        )
        + 'ગઢપુરની સીમ, લક્ષ્મીવાડી તથા ઘેલા નદીને કાંઠે આવેલાં **૨૪૬** પ્રસાદીનાં સ્થાનકની વિગત (નં. ૨૫૩ થી ૪૯૮).\n\n'
        + '| ક્રમ | વિભાગ | સ્થાનક |\n| --- | --- | --- |\n'
        + '\n'.join(p_rows_gj) + '\n',
    )
    write_file(
        os.path.join(p_en_dir, '_index.md'),
        build_frontmatter(
            'Līlā-nī Puravaṇī (Prasādisthān)',
            'Prasādisthān (253–498)',
            'All 246 sacred Prasādisthān sites across Gaḍhapur outskirts, Lakṣmīvāḍī, and Ghelā River (Nos. 253–498).',
            5,
        )
        + 'Details of **246** sacred Prasādisthān sites around Gaḍhapur outskirts, Lakṣmīvāḍī, and the Ghelā River (Nos. 253–498).\n\n'
        + '| No. | Section | Sites |\n| --- | --- | --- |\n'
        + '\n'.join(p_rows_en) + '\n',
    )

    # 5. Write Book _index.md (gj + en)
    book_idx_gj = (
        build_frontmatter(
            'શ્રીજી મહારાજના ચરિત્રો',
            'શ્રીજી મહારાજના ચરિત્રો',
            'સદ્ગુરુ શ્રી પરમચૈતન્યાનંદસ્વામી કૃત ગઢપુર મધ્યનાં ૪૯૮ લીલાચરિત્રો તથા પ્રસાદીસ્થાન',
            5,
            extra='cascade:\n  type: docs',
        )
        + 'સદ્ગુરુ **શ્રી પરમચૈતન્યાનંદસ્વામી** કૃત **શ્રીજીમહારાજનાં ચરિત્રો** — ગઢપુરમાં દાદા ખાચરના દરબારગઢ, ગામ, સીમ, લક્ષ્મીવાડી તથા ઘેલા નદીને કાંઠે શ્રીહરિએ કરેલાં **૨૫૨ ચરિત્રો** અને **૨૪૬ પ્રસાદીસ્થાન** (કુલ **૪૯૮**) અહીં સ્થાનનિર્દેશ સહિત વાંચી અને શોધી શકાય છે.\n\n'
        + '## વિભાગ સૂચિ\n\n'
        + '| ક્રમ | વિભાગ | વિગત |\n| --- | --- | --- |\n'
        + '| ૧ | [પ્રસ્તાવના](prastavana/) | ગ્રંથ પરિચય |\n'
        + '| ૨ | [સદ્ગુરુ શ્રીપરમચૈતન્યાનંદસ્વામીનું જીવનકવન](jivankavan/) | લેખક પરિચય |\n'
        + '| ૩ | [દરબારગઢનાં ચરિત્રો](darbargadh/) | ચરિત્ર ૧ થી ૧૬૩ |\n'
        + '| ૪ | [ગઢપુર ગામનાં ચરિત્રો](gadhpur-gam/) | ચરિત્ર ૧૬૪ થી ૨૫૨ |\n'
        + '| ૫ | [લીલાની પુરવણી (પ્રસાદીસ્થાન)](prasadisthan/) | પ્રસાદીસ્થાન ૨૫૩ થી ૪૯૮ |\n'
    )
    book_idx_en = (
        build_frontmatter(
            'Śrījī Mahārāj-nāṁ Caritro',
            'Shriji Maharajna Charitro',
            '498 sacred līlā-caritras and Prasādisthān sites of Gaḍhapur composed by Sadguru Śrī Paramacaitanyānandasvāmī',
            5,
            extra='cascade:\n  type: docs',
        )
        + 'Composed by Sadguru **Śrī Paramacaitanyānandasvāmī**, **Śrījī Mahārāj-nāṁ Caritro** documents **252 Caritras** and **246 Prasādisthān sites** (**498 total**) performed by Bhagavān Śrī Svāminārāyaṇ in Gaḍhapur — complete with exact location guides, in Romanized (IAST) English transliteration and Gujarati.\n\n'
        + '## Sections\n\n'
        + '| No. | Section | Details |\n| --- | --- | --- |\n'
        + '| 1 | [Prastāvanā (Preface)](prastavana/) | Introduction |\n'
        + '| 2 | [Author Biography](jivankavan/) | Life of Sadguru Śrī Paramacaitanyānandasvāmī |\n'
        + '| 3 | [Darbārgaḍh-nāṁ Caritro](darbargadh/) | Caritras 1–163 |\n'
        + '| 4 | [Gaḍhapur Gām-nāṁ Caritro](gadhpur-gam/) | Caritras 164–252 |\n'
        + '| 5 | [Prasādisthān (Supplement)](prasadisthan/) | Sites 253–498 |\n'
    )
    write_file(os.path.join(gj_root, '_index.md'), book_idx_gj)
    write_file(os.path.join(en_root, '_index.md'), book_idx_en)

    print('Done generating bilingual Hextra book at:', gj_root, 'and', en_root)


if __name__ == '__main__':
    main()
