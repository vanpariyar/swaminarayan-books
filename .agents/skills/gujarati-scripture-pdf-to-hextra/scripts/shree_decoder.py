import re

VIRAMA = "\u0ACD"
ANUSVARA = "\u0A82"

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

GUJ7_MULTI = [
    ('""', '“'),
    ("''", '”'),
    ('—&&', '॥'),
    ('&&', '॥'),
    ('&', '।'),
    ('P¹$', 'ઙ્ગ'),
]

GUJ7_CHAR = {
    ' ': ' ', '!': '!', '"': '"', "'": "'", '(': '(', ')': ')',
    ',': ',', '-': '-', '.': '.', '/': '/', ':': ':', ';': ';', '?': '?',
    '0': '૦', '1': '૧', '2': '૨', '3': '૩', '4': '૪',
    '5': '૫', '6': '૬', '7': '૭', '8': '૮', '9': '૯',
    '@': 'ઽ',
    'A': 'અ', 'C': 'ઇ', 'D': 'ઉ', 'E': 'ઊ', 'F': 'ઋ',
    'I': 'ઇં', 'J': 'ઉં', 'K': 'ઊં',
    'G': 'જ',
    'L': 'ક', 'M': 'ખ', 'N': 'ગ', 'O': 'ઘ', 'P': 'ઙ્ગ',
    'Q': 'ચ', 'R': 'છ', 'S': 'જ', 'T': 'ઝ',
    'V': 'ટ', 'W': 'ઠ', 'X': 'ડ', 'Y': 'ઢ', 'Z': 'ણ',
    '\\': 'થ',
    ']': MATRA_II + ANUSVARA,
    '^': 'ધ', '_': 'ન', '`': 'પ',
    'a': 'ફ', 'b': 'બ', 'c': 'ભ', 'd': 'મ',
    'e': 'ય', 'f': 'ર', 'g': 'લ', 'h': 'વ',
    'i': 'શ', 'j': 'ષ', 'k': 'સ', 'l': 'હ', 'm': 'ળ',
    'n': 'ક્ષ', 'o': 'જ્ઞ',
    'p': MATRA_AA, 'u': MATRA_II, 'y': MATRA_U, 'z': MATRA_U,
    'º': MATRA_U, '|': MATRA_UU, 'Ÿ': MATRA_UU, '©': MATRA_R,
    '¡': MATRA_E, '¥': MATRA_AI, '¦': MATRA_AI + ANUSVARA,
    '¢': MATRA_E + ANUSVARA,
    '{': 'રુ', 'ê': 'રૂ',
    '¹': VIRAMA,
    '°': VIRAMA + 'ર', '²': VIRAMA + 'ર',
    '„': ANUSVARA,
    '\xa0': ' ',
    '¼': 'ક્', '½': 'ક્ક', '¾': 'ક્ર', '¿': 'ખ્',
    'Á': 'ગ્', 'Â': 'ઘ્', 'Ã': 'ચ્', 'Ä': 'જ્', 'Æ': 'જી',
    'Ç': 'જ્ર', 'È': 'ઝ્', 'Ë': 'ટ્ટ', 'Ì': 'ઠ્ઠ',
    'Î': 'ણ્', 'Ï': 'ણ', 'Ð': 'ત્', 'Ñ': 'ત્ત', 'Ò': 'ત્ત્',
    'Ó': 'ત્ર', 'Ô': 'ત્ર્ય', 'Õ': 'થ્', 'Ö': 'દ્ર', '×': 'દૃ',
    'Ø': 'દ્દ', 'Ù': 'દ્ધ', 'Ú': 'દ્મ', 'Û': 'દ્વ', 'Ü': 'દ્વ',
    'Ý': 'ધ્', 'Þ': 'ન્', 'ß': 'ન્ન', 'à': 'પ્', 'á': 'પ્ત',
    'â': 'પ્ર', 'å': 'બ્', 'æ': 'ભ્', 'ç': 'મ્', 'è': 'ધ્',
    'é': VIRAMA + 'ય',
    'ë': 'લ્', 'ì': 'વ્', 'í': 'શ્', 'î': 'શ્ર', 'ï': 'શ્',
    'ð': 'શ્વ', 'ñ': 'શ્ન', 'ò': 'શ્ચ', 'ó': 'ષ્', 'ô': 'ષ્ટ',
    'õ': 'સ્', 'ö': 'સ્ર', '÷': 'સ્ત્ર', 'ù': 'હૃ', 'û': 'હ્મ',
    'ü': 'હ્ય', 'ý': 'ળ્', 'þ': 'ળ્', 'ÿ': 'ક્ષ્',
    'Œ': 'હ્ન', 'ˆ': 'જ્જ', '˜': 'દ્ભ', '—': '',
    '‘': 'પ', '’': 'થ', '‚': 'ત્ત', '“': 'ન', '”': 'સ્ત્ર',
    's': 'ત', 'v': 'દ',
    '‰': 'લ્લ', '‹': 'હ્વ', '›': 'ષ્ઠ',
}

