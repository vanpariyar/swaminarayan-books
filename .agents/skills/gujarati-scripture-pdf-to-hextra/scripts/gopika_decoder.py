"""Decoder for legacy standard GopikaTwo / TitleTwo / SwastikTwoBold Gujarati PDF text."""

import re

VIRAMA = "\u0ACD"
ANUSVARA = "\u0A82"
CANDRABINDU = "\u0A81"

MATRA_AA = "\u0ABE"
MATRA_I = "\u0ABF"
MATRA_II = "\u0AC0"
MATRA_U = "\u0AC1"
MATRA_UU = "\u0AC2"
MATRA_R = "\u0AC3"
MATRA_E = "\u0AC7"
MATRA_AI = "\u0AC8"
MATRA_O = "\u0ACB"
MATRA_AU = "\u0ACC"

# Half-glyphs that combine with a following 't' ('ા') to form the base consonant
HALF_WITH_T = {
    'M': 'સ',
    'L': 'ન',
    'B': 'મ',
    'Ç': 'ભ',
    '~': 'શ',
    '»': 'ષ',
    '¥': 'ત્ત',
    'û': 'ક્ષ',
    '¿': 'જ્ઞ',
    'Ï': 'ખ',
    'ø': 'ગ',
    'í': 'ત',
    'ç': 'બ',
    'Ã': 'પ',
    'Ô': 'વ',
    'Õ': 'લ',
    'æ': 'ધ',
    'G': 'ય',
    'é': 'ળ',
    'Û': 'ણ',
    'Ú': 'થ',
    'Ì': 'હ્ય',
    'v': 'દ્દ',
    'º': 'ત્ર',
    'F': 'હ્લ',
    'Ò': 'ન્ન',
}

HALF_WITHOUT_T = {
    'M': 'સ્',
    'L': 'ન્',
    'B': 'મ્',
    'Ç': 'ભ્',
    '~': 'શ્',
    '»': 'ષ્',
    '¥': 'ત્ત્',
    'û': 'ક્ષ્',
    '¿': 'જ્ઞ્',
    'Ï': 'ખ્',
    'ø': 'ગ્',
    'í': 'ત્',
    'ç': 'બ્',
    'Ã': 'પ્',
    'Ô': 'વ્',
    'Õ': 'લ્',
    'æ': 'ધ્',
    'G': 'ય્',
    'é': 'ળ્',
    'Û': 'ણ્',
    'Ú': 'થ્',
    'Ì': 'હ્',
    'v': 'દ્દ',
    'º': 'ત્ર્',
    'F': 'હ્લ',
    'Ò': 'ન્ન્',
}

CHAR_MAP = {
    ' ': ' ',
    '!': '!',
    ',': ',',
    '-': '-',
    '–': '-',
    ':': ':',
    ';': ';',
    '?': '?',
    '’': "'",
    '‘': "'",
    '“': '"',
    '”': '"',
    '0': '૦', '1': '૧', '2': '૨', '3': '૩', '4': '૪',
    '5': '૫', '6': '૬', '7': '૭', '8': '૮', '9': '૯',
    'H': 'ૐ',
    'y': 'અ',
    'R': 'ઇ',
    'E': 'ઈ',
    '$': 'ઇં',
    '#': 'ઇં',
    'W': 'ઉ',
    'Q': 'ઊ',
    'É': 'ઋ',
    'f': 'ક',
    '¬': 'ક્ક',
    '¢': 'ક્ર',
    'õ': 'ક્',
    '¾': 'ખ',
    'g': 'ખ્ત',
    '„': 'ગ',
    '½': 'ઘ',
    'Î': 'ઘ્',
    'Ê': 'ઙ્',
    '[': 'ચ',
    'å': 'ચ્',
    'A': 'છ',
    's': 'જ',
    'S': 'જી',
    'ß': 'જ્',
    '@': 'જ્ર',
    'Í': 'ઝ',
    '£': 'ઝ',
    'x': 'ટ',
    'è': 'ટ્ટ',
    'X': 'ઠ',
    'ê': 'ઠ્ઠ',
    'z': 'ડ',
    'Z': 'ઢ',
    'ë': 'ઢ્ઢ',
    'ý': 'ણ',
    '‚': 'ત',
    'Œ': 'દ',
    'Æ': 'દ્દ',
    'È': 'દ્મ',
    'ÿ': 'દ્ર',
    'á': 'દૃ',
    'ã': 'દ્ય',
    'î': 'દ્વ',
    'N': 'દ્ગ',
    'Ä': 'ધ',
    '‡': 'ધ્',
    'Ø': 'દ્ધ',
    '™': 'ન',
    '…': 'પ',
    '«': 'પ્ર',
    '¡': 'પ્ન',
    'ó': 'પ્ત',
    'V': 'ફ',
    'ƒ': 'બ',
    '¼': 'ભ',
    '{': 'મ',
    'Þ': 'ય',
    'â': VIRAMA + 'ય',
    'h': 'ર',
    'Á': 'રુ',
    'Y': 'રૂ',
    '÷': 'લ',
    '`': 'લ્લ',
    'ð': 'વ',
    'þ': 'શ',
    '©': 'શ્ર',
    'ù': 'શ્ચ',
    'ï': 'શ્વ',
    '§': 'શ્ન',
    '&': 'શ્',
    'ü': 'ષ્ટ',
    'c': 'ષ્ઠ',
    'Ë': 'સ',
    '†': 'સ્ત્ર',
    'n': 'હ',
    'ñ': 'હ્મ',
    'ö': 'હ્ન',
    'b': 'હ્વ',
    'Ó': 'હૃ',
    '¤': 'ળ',
    'ô': 'ઉં',
    'Ÿ': 'ઊં',
    'T': VIRAMA,
    'ú': VIRAMA + 'ર',
    'Ù': VIRAMA + 'ર',
    't': MATRA_AA,
    'e': MATRA_II,
    'w': MATRA_U,
    'q': MATRA_UU,
    ']': MATRA_R,
    'u': MATRA_E,
    'i': MATRA_AI,
    'k': ANUSVARA,
    'P': CANDRABINDU,
    'U': MATRA_E + ANUSVARA,
    'I': MATRA_AI + ANUSVARA,
    'ì': '',
    'à': '',
}

