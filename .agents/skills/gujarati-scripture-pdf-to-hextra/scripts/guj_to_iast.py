"""Gujarati Unicode to Romanized IAST transliterator for Swaminarayan scriptures."""

import re

DEV_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
DEV_CONSONANT_IAST = {
    'क': 'k', 'ख': 'kh', 'ग': 'g', 'घ': 'gh', 'ङ': 'ṅ',
    'च': 'c', 'छ': 'ch', 'ज': 'j', 'झ': 'jh', 'ञ': 'ñ',
    'ट': 'ṭ', 'ठ': 'ṭh', 'ड': 'ḍ', 'ढ': 'ḍh', 'ण': 'ṇ',
    'त': 't', 'थ': 'th', 'द': 'd', 'ध': 'dh', 'न': 'n',
    'प': 'p', 'फ': 'ph', 'ब': 'b', 'भ': 'bh', 'म': 'm',
    'य': 'y', 'र': 'r', 'ल': 'l', 'व': 'v',
    'श': 'ś', 'ष': 'ṣ', 'स': 's', 'ह': 'h', 'ळ': 'ḷ',
}
DEV_INDEP_VOWEL_IAST = {
    'अ': 'a', 'आ': 'ā', 'इ': 'i', 'ई': 'ī', 'उ': 'u', 'ऊ': 'ū',
    'ऋ': 'ṛ', 'ॠ': 'ṝ', 'ए': 'e', 'ऐ': 'ai', 'ओ': 'o', 'औ': 'au', 'ॐ': 'Oṁ',
}
DEV_MATRA_IAST = {
    '\u093E': 'ā', '\u093F': 'i', '\u0940': 'ī', '\u0941': 'u', '\u0942': 'ū',
    '\u0943': 'ṛ', '\u0944': 'ṝ', '\u0947': 'e', '\u0948': 'ai', '\u094B': 'o', '\u094C': 'au',
}

CONSONANT_IAST = {
    'ક': 'k', 'ખ': 'kh', 'ગ': 'g', 'ઘ': 'gh', 'ઙ': 'ṅ',
    'ચ': 'c', 'છ': 'ch', 'જ': 'j', 'ઝ': 'jh', 'ઞ': 'ñ',
    'ટ': 'ṭ', 'ઠ': 'ṭh', 'ડ': 'ḍ', 'ઢ': 'ḍh', 'ણ': 'ṇ',
    'ત': 't', 'થ': 'th', 'દ': 'd', 'ધ': 'dh', 'ન': 'n',
    'પ': 'p', 'ફ': 'ph', 'બ': 'b', 'ભ': 'bh', 'મ': 'm',
    'ય': 'y', 'ર': 'r', 'લ': 'l', 'વ': 'v',
    'શ': 'ś', 'ષ': 'ṣ', 'સ': 's', 'હ': 'h', 'ળ': 'ḷ',
}

INDEP_VOWEL_IAST = {
    'અ': 'a', 'આ': 'ā', 'ઇ': 'i', 'ઈ': 'ī', 'ઉ': 'u', 'ઊ': 'ū',
    'ઋ': 'ṛ', 'એ': 'e', 'ઐ': 'ai', 'ઓ': 'o', 'ઔ': 'au', 'ૐ': 'Oṁ',
}

MATRA_IAST = {
    '\u0ABE': 'ā', '\u0ABF': 'i', '\u0AC0': 'ī', '\u0AC1': 'u', '\u0AC2': 'ū',
    '\u0AC3': 'ṛ', '\u0AC7': 'e', '\u0AC8': 'ai', '\u0ACB': 'o', '\u0ACC': 'au',
}