GUJ7_PRE_I = {'r', 'q', '['}
GUJ7_PRE_I_ANUS = {'t', '~'}
GUJ7_POST_REPH = {'®', '¯', '}', '£'}

GUJ_CONSONANTS = set('કખગઘઙચછજઝઞટઠડઢણતથદધનપફબભમયરલળવશષસહ')
GUJ_MATRAS = {
    MATRA_AA, MATRA_I, MATRA_II, MATRA_U, MATRA_UU, MATRA_R,
    MATRA_E, MATRA_AI, MATRA_O, MATRA_AU, ANUSVARA, VIRAMA, VIRAMA + 'ર', VIRAMA + 'ય',
}


def _fix_shifted_guj_vowels(s: str) -> str:
    # Collapse 'બહ્મ્ર' -> 'બ્રહ્મ' (CorelDRAW splits slant r mark '°' after 'û')
    s = s.replace('બહ્મ્ર', 'બ્રહ્મ')
    # Collapse space between vowel/matra and trailing anusvara ('નુ ં' -> 'નું ')
    s = re.sub(r'(\u0A82)[ \xa0]+([\u0ABE-\u0ACC])', r'\2\1 ', s)
    s = re.sub(r'([\u0ABE-\u0ACC])[ \xa0]+(\u0A82)', r'\1\2 ', s)
    # Collapse space before trailing ે / ા when preceded by vowel/matra ('ચોખા ે' -> 'ચોખે')
    # Fix invalid floating top vowel 'ે'/'ૈ' shifted one syllable right:
    # e.g. અવેી -> એવી, પાતેાના -> પોતાના, તનેા -> તેના, બઠેી -> બેઠી, આઢેી -> ઓઢી, વરૈાગ્ય -> વૈરાગ્ય, હતેુ -> હેતુ
    s = re.sub(
        r'([\u0A85-\u0AB9](?:\u0ACD[\u0A85-\u0AB9])?\u0ABE?)([\u0A85-\u0AB9](?:\u0ACD)?)([\u0AC7\u0AC8])([\u0ABE\u0AC0\u0AC1\u0ACB]|(?=[અ-હ]))',
        lambda m: (
            (m.group(1) + m.group(3))
            .replace('અ' + MATRA_E, 'એ')
            .replace('અ' + MATRA_AI, 'ઐ')
            .replace('આ' + MATRA_E, 'ઓ')
            .replace('આ' + MATRA_AI, 'ઔ')
            .replace('અ' + MATRA_AA + MATRA_E, 'ઓ')
            .replace(MATRA_AA + MATRA_E, MATRA_O)
            .replace(MATRA_AA + MATRA_AI, MATRA_AU)
            + m.group(2) + m.group(4)
        ) if (m.group(2).endswith(VIRAMA) or m.group(4) in (MATRA_AA, MATRA_II, MATRA_U, MATRA_O)) else m.group(0),
        s,
    )
    # Fix floating subscript u/uu shifted right past one bare consonant:
    # e.g. મખુા -> મુખા, આસરુી -> આસુરી, મકૂે -> મૂકે, ઋતમુાં -> ઋતુમાં, યક્ુત -> યુક્ત
    s = re.sub(r'([\u0A85-\u0AB9])([\u0A85-\u0AB9])\u0ACD([\u0AC1\u0AC2])', r'\1\3\2' + VIRAMA, s)
    s = re.sub(r'([\u0A85-\u0AB9])([\u0A85-\u0AB9])([\u0AC1\u0AC2])([\u0ABE\u0AC0\u0AC7\u0AC8])', r'\1\3\2\4', s)
    return s