PRE_I = {'r', 'Â'}             # 'િ'
PRE_I_ANUS = {'ª', '®'}        # 'િં'
PRE_REPH_I = {'Š'}             # 'ર્' + 'િ'
PRE_REPH_I_ANUS = {'‹'}        # 'ર્' + 'િં'

POST_REPH = {'o'}              # 'ર્'
POST_REPH_ANUS = {'O'}         # 'ર્' + 'ં'

GUJ_CONSONANTS = set('કખગઘઙચછજઝઞટઠડઢણતથદધનપફબભમયરલળવશષસહ')
MATRA_CHARS = {
    MATRA_AA, MATRA_I, MATRA_II, MATRA_U, MATRA_UU, MATRA_R,
    MATRA_E, MATRA_AI, MATRA_O, MATRA_AU, ANUSVARA, CANDRABINDU,
    MATRA_E + ANUSVARA, MATRA_AI + ANUSVARA,
    VIRAMA, VIRAMA + 'ર', VIRAMA + 'ય',
}

_VERSE_PAREN_RE = re.compile(r'\(([0-9h…,\-\s]+)\)')
_VERSE_DANDA_RE = re.compile(r'>>([0-9h…]+)>>')
_VERSE_RANGE_RE = re.compile(r'\(([0-9h…]+)\s+Úte\s+([0-9h…]+)\)')
_ADHYAY_NUM_RE = re.compile(r'(yæÞtÞ\s*:\s*)([0-9h…]+)')


def _fix_verse_digits(text: str) -> str:
    """Fix DTP typesetter substitutions inside verse/chapter numbers (h->2, …->5)."""
    text = _VERSE_PAREN_RE.sub(
        lambda m: '(' + m.group(1).replace('h', '2').replace('…', '5') + ')',
        text,
    )
    text = _VERSE_DANDA_RE.sub(
        lambda m: '>>' + m.group(1).replace('h', '2').replace('…', '5') + '>>',
        text,
    )
    text = _VERSE_RANGE_RE.sub(
        lambda m: f'({m.group(1).replace("h", "2").replace("…", "5")} Úte {m.group(2).replace("h", "2").replace("…", "5")})',
        text,
    )
    text = _ADHYAY_NUM_RE.sub(
        lambda m: m.group(1) + m.group(2).replace('h', '2').replace('…', '5'),
        text,
    )
    return text


