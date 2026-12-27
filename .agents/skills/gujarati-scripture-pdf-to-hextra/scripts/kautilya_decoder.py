"""Decoder for legacy Bhasha Bharati Kautilya / KautilyaBold Devanagari (Sanskrit) PDF text."""

import re

VIRAMA = "\u094D"
ANUSVARA = "\u0902"
VISARGA = "\u0903"
AVAGRAHA = "ऽ"

MATRA_AA = "\u093E"
MATRA_I = "\u093F"
MATRA_II = "\u0940"
MATRA_U = "\u0941"
MATRA_UU = "\u0942"
MATRA_R = "\u0943"
MATRA_RR = "\u0944"
MATRA_E = "\u0947"
MATRA_AI = "\u0948"
MATRA_O = "\u094B"
MATRA_AU = "\u094C"

# Half-consonants that combine with a following 'æ' ('ा') to form the base consonant
HALF_WITH_AE = {
    'x': 'ग',
    'Í': 'घ',
    'Û': 'झ',
    '‡': 'ण',
    'y': 'त',
    'œ': 'त्त',
    '~': 'त्र',
    'ó': 'न्न',
    'Ï': 'ब',
    '|': 'भ',
    '}': 'म',
    'à': 'श',
    'Ÿ': 'श्र',
    'c': 'ष',
    'ÿ': 'क्ष',
    '¿': 'ज्ञ',
    'r': 'ह्म',
}

HALF_WITHOUT_AE = {
    'x': 'ग्',
    'Í': 'घ्',
    'Û': 'झ्',
    '‡': 'ण्',
    'y': 'त्',
    'œ': 'त्त्',
    '~': 'त्र्',
    'ó': 'न्न्',
    'Ï': 'ब्',
    '|': 'भ्',
    '}': 'म्',
    'à': 'श्',
    'Ÿ': 'श्र्',
    'c': 'ष्',
    'ÿ': 'क्ष्',
    '¿': 'ज्ञ्',
    'r': 'ह्म',
}

# Pure half-glyphs (never take 'æ' to complete base, 'æ' after them is always 'ा')
PURE_HALF = {
    'S': 'स्',
    'v': 'क्',
    '‹': 'न्',
    'Ë': 'ल्',
    'Ó': 'च्',
    '‰': 'थ्',
    '†': 'ञ्',
    'Á': 'ज्',
    '¡': ANUSVARA,
    'w': 'ख्',
    'Ñ': 'ङ्',
    'Ä': 'य्',
    'Ã': 'व्',
    'Œ': 'प्',
    'Š': 'ध्',
    'Ô': 'श्',
    'G': 'द्य',
}

# Split-glyphs ending with 'U' (क / फ / क्र / क्त / क्क / रु)
# e.g., 'Ü' + [matras] + 'U' -> 'क' + [matras]
SPLIT_U_BASES = {
    'Ü': 'क',
    'È': 'फ',
    'P': 'क्क',
    'Q': 'क्त',
    'R': 'क्र',
    'M': 'रू',
    '«': 'ऋ',
}