PROPER_NAMES = {
    'śrī': 'Śrī',
    'śrīhari': 'Śrīhari',
    'śrīkṛṣṇa': 'Śrīkṛṣṇa',
    'śrīkṛṣṇanā': 'Śrīkṛṣṇanā',
    'śrījī': 'Śrījī',
    'śrījīmahārāj': 'Śrījīmahārāj',
    'sahajānand': 'Sahajānand',
    'sahajānandasvāmī': 'Sahajānandasvāmī',
    'nārāyaṇ': 'Nārāyaṇ',
    'naranārāyaṇ': 'Naranārāyaṇ',
    'bhakti': 'Bhakti',
    'dharma': 'Dharma',
    'dharmadev': 'Dharmadev',
    'bhaktimātā': 'Bhaktimātā',
    'ghanaśyām': 'Ghanaśyām',
    'nīlakaṇṭh': 'Nīlakaṇṭh',
    'puruṣottam': 'Puruṣottam',
    'vāsudev': 'Vāsudev',
    'rādhākṛṣṇa': 'Rādhākṛṣṇa',
    'rāmānand': 'Rāmānand',
    'muktānand': 'Muktānand',
    'niṣkuḷānand': 'Niṣkuḷānand',
    'brahmānand': 'Brahmānand',
    'gopāḷānand': 'Gopāḷānand',
    'guṇātītānand': 'Guṇātītānand',
    'svāmī': 'Svāmī',
    'mahārāj': 'Mahārāj',
    'akṣaradhām': 'Akṣaradhām',
    'golok': 'Golok',
    'badrīkāśram': 'Badrīkāśram',
    'gaḍhaḍā': 'Gaḍhaḍā',
    'varatāl': 'Varatāl',
    'bhuj': 'Bhuj',
    'bhaktacintāmaṇi': 'Bhaktacintāmaṇi',
    'vacanāmṛt': 'Vacanāmṛt',
    'harismṛti': 'Harismṛti',
    'śrīharilīlākalpataru': 'Śrīharilīlākalpataru',
    'śrīharilīlā': 'Śrīharilīlā',
    'kalpataru': 'Kalpataru',
    'raghuvīrajī': 'Raghuvīrajī',
    'raghuvīrācārya': 'Raghuvīrācārya',
    'pavitrānand': 'Pavitrānand',
    'śukānand': 'Śukānand',
    'abhayasiṁha': 'Abhayasiṁha',
    'mānasiṁha': 'Mānasiṁha',
    'acintyānand': 'Acintyānand',
    'bhagavatprasādajī': 'Bhagavatprasādajī',
    'ānandasvarūpadās': 'Ānandasvarūpadās',
    'sardhār': 'Sardhār',
    'vṛttālay': 'Vṛttālay',
    'jīrṇadurga': 'Jīrṇadurga',
    'durgapur': 'Durgapur',
    'kṛṣṇa': 'Kṛṣṇa',
    'harikṛṣṇa': 'Harikṛṣṇa',
}


GUJ_DIGITS = str.maketrans('૦૧૨૩૪૫૬૭૮૯', '0123456789')
TO_GUJ_DIGITS = str.maketrans('0123456789', '૦૧૨૩૪૫૬૭૮૯')

def _dev_nasal_for_next(next_cons: str) -> str:
    if not next_cons:
        return 'ṁ'
    if next_cons in 'कखगघङ':
        return 'ṅ'
    if next_cons in 'चछजझञ':
        return 'ñ'
    if next_cons in 'टठडढण':
        return 'ṇ'
    if next_cons in 'तथदधन':
        return 'n'
    if next_cons in 'पफबभम':
        return 'm'
    return 'ṁ'


def dev_word_to_iast(word: str) -> str:
    """Transliterate a Devanagari (Sanskrit) word to IAST, keeping final inherent 'a'."""
    if not any('\u0900' <= c <= '\u097F' for c in word):
        return word
    out = []
    i = 0
    n = len(word)
    while i < n:
        ch = word[i]
        if ch in DEV_INDEP_VOWEL_IAST:
            out.append(DEV_INDEP_VOWEL_IAST[ch])
            i += 1
        elif ch in DEV_CONSONANT_IAST:
            cluster = [ch]
            j = i + 1
            while j + 1 < n and word[j] == '\u094D' and word[j + 1] in DEV_CONSONANT_IAST:
                cluster.append(word[j + 1])
                j += 2
            has_virama = (j < n and word[j] == '\u094D')
            if has_virama:
                j += 1
            c_str = ''.join(DEV_CONSONANT_IAST[c] for c in cluster)
            if has_virama:
                out.append(c_str)
            elif j < n and word[j] in DEV_MATRA_IAST:
                out.append(c_str + DEV_MATRA_IAST[word[j]])
                j += 1
            else:
                out.append(c_str + 'a')
            i = j
        elif ch == '\u0901' or ch == '\u0902':
            nxt = word[i + 1] if (i + 1 < n and word[i + 1] in DEV_CONSONANT_IAST) else ''
            out.append(_dev_nasal_for_next(nxt))
            i += 1
        elif ch == '\u0903' or ch == ':':
            out.append('ḥ')
            i += 1
        elif ch == 'ऽ':
            out.append("'")
            i += 1
        elif ch in '०१२३४५६७८९':
            out.append(ch.translate(DEV_DIGITS))
            i += 1
        elif ch == '।':
            out.append('|')
            i += 1
        elif ch == '॥':
            out.append('||')
            i += 1
        elif ch in DEV_MATRA_IAST or ch == '\u094D':
            i += 1
        else:
            out.append(ch)
            i += 1
    return ''.join(out)


