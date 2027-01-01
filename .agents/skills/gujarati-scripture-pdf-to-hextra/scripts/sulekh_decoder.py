"""Decoder for legacy Sulekh Gujarati (Guj_GopikaTwo-*, Guj_*_SULEKH) and Devanagari (Hin_CC-Devnagri_*) PDF text."""

import re

# Gujarati Unicode codepoints
G_VIRAMA = "\u0ACD"
G_ANUSVARA = "\u0A82"
G_VISARGA = "\u0A83"
G_MATRA_AA = "\u0ABE"
G_MATRA_I = "\u0ABF"
G_MATRA_II = "\u0AC0"
G_MATRA_U = "\u0AC1"
G_MATRA_UU = "\u0AC2"
G_MATRA_R = "\u0AC3"
G_MATRA_E = "\u0AC7"
G_MATRA_AI = "\u0AC8"
G_MATRA_O = "\u0ACB"
G_MATRA_AU = "\u0ACC"

# Devanagari Unicode codepoints
D_VIRAMA = "\u094D"
D_ANUSVARA = "\u0902"
D_CANDRABINDU = "\u0901"
D_VISARGA = "\u0903"
D_MATRA_AA = "\u093E"
D_MATRA_I = "\u093F"
D_MATRA_II = "\u0940"
D_MATRA_U = "\u0941"
D_MATRA_UU = "\u0942"
D_MATRA_R = "\u0943"
D_MATRA_E = "\u0947"
D_MATRA_AI = "\u0948"
D_MATRA_O = "\u094B"
D_MATRA_AU = "\u094C"

GUJ_HALF_WITH_AA = {
    'G': 'ઘ',
    'H': 'હ્ય',
    '^': 'ત્ત',
    'X': 'ત્ર',
    'J': 'સ્ર',
    'x': 'ક્ષ',
    'w': 'ષ',
    'm': 'મ',
    'v': 'વ',
    't': 'ત',
    's': 'સ',
    'k': 'ક',
    'l': 'લ',
    'n': 'ન',
    'p': 'પ',
    'g': 'ગ',
    'c': 'ચ',
    'b': 'બ',
    'j': 'જ',
    'K': 'ખ',
    'L': 'ળ',
    'N': 'ણ',
    'D': 'ધ',
    'B': 'ભ',
    'T': 'થ',
    'S': 'શ',
}

GUJ_HALF_WITHOUT_AA = {
    'G': 'ઘ્',
    'H': 'હ્ય',
    '^': 'ત્ત્',
    'X': 'ત્ર્',
    'J': 'સ્ર્',
    'x': 'ક્ષ્',
    'w': 'ષ્',
    'm': 'મ્',
    'v': 'વ્',
    't': 'ત્',
    's': 'સ્',
    'k': 'ક્',
    'l': 'લ્',
    'n': 'ન્',
    'p': 'પ્',
    'g': 'ગ્',
    'c': 'ચ્',
    'b': 'બ્',
    'j': 'જ્',
    'K': 'ખ્',
    'L': 'ળ્',
    'N': 'ણ્',
    'D': 'ધ્',
    'B': 'ભ્',
    'T': 'થ્',
    'S': 'શ્',
}