def decode_shree_guj7(text: str) -> str:
    # CorelDRAW / Shree-Lipi PDFs often emit a space/punctuation before trailing matras/anusvara/reph.
    text = re.sub(r'([ \xa0]+)([puyz|Ÿ©¡¥¦¢„®¯}\£\]])', r'\2\1', text)
    text = re.sub(r'([,.?!;\-]+)([¡¥¢®¯©u|y„])', r'\2\1', text)
    text = text.replace('bû°', 'b°û').replace('bû²', 'b²û')
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        matched = False
        for seq, val in GUJ7_MULTI:
            if text.startswith(seq, i):
                tokens.append(('STR', val))
                i += len(seq)
                matched = True
                break
        if matched:
            continue
        ch = text[i]
        if ch in GUJ7_PRE_I or ch in GUJ7_PRE_I_ANUS:
            tokens.append(('PRE', ch))
            i += 1
        elif ch in GUJ7_POST_REPH:
            tokens.append(('REPH', ch))
            i += 1
        elif ch == 'Å':
            nxt = text[i + 1] if i + 1 < n else ''
            if nxt in ('y', '|', 'u', '©', 'p'):
                tokens.append(('STR', 'જ'))
            else:
                tokens.append(('STR', 'જ'))
                tokens.append(('STR', MATRA_AA))
            i += 1
        elif ch in ('$', '>'):
            i += 1
        elif ch in GUJ7_CHAR:
            tokens.append(('STR', GUJ7_CHAR[ch]))
            i += 1
        else:
            tokens.append(('STR', ch))
            i += 1

    out = []
    i = 0
    while i < len(tokens):
        kind, val = tokens[i]
        if kind == 'PRE':
            # Sometimes SHREE-GUJ7 places a narrow 'r' (matra i) slightly left of the previous
            # consonant's trailing vowel/anusvara mark (e.g., h+r+©+Ñ = વૃત્તિ, d+r+|+s+® = મૂર્તિ).
            j = i + 1
            leading_marks = []
            while j < len(tokens) and tokens[j][0] == 'STR' and tokens[j][1] in (MATRA_U, MATRA_UU, MATRA_R, ANUSVARA):
                leading_marks.append(tokens[j][1])
                j += 1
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
                out.extend(leading_marks)
                out.append(MATRA_I)
                i = j
                continue
            out.extend(leading_marks)
            out.extend(cluster)
            out.append(MATRA_I)
            if val in GUJ7_PRE_I_ANUS:
                out.append(ANUSVARA)
            i = j
        elif kind == 'REPH':
            out.append(('REPH', val))
            i += 1
        else:
            out.append(val)
            i += 1

    out2 = []
    for item in out:
        if isinstance(item, tuple) and item[0] == 'REPH':
            val = item[1]
            pos = len(out2) - 1
            while pos >= 0 and isinstance(out2[pos], str) and out2[pos] in GUJ_MATRAS:
                pos -= 1
            while pos - 1 >= 0 and isinstance(out2[pos - 1], str) and out2[pos - 1].endswith(VIRAMA):
                pos -= 1
            if pos >= 0:
                out2.insert(pos, 'ર્')
                if val == '¯':
                    out2.append(ANUSVARA)
                elif val in ('}', '£'):
                    out2.append(MATRA_E)
            else:
                out2.append('ર્')
        else:
            out2.append(item)

    s = ''.join(out2)
    for a, b in (
        ('અ' + MATRA_AA + MATRA_E, 'ઓ'),
        ('અ' + MATRA_AA + MATRA_AI, 'ઔ'),
        ('અ' + MATRA_AA, 'આ'),
        ('અ' + MATRA_E, 'એ'),
        ('અ' + MATRA_AI, 'ઐ'),
        (MATRA_AA + MATRA_E, MATRA_O),
        (MATRA_AA + MATRA_AI, MATRA_AU),
    ):
        s = s.replace(a, b)
    s = re.sub(r'\u0ACD([\u0ABE-\u0ACC])', r'\1', s)
    s = re.sub(r'\u0A82([\u0ABE-\u0ACC])', r'\1' + ANUSVARA, s)
    s = re.sub(r'\u0AC7{2,}', MATRA_E, s)
    s = re.sub(r'(\u0ACB|\u0ACC)\u0AC7', r'\1', s)
    s = re.sub(r'\u0ABF\u0AC7', MATRA_I, s)
    s = re.sub(r'\u0AC1{2,}', MATRA_U, s)
    s = _fix_shifted_guj_vowels(s)
    # Clean stray matras immediately following space or sentence start
    s = re.sub(r'(^|\s)([\u0ABE-\u0ACD])', r'\1', s)
    return s