def nasal_for_next(next_cons: str) -> str:
    if not next_cons:
        return 'ṁ'
    if next_cons in 'કખગઘઙ':
        return 'ṅ'
    if next_cons in 'ચછજઝઞ':
        return 'ñ'
    if next_cons in 'ટઠડઢણ':
        return 'ṇ'
    if next_cons in 'તથદધન':
        return 'n'
    if next_cons in 'પફબભમ':
        return 'm'
    return 'ṁ'


def guj_word_to_iast(word: str) -> str:
    if not any('\u0A80' <= c <= '\u0AFF' for c in word):
        return word
    tokens = []
    i = 0
    n = len(word)
    while i < n:
        ch = word[i]
        if ch in INDEP_VOWEL_IAST:
            tokens.append(('V', INDEP_VOWEL_IAST[ch], False))
            i += 1
        elif ch in CONSONANT_IAST:
            cluster = [ch]
            j = i + 1
            while j + 1 < n and word[j] == '\u0ACD' and word[j + 1] in CONSONANT_IAST:
                cluster.append(word[j + 1])
                j += 2
            has_trailing_virama = (j < n and word[j] == '\u0ACD')
            if has_trailing_virama:
                j += 1
            c_str = ''.join(CONSONANT_IAST[c] for c in cluster)
            is_conjunct = len(cluster) > 1
            if has_trailing_virama:
                tokens.append(('C_HAL', c_str, is_conjunct))
            elif j < n and word[j] in MATRA_IAST:
                tokens.append(('CV', c_str + MATRA_IAST[word[j]], is_conjunct))
                j += 1
            else:
                tokens.append(('CA', c_str, is_conjunct))
            i = j
        elif ch == '\u0A81' or ch == '\u0A82':
            nxt_cons = word[i + 1] if (i + 1 < n and word[i + 1] in CONSONANT_IAST) else ''
            tokens.append(('N', nasal_for_next(nxt_cons), False))
            i += 1
        elif ch == '\u0A83' or ch == ':':
            tokens.append(('H', 'ḥ', False))
            i += 1
        elif ch == 'ઽ':
            tokens.append(('O', "'", False))
            i += 1
        elif ch in '૦૧૨૩૪૫૬૭૮૯':
            tokens.append(('D', ch.translate(GUJ_DIGITS), False))
            i += 1
        elif ch == '।':
            tokens.append(('P', '|', False))
            i += 1
        elif ch == '॥':
            tokens.append(('P', '||', False))
            i += 1
        elif ch in MATRA_IAST or ch == '\u0ACD':
            # Discard orphaned combining marks in source typos rather than leaking Indic codepoints into IAST
            i += 1
        else:
            tokens.append(('O', ch, False))
            i += 1

    syllables = sum(1 for t in tokens if t[0] in ('V', 'CV', 'CA'))
    out = []
    for idx, (kind, val, is_conj) in enumerate(tokens):
        if kind == 'CA':
            is_last_phonetic = all(tokens[k][0] in ('P', 'D', 'O') for k in range(idx + 1, len(tokens)))
            if is_last_phonetic and syllables >= 2 and not is_conj:
                out.append(val)
            else:
                out.append(val + 'a')
        else:
            out.append(val)
    return ''.join(out)


def guj_to_iast(text: str, cap_after_dash: bool = True) -> str:
    """Convert Unicode Gujarati (and embedded Devanagari Sanskrit) text to Romanized IAST English transliteration."""
    text = text.replace('।', '|').replace('॥', '||').translate(GUJ_DIGITS).translate(DEV_DIGITS)
    parts = re.split(r'(\s+|[,.\-!?\'"“”|()]+)', text)
    res = []
    cap_next = True
    for p in parts:
        if not p or re.match(r'^[\s,.\-!?\'"“”|()]+$', p):
            res.append(p)
            if cap_after_dash and '-' in p:
                cap_next = True
            continue
        iast = dev_word_to_iast(p) if any('\u0900' <= c <= '\u097F' for c in p) else guj_word_to_iast(p)
        low = iast.lower()
        if low in PROPER_NAMES:
            iast = PROPER_NAMES[low]
        elif cap_next and iast and iast[0].isalpha():
            iast = iast[0].upper() + iast[1:]
        cap_next = False
        res.append(iast)
    return ''.join(res)