GUJ_MAP = {
    ' ': ' ', '\xa0': ' ',
    '!': '!', ',': ',', '-': '-', '–': '-', ':': ':', ';': ';', '?': '?',
    '.': '.', '/': '/', '(': '(', ')': ')',
    '"': '"', "'": "'",
    '“': '“', '”': '”',
    '¬': '?',
    '0': '૦', '1': '૧', '2': '૨', '3': '૩', '4': '૪',
    '5': '૫', '6': '૬', '7': '૭', '8': '૮', '9': '૯',
    # Independent vowels / special combos
    'á': 'અ',
    'å': 'ઇ',
    'æ': 'ઈ',
    'é': 'ઉ',
    'ø': 'ઉ',
    'ê': 'ઊ',
    'ù': 'ઊં',
    '°': 'ઋ',
    '±': 'ઋ',
    '™': 'ઈં',
    'š': 'ઈં',
    # Consonants
    '»': 'ક', '>': 'ક્ક', '®': 'ક્ર', 'q': 'ક્ત', 'k': 'ક્',
    '¼': 'ખ', 'K': 'ખ્',
    '½': 'ગ', 'g': 'ગ્',
    '¾': 'ઘ',
    '¿': 'ચ', 'c': 'ચ્',
    'À': 'છ',
    'Á': 'જ', '’': 'જા', '‘': 'જી', 'j': 'જ્',
    'Â': 'ઝ',
    'Ã': 'ટ',
    'Ä': 'ઠ', 'Q': 'ઠ્ઠ',
    'Å': 'ડ', 'f': 'ડ્ડ',
    'Æ': 'ઢ',
    'Ç': 'ણ', 'N': 'ણ્',
    'È': 'ત', '^': 'ત્ત', 't': 'ત્',
    'É': 'થ', 'T': 'થ્',
    'Ê': 'દ', '¨': 'દ્ર', ']': 'દ્વ', '}': 'દ્ધ', 'Y': 'દ્ય',
    '¦': 'દૃ', '§': 'દ્દ', 'M': 'દ્મ',
    'Ë': 'ધ', 'D': 'ધ્',
    'Ì': 'ન', 'ƒ': 'ન્ન', 'n': 'ન્',
    'Í': 'પ', 'p': 'પ્',
    'Î': 'ફ',
    'Ï': 'બ', 'b': 'બ્',
    'Ð': 'ભ', 'B': 'ભ્',
    'Ñ': 'મ', 'm': 'મ્',
    'Ò': 'ય',
    'Ó': 'ર', 'r': 'રુ', '#': 'રૂ',
    'Ô': 'લ', 'l': 'લ્',
    'Õ': 'વ', 'v': 'વ્',
    'Ö': 'શ',  # note: Ö is actually સ in Sulekh! Fixed below
    '×': 'શ', 'S': 'શ્', 'Ù': 'શ્ર', 'œ': 'શ્વ', '@': 'શ્ચ', '—': 'શ્ન', 'W': 'શ્',
    'Ø': 'ષ', 'w': 'ષ્',
    'Ú': 'હ', '[': 'હ્ય', '_': 'હૃ', '{': 'હ્ન', '¤': 'હ્લા', '¢': 'હ્મ',
    'Û': 'ળ', 'L': 'ળ્',
    'Ü': 'ક્ષ', 'x': 'ક્ષ્',
    'Ý': 'ત્ર', 'X': 'ત્ર',
    'Þ': 'જ્ઞ',
    'J': 'સ્ર',
    # Dependent vowel signs & modifiers
    'â': G_MATRA_AA,
    'ä': G_MATRA_II,
    'ç': G_MATRA_U,
    'u': G_MATRA_U,
    'è': G_MATRA_UU,
    'U': G_MATRA_UU,
    'ö': G_MATRA_R,
    'ë': G_MATRA_E,
    'e': G_MATRA_E + G_ANUSVARA,
    'ì': G_MATRA_AI,
    'E': G_MATRA_AI + G_ANUSVARA,
    'í': G_MATRA_O,
    'î': G_MATRA_AU,
    'O': G_MATRA_AU + G_ANUSVARA,
    'ï': G_ANUSVARA,
    'o': G_ANUSVARA,
    'ð': G_VISARGA,
    'z': G_VIRAMA,
    'ý': G_VIRAMA + 'ર',
    '÷': G_VIRAMA + 'ર',
    '¥': G_VIRAMA + 'ય',
    'ñ': '।',
    'ó': '॥',
    's': 'સ્',
    '`': '્વ',
    '\\': G_VIRAMA + 'લ',
}
# Fix: in Sulekh, Ö = સ, × = શ
GUJ_MAP['Ö'] = 'સ'

GUJ_PRE_I = {'ã', '*', 'i', 'ü'}
GUJ_POST_REPH = {'ô', 'õ', 'þ'}

GUJ_CONSONANTS = set('કખગઘઙચછજઝઞટઠડઢણતથદધનપફબભમયરલળવશષસહ')
GUJ_MATRAS = {
    G_MATRA_AA, G_MATRA_I, G_MATRA_II, G_MATRA_U, G_MATRA_UU, G_MATRA_R,
    G_MATRA_E, G_MATRA_AI, G_MATRA_O, G_MATRA_AU, G_ANUSVARA, G_VISARGA,
}

# Build Devanagari map by offsetting Gujarati consonants/vowels/matras where identical
def _to_dev_str(s: str) -> str:
    out = []
    for ch in s:
        cp = ord(ch)
        if 0x0A81 <= cp <= 0x0AEF:
            # Map Gujarati codepoint to Devanagari counterpart
            if ch == 'ળ':
                out.append('ळ')
            elif ch == '૰' or cp == 0x0AB4:
                out.append(ch)
            else:
                out.append(chr(cp - 0x0180))
        else:
            out.append(ch)
    return ''.join(out)