# --- SHREE-DEV7 (Sanskrit Devanagari) -> Unicode Devanagari ---
D_VIRAMA = "\u094D"
D_ANUSVARA = "\u0902"
D_AA = "\u093E"
D_I = "\u093F"
D_II = "\u0940"
D_U = "\u0941"
D_UU = "\u0942"
D_R = "\u0943"
D_E = "\u0947"
D_AI = "\u0948"
D_O = "\u094B"
D_AU = "\u094C"

DEV7_MULTI = [
    ('&&', '॥'),
    ('&', '।'),
    ('L²>', 'ङ्'),
    ('Îm', 'त्त'),
    ('‚m', 'ज्ज'),
]

DEV7_CHAR = {
    ' ': ' ', '-': '-', ':': ':', '@': 'ऽ',
    '0': '०', '1': '१', '2': '२', '3': '३', '4': '४',
    '5': '५', '6': '६', '7': '७', '8': '८', '9': '९',
    'A': 'अ', 'B': 'इ', 'C': 'उ', 'E': 'ए', 'F': 'ऋ',
    'H': 'क', 'I': 'ख', 'J': 'ग', 'K': 'घ', 'L': 'ङ्',
    'M': 'च', 'N': 'छ', 'O': 'ज', 'Q': 'ट', 'R': 'ठ', 'S': 'ड', 'T': 'ढ',
    'U': 'ण', 'V': 'त', 'W': 'थ', 'X': 'द', 'Y': 'ध', 'Z': 'न',
    '^': 'भ', '_': 'प', '`': 'फ', 'a': 'र', 'b': 'ल', 'c': 'ल', 'd': 'व',
    'e': 'श', 'f': 'ष', 'g': 'स', 'h': 'ह', 'j': 'क्ष',
    'k': 'ज्ञ', 'l': 'श्र',
    'm': D_AA, 'n': 'प', 'o': D_E, 'r': D_II,
    's': D_II, 't': D_II + D_ANUSVARA, 'u': D_U, 'w': D_U, 'y': D_U,
    '¡': D_AI, '£': D_AI, '¥': D_R, '§': D_ANUSVARA, '¨': D_ANUSVARA,
    '«': D_VIRAMA + 'र', '²': D_VIRAMA,
    '³': 'क्', '¶': 'य', 'º': 'क्त', '»': 'ख्',
    'Á': 'ज्', 'Ä': 'ञ्', 'À': 'च्', 'Ê': 'ण्', 'Ë': 'त्', 'Ì': 'त्र',
    'Í': 'त्र्', 'Î': 'त्त्', 'Ð': 'द्र', 'Ñ': 'दृ', 'Ò': 'द्',
    'Õ': 'द्ध', 'Ø': 'द्भ', 'Ú': 'द्य', 'Û': 'द्व', 'Ü': 'ध्', 'Ý': 'न्', 'Þ': 'न्न',
    'ß': 'प्', 'à': 'प्र', 'á': 'प्त', 'ã': 'ब्', 'ä': 'भ्', 'å': 'म्',
    'é': 'रु', 'ê': 'रू', 'ë': 'ल्', 'ì': 'व्', 'í': 'श्', 'î': 'ष्',
    'ï': 'ष्ट', 'ð': 'ष्ठ', 'ñ': 'स्', 'ò': 'स्र',
    '÷': 'ह्म', 'ø': 'ह्', 'û': 'श्', 'ü': 'श्च', 'ý': 'श्न्', 'þ': D_U, 'œ': 'श्व',
    '‘': 'म', '’': 'फ', '“': 'ङ्ग', '‚': 'ज्', '†': 'ह्ण', 'ˆ': 'ह्ल',
    '~': 'ब',
}