CHAR_MAP = {
    ' ': ' ',
    '!': '!',
    ',': ',',
    '-': '-',
    '–': '-',
    ':': VISARGA,
    ';': ';',
    '.': '.',
    '?': '?',
    '(': '(',
    ')': ')',
    '[': '[',
    ']': ']',
    '*': '*',
    '+': '+',
    '/': '/',
    '=': '=',
    '‘': '‘',
    '’': '’',
    '“': '“',
    '”': '”',
    '0': '०', '1': '१', '2': '२', '3': '३', '4': '४',
    '5': '५', '6': '६', '7': '७', '8': '८', '9': '९',
    'J': '।',
    '¥': 'अ',
    '§': 'इ',
    '©': 'उ',
    'ª': 'ऊ',
    '«': 'ऋ',
    '»': 'ए',
    'ù': AVAGRAHA,
    'Ò': 'क्व',
    'X': 'ङ्ग',
    '@': 'ञ्च',
    '™': 'च',
    'À': 'छ',
    '…': 'ज',
    'Û': 'झ',
    'Å': 'ट',
    '^': 'ट्ट',
    'Æ': 'ठ',
    'n': 'ट्ठ',
    'Ç': 'ड',
    'a': 'ड्ड',
    'É': 'ढ',
    '„': 'त',
    'œ': 'त्त',
    'Z': 'त्त्',
    'ƒ': 'थ',
    'Î': 'द',
    'g': 'द्द',
    'Ù': 'द्घ',
    'Ø': 'ह्ण',
    'l': 'द्य',
    'i': 'द्ब',
    'e': 'द्म',
    'ö': 'दृ',
    'Ý': 'न',
    'Ð': 'प',
    'q': 'प्त',
    'p': 'श्च',
    'T': 'ञ्ज',
    'N': 'हृ',
    'B': 'ब',
    '²': 'य',
    'Ú': 'र',
    'L': 'रु',
    'M': 'रू',
    't': 'ल्ल',
    'Ì': 'ल्ल',
    'Â': 'छ्व',
    'õ': ANUSVARA,
    '±': 'व',
    '¯': 'ष',
    '¨': 'स',
    'd': 'स्र',
    '›': 'स्त्र',
    'ã': 'ह',
    'r': 'ह्म',
    '¤': 'ह्न',
    'O': 'ह्र',
    'u': 'ह्व',
    's': 'ह्य',
    'o': 'ह्य',
    'ú': 'हृ',
    '¶': 'ख',
    '{' : 'ध',
    'H': 'ल',
    'C': 'ष्ट',
    'F': 'स्न',
    'm': 'द्व',
    '#': 'प्त',
    'h': 'द्ध',
    'j': 'ज्ज',
    'k': 'ङ्क',
    'V': 'ङ्क',
    'W': 'ङ्ख',
    'Y': 'द्य',
    'E': 'श्व',
    'Õ': 'ल्प',
    'ß': 'ष्ट्व',
    'â': 'ङ्क्ष',
    'A': 'न',
    'K': 'क्य',
    'D': 'ष्ठ',
    'º': 'ख्र',
    'b': 'ह्व',
    'f': 'क',
    'I': 'ई',
    '_': 'ष्ठी',
    'æ': MATRA_AA,
    'è': MATRA_II,
    'é': MATRA_U,
    'ä': MATRA_U,
    'ê': MATRA_UU,
    'ë': MATRA_R,
    '÷': MATRA_RR,
    'ï': MATRA_E,
    'ñ': MATRA_AI,
    '¢': ANUSVARA,
    'Z': ANUSVARA,
    'ì': VIRAMA,
    'í': VIRAMA + 'र',
    'î': VIRAMA + 'र',
}

PRE_I = {'ç'}
PRE_I_ANUS = {'ô'}
PRE_REPH_I = {'<', '='}
PRE_REPH_I_ANUS = set()

POST_REPH = {'ü'}
POST_REPH_ANUS = set()

DEV_CONSONANTS = set('कखगघङचछजझञटठडढणतथदधनपफबभमयरलळवशषसह')
MATRA_CHARS = {
    MATRA_AA, MATRA_I, MATRA_II, MATRA_U, MATRA_UU, MATRA_R, MATRA_RR,
    MATRA_E, MATRA_AI, MATRA_O, MATRA_AU, ANUSVARA, VISARGA,
    VIRAMA, VIRAMA + 'र', VIRAMA + 'य',
}