DEV_MAP = {k: _to_dev_str(v) for k, v in GUJ_MAP.items()}
DEV_MAP.update({
    'd': D_VIRAMA,
    'R': 'रू',
    '™': 'कृ',
    'û': D_CANDRABINDU,
    '#': 'ए',
    'G': 'घ्',
    'E': D_MATRA_AI + D_ANUSVARA,
})


def _reorder_sulekh_tokens(tokens, cons_set, virama, matras, matra_i, matra_ii, anusvara, reph_prefix):
    """Apply pre-i placement, post-reph placement, and matra normalization."""
    out = []
    i = 0
    n = len(tokens)
    while i < n:
        kind, val = tokens[i]
        if kind == 'PRE_I':
            # val is ('', anusvara_or_empty, has_reph)
            extra_anus, has_reph = val
            # Collect following consonant cluster
            cluster = []
            i += 1
            while i < n and tokens[i][0] == 'STR':
                s = tokens[i][1]
                cluster.append(s)
                i += 1
                # Stop once the string does NOT end with virama (base consonant complete)
                if not s.endswith(virama):
                    break
            if cluster:
                if has_reph:
                    out.append(reph_prefix)
                out.extend(cluster)
                out.append(matra_i)
                if extra_anus:
                    out.append(extra_anus)
            else:
                if has_reph:
                    out.append(reph_prefix)
                out.append(matra_i)
                if extra_anus:
                    out.append(extra_anus)
            continue

        if kind == 'POST_REPH':
            extra_mod = val  # '' or anusvara or matra_ii
            # Move reph before the preceding base syllable (consonant cluster + optional matras)
            if out:
                idx = len(out) - 1
                # Skip trailing matras / anusvara
                joined_tail = list(''.join(out))
                pos = len(joined_tail) - 1
                while pos >= 0 and joined_tail[pos] in matras:
                    pos -= 1
                # Walk back to start of consonant cluster
                if pos >= 0 and joined_tail[pos] in cons_set:
                    while pos >= 2 and joined_tail[pos - 1] == virama and joined_tail[pos - 2] in cons_set:
                        pos -= 2
                    joined_tail.insert(pos, reph_prefix[0])
                    joined_tail.insert(pos + 1, reph_prefix[1])
                    if extra_mod:
                        joined_tail.append(extra_mod)
                    out = [''.join(joined_tail)]
                    i += 1
                    continue
            out.append(reph_prefix + extra_mod)
            i += 1
            continue

        out.append(val)
        i += 1

    return ''.join(out)