DEV7_PRE_I = {'{', '[', 'q', 'p'}
DEV7_POST_REPH = {'©', '}', 'ª'}

DEV_CONSONANTS = set('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह')
DEV_MATRAS = {D_AA, D_I, D_II, D_U, D_UU, D_R, D_E, D_AI, D_O, D_AU, D_ANUSVARA, D_VIRAMA, D_VIRAMA + 'र'}


def decode_shree_dev7(text: str) -> str:
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        matched = False
        for seq, val in DEV7_MULTI:
            if text.startswith(seq, i):
                tokens.append(('STR', val))
                i += len(seq)
                matched = True
                break
        if matched:
            continue
        ch = text[i]
        if ch in DEV7_PRE_I:
            tokens.append(('PRE', ch))
            i += 1
        elif ch in DEV7_POST_REPH:
            tokens.append(('REPH', ch))
            i += 1
        elif ch in ('$', '>'):
            i += 1
        elif ch in DEV7_CHAR:
            tokens.append(('STR', DEV7_CHAR[ch]))
            i += 1
        else:
            tokens.append(('STR', ch))
            i += 1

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
                if not any(c in DEV_CONSONANTS for c in tv) and tv not in (D_VIRAMA, D_VIRAMA + 'र'):
                    break
                cluster.append(tv)
                j += 1
                if tv.endswith(D_VIRAMA):
                    continue
                if j < len(tokens) and tokens[j][0] == 'STR' and tokens[j][1].startswith(D_VIRAMA):
                    continue
                break
            if not cluster:
                out.append(D_I)
                i += 1
                continue
            out.extend(cluster)
            out.append(D_I)
            i = j
        elif kind == 'REPH':
            out.append(('REPH', val))
            i += 1
        else:
            out.append(val)
            i += 1

    out2 = []
    for item in out:
        if isinstance(item, tuple) and item[0] == 'REPH':
            val = item[1]
            pos = len(out2) - 1
            while pos >= 0 and isinstance(out2[pos], str) and out2[pos] in DEV_MATRAS:
                pos -= 1
            while pos - 1 >= 0 and isinstance(out2[pos - 1], str) and out2[pos - 1].endswith(D_VIRAMA):
                pos -= 1
            if pos >= 0:
                out2.insert(pos, 'र्')
                if val == '}':
                    out2.append(D_E)
                elif val == 'ª':
                    out2.append(D_ANUSVARA)
            else:
                out2.append('र्')
        else:
            out2.append(item)

    s = ''.join(out2)
    for a, b in (
        ('अ' + D_AA + D_E, 'ओ'),
        ('अ' + D_AA + D_AI, 'औ'),
        ('अ' + D_AA, 'आ'),
        ('अ' + D_E, 'ए'),
        ('अ' + D_AI, 'ऐ'),
        (D_AA + D_E, D_O),
        (D_AA + D_AI, D_AU),
    ):
        s = s.replace(a, b)
    s = re.sub(r'\u0902([\u093E-\u094C])', r'\1' + D_ANUSVARA, s)
    return s