def decode_gopika(text: str) -> str:
    """Convert standard GopikaTwo / TitleTwo / SwastikTwoBold text to Unicode Gujarati."""
    text = _fix_verse_digits(text)
    text = text.replace('>>', '॥').replace('>', '।')
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in PRE_I or ch in PRE_I_ANUS or ch in PRE_REPH_I or ch in PRE_REPH_I_ANUS:
            tokens.append(('PRE', ch))
            i += 1
        elif ch in POST_REPH or ch in POST_REPH_ANUS:
            tokens.append(('REPH', ch))
            i += 1
        elif ch == 'ò':
            nxt = text[i + 1] if i + 1 < n else ''
            if nxt in ('w', 'q', 'e', ']', 't'):
                tokens.append(('STR', 'જ'))
            else:
                tokens.append(('STR', 'જ'))
                tokens.append(('STR', MATRA_AA))
            i += 1
        elif ch in HALF_WITH_T and i + 1 < n and text[i + 1] == 't':
            tokens.append(('STR', HALF_WITH_T[ch]))
            i += 2
        elif ch in HALF_WITHOUT_T:
            tokens.append(('STR', HALF_WITHOUT_T[ch]))
            i += 1
        elif ch in CHAR_MAP:
            tokens.append(('STR', CHAR_MAP[ch]))
            i += 1
        else:
            tokens.append(('STR', ch))
            i += 1

    # Step 1: Move pre-base 'િ' / 'િં' / 'ર્િ' after the following consonant cluster
    out = []
    i = 0
    while i < len(tokens):
        kind, val = tokens[i]
        if kind == 'PRE':
            j = i + 1
            cluster = []
            while j < len(tokens):
                tk, tv = tokens[j]
                if tk != 'STR':
                    break
                if not any(c in GUJ_CONSONANTS for c in tv) and tv not in (VIRAMA, VIRAMA + 'ર', VIRAMA + 'ય'):
                    break
                cluster.append(tv)
                j += 1
                if tv.endswith(VIRAMA):
                    continue
                if j < len(tokens) and tokens[j][0] == 'STR' and tokens[j][1].startswith(VIRAMA):
                    continue
                break
            if not cluster:
                out.append(MATRA_I)
                i += 1
                continue
            if val in PRE_REPH_I or val in PRE_REPH_I_ANUS:
                out.append('ર્')
            out.extend(cluster)
            if cluster == ['જી']:
                # 'S' already carries 'ી' (e.g. 'ªS' -> 'જીં' in 'સજીંવાડા')
                if val in PRE_I_ANUS or val in PRE_REPH_I_ANUS:
                    out.append(ANUSVARA)
            else:
                out.append(MATRA_I)
                if val in PRE_I_ANUS or val in PRE_REPH_I_ANUS:
                    out.append(ANUSVARA)
            i = j
        elif kind == 'REPH':
            out.append(('REPH_MARKER', val))
            i += 1
        else:
            out.append(val)
            i += 1

    # Step 2: Move post-base reph ('ર્' / 'ર્યું') before the preceding consonant cluster
    out2 = []
    for item in out:
        if isinstance(item, tuple) and item[0] == 'REPH_MARKER':
            val = item[1]
            pos = len(out2) - 1
            while pos >= 0 and isinstance(out2[pos], str) and out2[pos] in MATRA_CHARS:
                pos -= 1
            while pos - 1 >= 0 and isinstance(out2[pos - 1], str) and out2[pos - 1].endswith(VIRAMA):
                pos -= 1
            if pos >= 0:
                out2.insert(pos, 'ર્')
                if val in POST_REPH_ANUS:
                    out2.append(ANUSVARA)
            else:
                out2.append('ર્')
        else:
            out2.append(item)

    s = ''.join(out2)
    for a, b in (
        ('અ' + MATRA_AA + MATRA_E + ANUSVARA, 'ઓં'),
        ('અ' + MATRA_AA + MATRA_AI + ANUSVARA, 'ઔં'),
        ('અ' + MATRA_AA + MATRA_E, 'ઓ'),
        ('અ' + MATRA_AA + MATRA_AI, 'औ'.replace('औ', 'ઔ')),
        ('અ' + MATRA_AA, 'આ'),
        ('અ' + MATRA_E + ANUSVARA, 'એં'),
        ('અ' + MATRA_AI + ANUSVARA, 'ઐં'),
        ('અ' + MATRA_E, 'એ'),
        ('અ' + MATRA_AI, 'ઐ'),
        (MATRA_AA + MATRA_E + ANUSVARA, MATRA_O + ANUSVARA),
        (MATRA_AA + MATRA_AI + ANUSVARA, MATRA_AU + ANUSVARA),
        (MATRA_AA + MATRA_E, MATRA_O),
        (MATRA_AA + MATRA_AI, MATRA_AU),
    ):
        s = s.replace(a, b)
    return s