def _decode_generic(raw: str, cmap, half_with_aa, half_without_aa, is_dev=False) -> str:
    if not raw:
        return ''
    virama = D_VIRAMA if is_dev else G_VIRAMA
    anusvara = D_ANUSVARA if is_dev else G_ANUSVARA
    matra_aa = D_MATRA_AA if is_dev else G_MATRA_AA
    matra_i = D_MATRA_I if is_dev else G_MATRA_I
    matra_ii = D_MATRA_II if is_dev else G_MATRA_II
    matra_e = D_MATRA_E if is_dev else G_MATRA_E
    matra_ai = D_MATRA_AI if is_dev else G_MATRA_AI
    matra_o = D_MATRA_O if is_dev else G_MATRA_O
    matra_au = D_MATRA_AU if is_dev else G_MATRA_AU
    ind_a = 'अ' if is_dev else 'અ'
    ind_aa = 'आ' if is_dev else 'આ'
    ind_e = 'ए' if is_dev else 'એ'
    ind_ai = 'ऐ' if is_dev else 'ઐ'
    ind_o = 'ओ' if is_dev else 'ઓ'
    ind_au = 'औ' if is_dev else 'ઔ'
    reph = 'र्' if is_dev else 'ર્'
    cons_set = set(_to_dev_str(''.join(GUJ_CONSONANTS))) if is_dev else GUJ_CONSONANTS
    matras = set(_to_dev_str(''.join(GUJ_MATRAS))) if is_dev else GUJ_MATRAS

    tokens = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        # Double danda
        if ch == 'ó' and i + 1 < n and raw[i + 1] == 'ó':
            tokens.append(('STR', '॥'))
            i += 2
            continue
        # Half-consonants that consume following 'â'
        if ch in half_with_aa:
            if i + 1 < n and raw[i + 1] == 'â':
                tokens.append(('STR', half_with_aa[ch]))
                i += 2
            else:
                tokens.append(('STR', half_without_aa[ch]))
                i += 1
            continue
        if ch == 'ã' or ch == '*':
            tokens.append(('PRE_I', ('', False)))
            i += 1
            continue
        if ch == 'i':
            tokens.append(('PRE_I', (anusvara, False)))
            i += 1
            continue
        if ch == 'ü':
            tokens.append(('PRE_I', ('', True)))
            i += 1
            continue
        if ch == 'ô':
            tokens.append(('POST_REPH', ''))
            i += 1
            continue
        if ch == 'õ':
            tokens.append(('POST_REPH', anusvara))
            i += 1
            continue
        if ch == 'þ':
            tokens.append(('POST_REPH', matra_ii))
            i += 1
            continue
        if ch == 'I':
            tokens.append(('STR', matra_ii + anusvara))
            i += 1
            continue
        tokens.append(('STR', cmap.get(ch, ch)))
        i += 1

    text = _reorder_sulekh_tokens(tokens, cons_set, virama, matras, matra_i, matra_ii, anusvara, reph)

    # Combine independent vowel અ + matra into proper vowel letters
    text = text.replace(ind_aa + matra_ai, ind_au)
    text = text.replace(ind_aa + matra_e, ind_o)
    text = text.replace(ind_e + matra_e, ind_ai)
    text = text.replace(ind_a + matra_aa + matra_e + anusvara, ind_o + anusvara)
    text = text.replace(ind_a + matra_aa + matra_ai + anusvara, ind_au + anusvara)
    text = text.replace(ind_a + matra_aa + matra_o, ind_o)
    text = text.replace(ind_a + matra_aa + matra_au, ind_au)
    text = text.replace(ind_a + matra_o, ind_o)
    text = text.replace(ind_a + matra_au, ind_au)
    text = text.replace(ind_a + matra_e, ind_e)
    text = text.replace(ind_a + matra_ai, ind_ai)
    text = text.replace(ind_a + matra_aa, ind_aa)

    # Combine ા + ેં / ૈં / ો / ૌ / ે / ૈ
    text = text.replace(matra_aa + matra_e + anusvara, matra_o + anusvara)
    text = text.replace(matra_aa + matra_ai + anusvara, matra_au + anusvara)
    text = text.replace(matra_aa + matra_e, matra_o)
    text = text.replace(matra_aa + matra_ai, matra_au)
    text = text.replace(matra_aa + matra_o, matra_o)
    text = text.replace(matra_aa + matra_au, matra_au)

    # Ensure canonical matra-before-anusvara order and collapse duplicate anusvara
    matra_class = '[\u0ABE-\u0ACC]' if not is_dev else '[\u093E-\u094C]'
    text = re.sub(rf'{anusvara}({matra_class})', rf'\1{anusvara}', text)
    text = re.sub(rf'{anusvara}+', anusvara, text)

    # Collapse accidental double rakar (e.g. ગ્ર્રંથ -> ગ્રંથ)
    ra_char = 'र' if is_dev else 'ર'
    text = re.sub(rf'({virama}{ra_char})\1+', r'\1', text)

    # Collapse accidental double aa matras and repeated identical matras (e.g. ેે, ુુ, ોે)
    text = re.sub(rf'{matra_aa}+', matra_aa, text)
    if not is_dev:
        text = re.sub(r'([િીુૂૃેૈોૌ])\1+', r'\1', text)
        text = text.replace('ોે', 'ો')
        text = text.replace('િી', 'ી')
        text = re.sub(r'(મહાર)\s+(ાજ)', r'\1\2', text)
    text = re.sub(rf'{virama}{matra_aa}', '', text)
    # Fix Gujarati single 'ó' leftovers
    text = text.replace('ó', '॥')
    # Fix Sulekh using visarga preceded by space as colon (e.g. "ચરિત્ર ઃ ૧", "દોહા ઃ")
    visarga = D_VISARGA if is_dev else G_VISARGA
    text = re.sub(rf'\s+{visarga}', ':', text)
    # Fix punctuation spacing
    text = re.sub(r' +([,;:.!?।॥])', r'\1', text)
    return text


def decode_sulekh_guj(raw: str) -> str:
    return _decode_generic(raw, GUJ_MAP, GUJ_HALF_WITH_AA, GUJ_HALF_WITHOUT_AA, is_dev=False)


def decode_sulekh_dev(raw: str) -> str:
    dev_half_aa = {k: _to_dev_str(v) for k, v in GUJ_HALF_WITH_AA.items()}
    dev_half_no = {k: _to_dev_str(v) for k, v in GUJ_HALF_WITHOUT_AA.items()}
    return _decode_generic(raw, DEV_MAP, dev_half_aa, dev_half_no, is_dev=True)


def is_devanagari_font(font_family: str) -> bool:
    return 'Hin_' in font_family or 'Devnagri' in font_family


def is_sulekh_guj_font(font_family: str) -> bool:
    return 'Guj_' in font_family