def decode_kautilya(text: str) -> str:
    """Convert Bhasha Bharati Kautilya / KautilyaBold text to Unicode Devanagari."""
    # 'U' after 'L' or 'h' or trailing 'ü' is an optical spacer; 'UU' is a word space
    text = text.replace('UU', ' ')
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == 'U':
            # Standalone U (not part of SPLIT_U_BASES) acts as spacer/space if followed by consonant/space
            if i + 1 < n and text[i + 1] not in (' ', '¢', 'Z', ':', 'J', '.', ',', ')'):
                if i > 0 and text[i - 1] in ('L', 'h', 'ü', 'é'):
                    pass
                else:
                    tokens.append(('STR', ' '))
            i += 1
            continue
        if ch in PRE_I or ch in PRE_I_ANUS or ch in PRE_REPH_I:
            tokens.append(('PRE', ch))
            i += 1
        elif ch in POST_REPH:
            tokens.append(('REPH', ch))
            i += 1
        elif ch in SPLIT_U_BASES:
            base = SPLIT_U_BASES[ch]
            # Look ahead up to 3 chars for matras/reph before 'U'
            j = i + 1
            inner = []
            found_u = False
            while j < n and j <= i + 4:
                if text[j] == 'U':
                    found_u = True
                    j += 1
                    break
                if text[j] in ('ë', 'é', 'ê', 'ï', 'ñ', '¢', 'ü', 'ì', 'è', 'æ'):
                    inner.append(text[j])
                    j += 1
                else:
                    break
            tokens.append(('STR', base))
            if found_u:
                for mch in inner:
                    if mch in POST_REPH:
                        tokens.append(('REPH', mch))
                    elif mch in CHAR_MAP:
                        tokens.append(('STR', CHAR_MAP[mch]))
                i = j
            else:
                i += 1
        elif ch in HALF_WITH_AE and i + 1 < n and text[i + 1] == 'æ':
            tokens.append(('STR', HALF_WITH_AE[ch]))
            i += 2
        elif ch in HALF_WITHOUT_AE:
            tokens.append(('STR', HALF_WITHOUT_AE[ch]))
            i += 1
        elif ch in PURE_HALF:
            tokens.append(('STR', PURE_HALF[ch]))
            i += 1
        elif ch in CHAR_MAP:
            tokens.append(('STR', CHAR_MAP[ch]))
            i += 1
        else:
            tokens.append(('STR', ch))
            i += 1

    # Step 1: Move pre-base 'ि' / 'िं' / 'र्ि' after the following consonant cluster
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
                if not any(c in DEV_CONSONANTS for c in tv) and tv not in (VIRAMA, VIRAMA + 'र', VIRAMA + 'य'):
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
            if val in PRE_REPH_I:
                out.append('र्')
            out.extend(cluster)
            out.append(MATRA_I)
            if val in PRE_I_ANUS:
                out.append(ANUSVARA)
            i = j
        elif kind == 'REPH':
            out.append(('REPH_MARKER', val))
            i += 1
        else:
            out.append(val)
            i += 1

    # Step 2: Move post-base reph ('र्') before the preceding consonant cluster
    out2 = []
    for item in out:
        if isinstance(item, tuple) and item[0] == 'REPH_MARKER':
            pos = len(out2) - 1
            while pos >= 0 and isinstance(out2[pos], str) and out2[pos] in MATRA_CHARS:
                pos -= 1
            while pos - 1 >= 0 and isinstance(out2[pos - 1], str) and out2[pos - 1].endswith(VIRAMA):
                pos -= 1
            if pos >= 0:
                out2.insert(pos, 'र्')
            else:
                out2.append('र्')
        else:
            out2.append(item)

    s = ''.join(out2)
    for a, b in (
        ('श्' + MATRA_R, 'शृ'),
        ('श्' + 'न', 'श्न'),
        ('अ' + MATRA_AA + MATRA_E, 'ओ'),
        ('अ' + MATRA_AA + MATRA_AI, 'औ'),
        ('अ' + MATRA_AA, 'आ'),
        ('ए' + MATRA_E, 'ऐ'),
        ('इ' + 'र्', 'ई'),
        (MATRA_AA + MATRA_E, MATRA_O),
        (MATRA_AA + MATRA_AI, MATRA_AU),
    ):
        s = s.replace(a, b)
    s = s.replace('।।', '॥')
    return s
