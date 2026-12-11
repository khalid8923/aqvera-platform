"""Linguistics & Language Sciences tools (20).

Deterministic linguistic analysis: phonetics, morphology, syntax, and corpus
tools. English and Arabic are named where relevant; Arabic-specific processing
is limited and documented. No tool claims full Arabic support unless validated.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Optional

from app.tools.helpers import (
    choose,
    fmt,
    integer,
    number,
    parse_numbers,
    pct,
    require,
    result,
    text_input,
)
from app.tools.registry import register
from app.tools.types import ToolField, ToolInputError

DOMAIN = "linguistics"

# ---- Core ------------------------------------------------------------------


@register(
    "ling-ipa-chart",
    domain=DOMAIN,
    level="core",
    category="phonetics",
    name="IPA Chart Explorer",
    description="Looks up IPA symbols by category with place/manner/voicing descriptors for English consonants and vowels.",
    fields=[
        ToolField("category", "IPA category", "select", required=True, default="consonants", options=[
            {"value": "consonants", "label": "Consonants (pulmonic)"},
            {"value": "vowels", "label": "Vowels (monophthongs)"},
        ]),
        ToolField("symbol", "IPA symbol (optional lookup)", "text", required=False, default=""),
    ],
)
def ipa_chart(data: dict) -> dict:
    category = choose(data.get("category"), ["consonants", "vowels"], label="Category", default="consonants")
    symbol = text_input(data, "symbol", required=False)
    consonants = [
        {"symbol": "p", "place": "Bilabial", "manner": "Plosive", "voicing": "Voiceless", "example": "pen"},
        {"symbol": "b", "place": "Bilabial", "manner": "Plosive", "voicing": "Voiced", "example": "bat"},
        {"symbol": "t", "place": "Alveolar", "manner": "Plosive", "voicing": "Voiceless", "example": "ten"},
        {"symbol": "d", "place": "Alveolar", "manner": "Plosive", "voicing": "Voiced", "example": "dog"},
        {"symbol": "k", "place": "Velar", "manner": "Plosive", "voicing": "Voiceless", "example": "cat"},
        {"symbol": "g", "place": "Velar", "manner": "Plosive", "voicing": "Voiced", "example": "go"},
        {"symbol": "f", "place": "Labiodental", "manner": "Fricative", "voicing": "Voiceless", "example": "fish"},
        {"symbol": "v", "place": "Labiodental", "manner": "Fricative", "voicing": "Voiced", "example": "very"},
        {"symbol": "s", "place": "Alveolar", "manner": "Fricative", "voicing": "Voiceless", "example": "see"},
        {"symbol": "z", "place": "Alveolar", "manner": "Fricative", "voicing": "Voiced", "example": "zoo"},
        {"symbol": "S", "place": "Postalveolar", "manner": "Fricative", "voicing": "Voiceless", "example": "ship (IPA: S)"},
        {"symbol": "Z", "place": "Postalveolar", "manner": "Fricative", "voicing": "Voiced", "example": "vision (IPA: Z)"},
        {"symbol": "m", "place": "Bilabial", "manner": "Nasal", "voicing": "Voiced", "example": "man"},
        {"symbol": "n", "place": "Alveolar", "manner": "Nasal", "voicing": "Voiced", "example": "no"},
        {"symbol": "N", "place": "Velar", "manner": "Nasal", "voicing": "Voiced", "example": "sing (IPA: N)"},
        {"symbol": "l", "place": "Alveolar", "manner": "Approximant", "voicing": "Voiced", "example": "light"},
        {"symbol": "r", "place": "Alveolar", "manner": "Approximant", "voicing": "Voiced", "example": "right"},
        {"symbol": "w", "place": "Labial-velar", "manner": "Approximant", "voicing": "Voiced", "example": "wet"},
        {"symbol": "j", "place": "Palatal", "manner": "Approximant", "voicing": "Voiced", "example": "yes (IPA: j)"},
        {"symbol": "h", "place": "Glottal", "manner": "Fricative", "voicing": "Voiceless", "example": "hat"},
    ]
    vowels = [
        {"symbol": "i", "height": "Close", "backness": "Front", "rounded": "Unrounded", "example": "see"},
        {"symbol": "I", "height": "Near-close", "backness": "Front", "rounded": "Unrounded", "example": "sit (IPA: I)"},
        {"symbol": "e", "height": "Close-mid", "backness": "Front", "rounded": "Unrounded", "example": "face"},
        {"symbol": "ae", "height": "Open", "backness": "Front", "rounded": "Unrounded", "example": "trap (IPA: ae)"},
        {"symbol": "A", "height": "Open", "backness": "Back", "rounded": "Unrounded", "example": "father (IPA: A)"},
        {"symbol": "O", "height": "Open-mid", "backness": "Back", "rounded": "Rounded", "example": "thought (IPA: O)"},
        {"symbol": "u", "height": "Close", "backness": "Back", "rounded": "Rounded", "example": "goose"},
        {"symbol": "U", "height": "Near-close", "backness": "Back", "rounded": "Rounded", "example": "foot (IPA: U)"},
        {"symbol": "2", "height": "Open-mid", "backness": "Central", "rounded": "Unrounded", "example": "strut (IPA: 2)"},
        {"symbol": "@", "height": "Mid", "backness": "Central", "rounded": "Unrounded", "example": "about (IPA: @)"},
    ]
    items = consonants if category == "consonants" else vowels
    if symbol:
        matches = [it for it in items if it["symbol"] == symbol]
        if not matches:
            raise ToolInputError(f"Symbol '{symbol}' not found in {category}.")
        item = matches[0]
        if category == "consonants":
            summary = f"IPA /{symbol}/: {item['place']}, {item['manner']}, {item['voicing']} (example: {item['example']})."
        else:
            summary = f"IPA /{symbol}/: {item['height']}, {item['backness']}, {'rounded' if item['rounded'] else 'unrounded'} (example: {item['example']})."
        return result(summary, data={"symbol": symbol, "category": category, "details": item})
    summary = f"{category.title()}: {len(items)} symbols listed."
    return result(
        summary,
        table={"columns": ["Symbol", "Descriptor 1", "Descriptor 2", "Descriptor 3", "Example"], "rows": [
            [it["symbol"], it.get("place", it.get("height", "")), it.get("manner", it.get("backness", "")), it.get("voicing", "rounded" if it.get("rounded", False) else "unrounded"), it["example"]] for it in items
        ]},
        data={"category": category, "symbols": items},
        assumptions=["English (General American / Received Pronunciation) exemplars; symbols use ASCII approximations for non-Latin IPA glyphs."],
        warnings=["IPA reference only; does not teach pronunciation or transcription skill."],
    )


@register(
    "ling-articulatory",
    domain=DOMAIN,
    level="core",
    category="phonetics",
    name="Articulatory Phonetics Explorer",
    description="Describes the articulation of a consonant or vowel: place, manner, voicing, tongue height/backness, lip rounding.",
    fields=[
        ToolField("symbol", "IPA symbol (ASCII approximation)", "text", required=True, default="t"),
        ToolField("type", "Segment type", "select", required=True, default="consonant", options=[
            {"value": "consonant", "label": "Consonant"},
            {"value": "vowel", "label": "Vowel"},
        ]),
    ],
    has_visualization=True,
)
def articulatory(data: dict) -> dict:
    symbol = text_input(data, "symbol", required=True)
    seg_type = choose(data.get("type"), ["consonant", "vowel"], label="Type", default="consonant")
    if seg_type == "consonant":
        table = {
            "p": ("Bilabial", "Plosive", "Voiceless"), "b": ("Bilabial", "Plosive", "Voiced"),
            "t": ("Alveolar", "Plosive", "Voiceless"), "d": ("Alveolar", "Plosive", "Voiced"),
            "k": ("Velar", "Plosive", "Voiceless"), "g": ("Velar", "Plosive", "Voiced"),
            "f": ("Labiodental", "Fricative", "Voiceless"), "v": ("Labiodental", "Fricative", "Voiced"),
            "s": ("Alveolar", "Fricative", "Voiceless"), "z": ("Alveolar", "Fricative", "Voiced"),
            "m": ("Bilabial", "Nasal", "Voiced"), "n": ("Alveolar", "Nasal", "Voiced"),
            "l": ("Alveolar", "Approximant", "Voiced"), "r": ("Alveolar", "Approximant", "Voiced"),
        }
        if symbol not in table:
            raise ToolInputError(f"Consonant /{symbol}/ not in reference table.")
        place, manner, voicing = table[symbol]
        visualization = {
            "type": "articulation_diagram",
            "segment": symbol,
            "place": place,
            "manner": manner,
            "voicing": voicing,
        }
        summary = f"/{symbol}/ is a {voicing} {place} {manner}."
    else:
        table = {
            "i": ("Close", "Front", "Unrounded"), "e": ("Close-mid", "Front", "Unrounded"),
            "ae": ("Open", "Front", "Unrounded"), "A": ("Open", "Back", "Unrounded"),
            "O": ("Open-mid", "Back", "Rounded"), "u": ("Close", "Back", "Rounded"),
            "@": ("Mid", "Central", "Unrounded"),
        }
        if symbol not in table:
            raise ToolInputError(f"Vowel /{symbol}/ not in reference table.")
        height, backness, rounding = table[symbol]
        visualization = {
            "type": "vowel_diagram",
            "segment": symbol,
            "height": height,
            "backness": backness,
            "rounded": rounding,
        }
        rounded_str = "rounded" if rounding == "Rounded" else "unrounded"
        summary = f"/{symbol}/ is a {height} {backness} {rounded_str} vowel."
    return result(
        summary,
        table={"columns": ["Property", "Value"], "rows": [
            ["Symbol", symbol],
            ["Type", seg_type],
            ["Detail 1", table[symbol][0]],
            ["Detail 2", table[symbol][1]],
            ["Detail 3", table[symbol][2]],
        ]},
        data={"symbol": symbol, "type": seg_type, "details": table[symbol]},
        assumptions=["English exemplars; ASCII approximations for IPA glyphs."],
        warnings=["Phonetics reference only; articulation varies by speaker and language."],
        visualization=visualization,
    )


@register(
    "ling-syllable-analyzer",
    domain=DOMAIN,
    level="core",
    category="phonology",
    name="Syllable Analyzer",
    description="Estimates syllable count in an English word using vowel-group heuristics.",
    fields=[
        ToolField("word", "English word", "text", required=True, default="syllable"),
    ],
)
def syllable_analyzer(data: dict) -> dict:
    word = text_input(data, "word", required=True)
    clean = re.sub(r"[^a-zA-Z]", "", word).lower()
    if not clean:
        raise ToolInputError("Provide a word with at least one letter.")
    vowel_groups = re.findall(r"[aeiouy]+", clean)
    count = len(vowel_groups)
    if clean.endswith("e") and count > 1:
        count -= 1
    count = max(count, 1)
    summary = f'"{word}": ~ {count} syllable(s) (heuristic estimate).'
    return result(
        summary,
        formula="Syllables ~ number of vowel groups (silent-e adjusted)",
        table={"columns": ["Field", "Value"], "rows": [
            ["Word", word],
            ["Cleaned", clean],
            ["Vowel groups", str(len(vowel_groups))],
            ["Estimated syllables", str(count)],
        ]},
        data={"word": word, "cleaned": clean, "vowel_groups": len(vowel_groups), "syllables": count},
        assumptions=["English orthography; vowel-group heuristic is approximate and language-specific."],
        warnings=["English-only heuristic; not valid for Arabic or other writing systems. Do not apply to non-English words."],
    )


@register(
    "ling-minimal-pairs",
    domain=DOMAIN,
    level="core",
    category="phonology",
    name="Minimal Pairs Trainer",
    description="Checks whether two English words form a minimal pair (differ by exactly one phoneme segment in our simplified ASCII key).",
    fields=[
        ToolField("word1", "First word", "text", required=True, default="bat"),
        ToolField("word2", "Second word", "text", required=True, default="pat"),
    ],
)
def minimal_pairs(data: dict) -> dict:
    w1 = text_input(data, "word1", required=True).lower()
    w2 = text_input(data, "word2", required=True).lower()
    c1 = re.sub(r"[^a-z]", "", w1)
    c2 = re.sub(r"[^a-z]", "", w2)
    if not c1 or not c2:
        raise ToolInputError("Both words must contain letters.")
    diff_positions = [i for i in range(min(len(c1), len(c2))) if c1[i] != c2[i]]
    length_diff = abs(len(c1) - len(c2))
    total_diff = len(diff_positions) + length_diff
    is_minimal = total_diff == 1 and len(c1) == len(c2)
    summary = f'"{w1}" vs "{w2}": {"minimal pair" if is_minimal else "not a minimal pair"} (differ by {total_diff} segment(s)).'
    return result(
        summary,
        table={"columns": ["Field", "Value"], "rows": [
            ["Word 1", w1],
            ["Word 2", w2],
            ["Length 1", str(len(c1))],
            ["Length 2", str(len(c2))],
            ["Differing positions", str(len(diff_positions))],
            ["Minimal pair", "Yes" if is_minimal else "No"],
        ]},
        data={"word1": w1, "word2": w2, "cleaned1": c1, "cleaned2": c2, "is_minimal_pair": is_minimal, "diff_count": total_diff},
        assumptions=["English orthography simplified to letter comparison; not a true phonemic analysis."],
        warnings=["English-only; letter-level comparison is not phonemic. Do not apply to Arabic script."],
    )


@register(
    "ling-phonological-rule",
    domain=DOMAIN,
    level="core",
    category="phonology",
    name="Phonological Rule Simulator",
    description="Applies a simple phonological rewrite rule (e.g. voicing assimilation) to an English word.",
    fields=[
        ToolField("word", "Input word", "text", required=True, default="cats"),
        ToolField("rule", "Rule", "select", required=True, default="final_devoicing", options=[
            {"value": "final_devoicing", "label": "Final obstruent devoicing (z->s at word end)"},
            {"value": "plural_voicing", "label": "Plural -s voicing (z after voiced, s after voiceless)"},
        ]),
    ],
)
def phonological_rule(data: dict) -> dict:
    word = text_input(data, "word", required=True).lower()
    rule = choose(data.get("rule"), ["final_devoicing", "plural_voicing"], label="Rule", default="final_devoicing")
    clean = re.sub(r"[^a-z]", "", word)
    if not clean:
        raise ToolInputError("Provide a word with letters.")
    output = clean
    steps = []
    if rule == "final_devoicing":
        if output.endswith(("z", "v", "d", "g", "b")):
            mapping = {"z": "s", "v": "f", "d": "t", "g": "k", "b": "p"}
            output = output[:-1] + mapping[output[-1]]
            steps.append(f"Final voiced obstruent {output[-1]!r} devoiced to {mapping[output[-1]]}.")
        else:
            steps.append("No final voiced obstruent; unchanged.")
    else:
        if output.endswith("s"):
            prev = output[-2] if len(output) > 1 else ""
            voiced = set("aeiouylmnr")
            if prev in voiced:
                steps.append("Final -s follows a voiced segment (retains /z/).")
            else:
                steps.append("Final -s follows a voiceless segment (realized /s/).")
        else:
            steps.append("Word does not end in -s; unchanged.")
    summary = f"{rule}: \"{word}\" -> \"{output}\"."
    return result(
        summary,
        table={"columns": ["Field", "Value"], "rows": [
            ["Input word", word],
            ["Rule", rule],
            ["Output", output],
        ]},
        data={"word": word, "rule": rule, "output": output, "steps": steps},
        assumptions=["Orthographic simplification of phonological rules; English only."],
        warnings=["English-only phonology sketch; not a generative grammar engine. Arabic has different phonotactics and rules."],
    )


@register(
    "ling-stress-intonation",
    domain=DOMAIN,
    level="core",
    category="phonology",
    name="Stress and Intonation Analyzer",
    description="Marks primary stress on a simplified English word and indicates intonation contour type.",
    fields=[
        ToolField("word", "English word", "text", required=True, default="pronunciation"),
        ToolField("sentence_type", "Sentence type", "select", required=True, default="statement", options=[
            {"value": "statement", "label": "Statement (falling)"},
            {"value": "yes_no_question", "label": "Yes/no question (rising)"},
            {"value": "wh_question", "label": "Wh- question (falling)"},
        ]),
    ],
)
def stress_intonation(data: dict) -> dict:
    word = text_input(data, "word", required=True).lower()
    sentence_type = choose(data.get("sentence_type"), ["statement", "yes_no_question", "wh_question"], label="Sentence type", default="statement")
    clean = re.sub(r"[^a-z]", "", word)
    if not clean:
        raise ToolInputError("Provide a word with letters.")
    vowels = "aeiouy"
    groups = [m.start() for m in re.finditer(r"[aeiouy]+", clean)]
    stress_pos = groups[-2] if len(groups) >= 2 else (groups[0] if groups else 0)
    stressed = clean[:stress_pos] + clean[stress_pos].upper() + clean[stress_pos + 1:]
    contour = {"statement": "falling", "yes_no_question": "rising", "wh_question": "falling"}[sentence_type]
    summary = f'"{word}": primary stress on "{stressed}"; {sentence_type} contour = {contour}.'
    return result(
        summary,
        table={"columns": ["Field", "Value"], "rows": [
            ["Word", word],
            ["Stressed form", stressed],
            ["Stress position", f"index {stress_pos} (0-based)"],
            ["Sentence type", sentence_type],
            ["Intonation contour", contour],
        ]},
        data={"word": word, "stressed": stressed, "stress_position": stress_pos, "sentence_type": sentence_type, "contour": contour},
        assumptions=["English stress heuristic; contour labels are intonation families, not phonetic transcriptions."],
        warnings=["English-only heuristic; Arabic stress and intonation follow different patterns."],
    )


# ---- Additional Core ----------------------------------------------------------


@register(
    "ling-morpheme-segmentation",
    domain=DOMAIN,
    level="core",
    category="morphology",
    name="Morpheme Segmentation and Glossing Tool",
    description="Segments an English word into root + affixes using a suffix/prefix lookup table and provides a simple gloss.",
    fields=[
        ToolField("word", "English word", "text", required=True, default="unhappiness"),
    ],
)
def morpheme_segmentation(data: dict) -> dict:
    word = text_input(data, "word", required=True).lower()
    clean = re.sub(r"[^a-z]", "", word)
    if not clean:
        raise ToolInputError("Provide a word with letters.")
    prefixes = {"un", "re", "pre", "dis", "mis", "over", "under", "in", "im", "il", "ir"}
    suffixes = {"ness", "ment", "tion", "sion", "able", "ible", "ful", "less", "ish", "ly", "er", "or", "ing", "ed", "s", "es", "al", "ic", "ive", "ize", "ise"}
    prefix = ""
    root = clean
    suffix = ""
    for p in sorted(prefixes, key=len, reverse=True):
        if clean.startswith(p) and len(clean) > len(p) + 1:
            prefix = p
            root = clean[len(p):]
            break
    for s in sorted(suffixes, key=len, reverse=True):
        if root.endswith(s) and len(root) > len(s):
            suffix = s
            root = root[:-len(s)]
            break
    segments = [x for x in [prefix, root, suffix] if x]
    prefix_disp = prefix if prefix else "-"
    suffix_disp = suffix if suffix else "-"
    summary = f'"{word}" -> {" + ".join(segments)} (root: "{root}", prefix: "{prefix_disp}", suffix: "{suffix_disp}").'
    return result(
        summary,
        table={"columns": ["Morpheme", "Type", "Text"], "rows": [
            [prefix_disp, "Prefix", prefix],
            [root, "Root", root],
            [suffix_disp, "Suffix", suffix],
        ]},
        data={"word": word, "cleaned": clean, "prefix": prefix, "root": root, "suffix": suffix, "segments": segments},
        assumptions=["English affix lookup table; one prefix and one suffix; recursive morphology not handled."],
        warnings=["English-only heuristic; Arabic uses nonconcatenative morphology (root-and-pattern) that this segmenter cannot handle."],
    )


@register(
    "ling-morphology-paradigm",
    domain=DOMAIN,
    level="core",
    category="morphology",
    name="Morphology Paradigm Builder",
    description="Generates the inflectional paradigm (singular/plural, present/past) for a regular English noun or verb.",
    fields=[
        ToolField("lemma", "English lemma (base form)", "text", required=True, default="walk"),
        ToolField("pos", "Part of speech", "select", required=True, default="verb", options=[
            {"value": "noun", "label": "Noun"},
            {"value": "verb", "label": "Verb"},
        ]),
    ],
)
def morphology_paradigm(data: dict) -> dict:
    lemma = text_input(data, "lemma", required=True).lower()
    pos = choose(data.get("pos"), ["noun", "verb"], label="Part of speech", default="verb")
    clean = re.sub(r"[^a-z]", "", lemma)
    if not clean:
        raise ToolInputError("Provide a word with letters.")
    if pos == "noun":
        if clean.endswith(("s", "x", "z", "ch", "sh")):
            plural = clean + "es"
        elif clean.endswith("y") and len(clean) > 1 and clean[-2] not in "aeiou":
            plural = clean[:-1] + "ies"
        else:
            plural = clean + "s"
        paradigm = {"singular": clean, "plural": plural}
        summary = f"Noun paradigm: {clean} -> {plural}."
    else:
        if clean.endswith("e"):
            past = clean + "d"
            ing = clean[:-1] + "ing"
        elif clean.endswith("y") and len(clean) > 1 and clean[-2] not in "aeiou":
            past = clean[:-1] + "ied"
            ing = clean[:-1] + "ying"
        else:
            past = clean + "ed"
            ing = clean + "ing"
        third = clean + "es" if clean.endswith(("s", "x", "z", "ch", "sh", "o")) else clean + "s"
        paradigm = {"base": clean, "third_person_sg": third, "past": past, "participle": ing}
        summary = f"Verb paradigm: {clean} -> {third} / {past} / {ing}."
    return result(
        summary,
        table={"columns": ["Form", "Word"], "rows": [[k, v] for k, v in paradigm.items()]},
        data={"lemma": clean, "pos": pos, "paradigm": paradigm},
        assumptions=["Regular English inflection; irregular forms (go/went, mouse/mice) are not handled."],
        warnings=["English-only; Arabic verbs use root-and-pattern with templates (awzan) not suffixation."],
    )


@register(
    "ling-word-formation",
    domain=DOMAIN,
    level="core",
    category="morphology",
    name="Word Formation and Derivation Tree",
    description="Shows how a derived English word is built from a root through derivational affixes (prefix -> root -> suffix).",
    fields=[
        ToolField("word", "Derived English word", "text", required=True, default="nationalization"),
    ],
)
def word_formation(data: dict) -> dict:
    word = text_input(data, "word", required=True).lower()
    clean = re.sub(r"[^a-z]", "", word)
    if not clean:
        raise ToolInputError("Provide a word with letters.")
    prefixes = {"un", "re", "pre", "dis", "mis", "over", "under", "anti", "pro"}
    suffixes = {"ization", "isation", "ation", "ment", "ness", "ity", "ful", "less", "al", "ic", "ive", "ize", "ise", "able", "ible", "er", "or", "ing", "ed", "ly"}
    prefix = ""
    root = clean
    suffix = ""
    for p in sorted(prefixes, key=len, reverse=True):
        if clean.startswith(p) and len(clean) > len(p) + 2:
            prefix = p
            root = clean[len(p):]
            break
    for s in sorted(suffixes, key=len, reverse=True):
        if root.endswith(s) and len(root) > len(s) + 1:
            suffix = s
            root = root[:-len(s)]
            break
    tree = {"root": root, "affixes": [a for a in [prefix, suffix] if a]}
    derivation = []
    if prefix:
        derivation.append(f'Add prefix "{prefix}" to "{root}" -> "{prefix + root}"')
    if suffix:
        derivation.append(f'Add suffix "{suffix}" -> "{prefix + root + suffix}"')
    prefix_disp = prefix if prefix else "-"
    suffix_disp = suffix if suffix else "-"
    summary = f'"{word}" = {" + ".join([a for a in [prefix, root, suffix] if a])}; root = "{root}".'
    return result(
        summary,
        table={"columns": ["Component", "Text"], "rows": [
            ["Prefix", prefix_disp],
            ["Root", root],
            ["Suffix", suffix_disp],
            ["Derived word", clean],
        ]},
        data={"word": clean, "prefix": prefix, "root": root, "suffix": suffix, "tree": tree, "derivation_steps": derivation},
        assumptions=["One prefix and one suffix; English derivational morphology only."],
        warnings=["English-only; does not handle conversion, compounding, or Arabic root-and-pattern morphology."],
    )


@register(
    "ling-grammatical-features",
    domain=DOMAIN,
    level="core",
    category="morphology",
    name="Grammatical Features Analyzer",
    description="Identifies basic grammatical features (number, person, tense, case) from an English word form using heuristics.",
    fields=[
        ToolField("word", "English word form", "text", required=True, default="cats"),
        ToolField("pos", "Assumed part of speech", "select", required=True, default="noun", options=[
            {"value": "noun", "label": "Noun"},
            {"value": "verb", "label": "Verb"},
        ]),
    ],
)
def grammatical_features(data: dict) -> dict:
    word = text_input(data, "word", required=True).lower()
    pos = choose(data.get("pos"), ["noun", "verb"], label="Part of speech", default="noun")
    clean = re.sub(r"[^a-z]", "", word)
    if not clean:
        raise ToolInputError("Provide a word with letters.")
    features = {}
    if pos == "noun":
        if clean.endswith("s") and not clean.endswith(("ss", "sh", "ch", "x", "z")):
            features["number"] = "plural"
            features["base"] = clean[:-1]
        else:
            features["number"] = "singular"
            features["base"] = clean
        features["case"] = "common"
        features["gender"] = "not marked (English)"
    else:
        if clean.endswith("ed"):
            features["tense"] = "past"
            features["aspect"] = "perfective"
            features["base"] = clean[:-2]
        elif clean.endswith("ing"):
            features["tense"] = "present"
            features["aspect"] = "progressive"
            features["base"] = clean[:-3]
        elif clean.endswith("s") and len(clean) > 2:
            features["tense"] = "present"
            features["person"] = "third person singular"
            features["base"] = clean[:-1]
        else:
            features["tense"] = "present"
            features["base"] = clean
        features["number"] = "not marked on form"
    summary = f'"{clean}" ({pos}): ' + "; ".join(f"{k} = {v}" for k, v in features.items())
    return result(
        summary,
        table={"columns": ["Feature", "Value"], "rows": [[k, v] for k, v in features.items()]},
        data={"word": clean, "pos": pos, "features": features},
        assumptions=["English inflectional morphology; heuristic, not a full morphological analyzer."],
        warnings=["English-only; Arabic verbs encode person, gender, number, mood, voice, and stem through templatic morphology."],
    )


# ---- Additional Advanced ------------------------------------------------------


@register(
    "ling-phonetic-transcription",
    domain=DOMAIN,
    level="advanced",
    category="phonetics",
    name="Phonetic Transcription Editor",
    description="Converts a simplified English word to an ASCII-approximated IPA-style transcription using a grapheme-to-phoneme lookup table.",
    fields=[
        ToolField("word", "English word", "text", required=True, default="cat"),
    ],
)
def phonetic_transcription(data: dict) -> dict:
    word = text_input(data, "word", required=True).lower()
    clean = re.sub(r"[^a-z]", "", word)
    if not clean:
        raise ToolInputError("Provide a word with letters.")
    g2p = {
        "a": "@", "b": "b", "c": "k", "d": "d", "e": "e", "f": "f", "g": "g",
        "h": "h", "i": "I", "j": "j", "k": "k", "l": "l", "m": "m", "n": "n",
        "o": "O", "p": "p", "q": "k", "r": "r", "s": "s", "t": "t", "u": "U",
        "v": "v", "w": "w", "x": "ks", "y": "j", "z": "z",
    }
    transcription = " ".join(g2p.get(ch, "?") for ch in clean)
    summary = f'"{clean}" -> /{transcription}/ (ASCII-approximated IPA, English illustrative).'
    return result(
        summary,
        table={"columns": ["Grapheme", "Approximated IPA"], "rows": [[ch, g2p.get(ch, "?")] for ch in clean]},
        data={"word": clean, "transcription": transcription},
        assumptions=["One grapheme -> one phoneme mapping; English illustrative only; not a real G2P model."],
        warnings=["English-only; not a phonemic transcription and not valid for Arabic script."],
    )


@register(
    "ling-dependency-tree",
    domain=DOMAIN,
    level="advanced",
    category="syntax",
    name="Dependency Tree Visualizer",
    description="Builds a simplified dependency tree (head -> dependents) for a short English sentence.",
    fields=[
        ToolField("sentence", "Simple English sentence", "text", required=True, default="The cat sat on the mat"),
    ],
    has_visualization=True,
)
def dependency_tree(data: dict) -> dict:
    sentence = text_input(data, "sentence", required=True)
    tokens = re.findall(r"\w+", sentence)
    if len(tokens) < 2:
        raise ToolInputError("Provide at least two words.")
    verb_like = {"sat", "ran", "ate", "chased", "sleeps", "runs", "eats", "is", "are", "was", "were", "on"}
    root_idx = 0
    for i, tok in enumerate(tokens):
        if tok.lower() in verb_like:
            root_idx = i
            break
    edges = []
    for i, tok in enumerate(tokens):
        if i == root_idx:
            edges.append({"dependent": tok, "head": "ROOT", "relation": "root"})
        else:
            head = tokens[root_idx]
            relation = "nsubj" if i < root_idx else "obj"
            edges.append({"dependent": tok, "head": head, "relation": relation})
    tree = {"root": tokens[root_idx], "edges": edges}
    visualization = {
        "type": "dependency_tree",
        "title": "Dependency Tree",
        "tokens": tokens,
        "edges": edges,
    }
    summary = f'Root: "{tokens[root_idx]}"; {len(edges)} dependency relation(s).'
    return result(
        summary,
        table={"columns": ["Dependent", "Head", "Relation"], "rows": [[e["dependent"], e["head"], e["relation"]] for e in edges]},
        data={"sentence": sentence, "tokens": tokens, "root_idx": root_idx, "tree": tree},
        assumptions=["English surface syntax; no auxiliaries, clauses, or long-distance dependencies."],
        warnings=["English-only illustrative dependency sketch; not a statistical parser."],
        visualization=visualization,
    )


@register(
    "ling-audio-annotation",
    domain=DOMAIN,
    level="advanced",
    category="phonetics",
    name="Audio Annotation Studio",
    description="Takes a list of timestamped audio segments and returns a structured annotation table (start, end, label) for further analysis.",
    fields=[
        ToolField("segments", "Segments (JSON array of {start, end, label})", "json", required=True, default='[{"start":0.0,"end":1.5,"label":"speech"},{"start":1.5,"end":3.0,"label":"silence"}]'),
    ],
    has_visualization=True,
)
def audio_annotation(data: dict) -> dict:
    raw = text_input(data, "segments", required=True)
    try:
        segments = __import__("json").loads(raw)
    except (ValueError, TypeError) as exc:
        raise ToolInputError("Segments must be a valid JSON array.") from exc
    if not isinstance(segments, list) or len(segments) == 0:
        raise ToolInputError("Provide at least one segment object.")
    parsed = []
    total_duration = 0.0
    for i, s in enumerate(segments):
        try:
            start = float(s["start"]); end = float(s["end"]); label = str(s.get("label", "segment"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ToolInputError(f"Segment {i} must have numeric start, end, and label fields.") from exc
        if end < start:
            raise ToolInputError(f"Segment {i}: end must be >= start.")
        parsed.append({"start": start, "end": end, "label": label, "duration": end - start})
        total_duration += end - start
    speech_duration = sum(s["duration"] for s in parsed if s["label"].lower() in ("speech", "talking", "voice"))
    speech_pct = speech_duration / total_duration if total_duration > 0 else 0
    visualization = {
        "type": "timeline",
        "title": "Audio Annotation Timeline",
        "x_label": "Time (s)",
        "segments": [{"start": s["start"], "end": s["end"], "label": s["label"]} for s in parsed],
    }
    summary = f"{len(parsed)} segment(s) over {fmt(total_duration, 2)} s; speech = {fmt(speech_duration, 2)} s ({pct(speech_pct)})."
    return result(
        summary,
        table={"columns": ["Start (s)", "End (s)", "Label", "Duration (s)"], "rows": [
            [fmt(s["start"], 2), fmt(s["end"], 2), s["label"], fmt(s["duration"], 2)] for s in parsed
        ]},
        data={"segments": parsed, "total_duration": total_duration, "speech_duration": speech_duration, "speech_pct": speech_pct},
        assumptions=["Segments are non-overlapping; timestamps in seconds."],
        warnings=["Annotation tool only; does not process audio files or perform speech recognition."],
        visualization=visualization,
    )


# ---- Additional Advanced ------------------------------------------------------


@register(
    "ling-vowel-quadrant",
    domain=DOMAIN,
    level="advanced",
    category="phonetics",
    name="Vowel Space Plotter",
    description="Plots English monophthong vowels in the vowel quadrilateral (height vs backness) and returns coordinates for rendering.",
    fields=[
        ToolField("vowel", "IPA symbol (ASCII approximation)", "select", required=True, default="i", options=[
            {"value": "i", "label": "/i/ (close front unrounded)"},
            {"value": "e", "label": "/e/ (close-mid front unrounded)"},
            {"value": "ae", "label": "/ae/ (open front unrounded)"},
            {"value": "A", "label": "/A/ (open back unrounded)"},
            {"value": "O", "label": "/O/ (open-mid back rounded)"},
            {"value": "u", "label": "/u/ (close back rounded)"},
            {"value": "@", "label": "/@/ (mid central unrounded)"},
        ]),
    ],
    has_visualization=True,
)
def vowel_quadrant(data: dict) -> dict:
    vowel = choose(data.get("vowel"), ["i", "e", "ae", "A", "O", "u", "@"], label="Vowel", default="i")
    # Quadrilateral coordinates: height (y) and backness (x)
    coord = {
        "i": (0.9, 0.1), "e": (0.7, 0.2), "ae": (0.3, 0.2), "A": (0.1, 0.8),
        "O": (0.3, 0.9), "u": (0.9, 0.9), "@": (0.5, 0.5),
    }
    desc = {
        "i": "Close front unrounded", "e": "Close-mid front unrounded",
        "ae": "Open front unrounded", "A": "Open back unrounded",
        "O": "Open-mid back rounded", "u": "Close back rounded",
        "@": "Mid central unrounded",
    }
    x, y = coord[vowel]
    other_rows = [[v, desc[v], fmt(cy), fmt(cx)] for v, (cx, cy) in coord.items() if v != vowel][:6]
    visualization = {
        "type": "scatter_plot",
        "title": "Vowel Space",
        "x_label": "Backness (front -> back)",
        "y_label": "Height (close -> open)",
        "series": [
            {
                "name": "Vowels",
                "points": [{"x": vx, "y": vy, "label": v} for v, (vx, vy) in coord.items()],
                "color": "#1f6feb",
            },
            {
                "name": "Selected",
                "points": [{"x": x, "y": y, "label": vowel}],
                "color": "#dc2626",
            },
        ],
        "selected": vowel,
    }
    summary = f"/{vowel}/: {desc[vowel]} at height={fmt(y)}, backness={fmt(x)}."
    return result(
        summary,
        table={"columns": ["Vowel", "Description", "Height", "Backness"], "rows": [[vowel, desc[vowel], fmt(y), fmt(x)]] + other_rows},
        data={"vowel": vowel, "description": desc[vowel], "height": y, "backness": x, "all_vowels": {v: {"height": cy, "backness": cx} for v, (cx, cy) in coord.items()}},
        assumptions=["Vowel quadrilateral is a schematic; actual articulatory space varies by speaker."],
        warnings=["English monophthongs only; diphthongs and Arabic vowels not included."],
        visualization=visualization,
    )


@register(
    "ling-consonant-chart",
    domain=DOMAIN,
    level="advanced",
    category="phonetics",
    name="Consonant Chart Visualizer",
    description="Places English pulmonic consonants in the place-by-manner chart and returns data for rendering.",
    fields=[
        ToolField("consonant", "IPA symbol (ASCII approximation)", "select", required=True, default="t", options=[
            {"value": "p", "label": "/p/"}, {"value": "b", "label": "/b/"}, {"value": "t", "label": "/t/"},
            {"value": "d", "label": "/d/"}, {"value": "k", "label": "/k/"}, {"value": "g", "label": "/g/"},
            {"value": "f", "label": "/f/"}, {"value": "v", "label": "/v/"}, {"value": "s", "label": "/s/"},
            {"value": "z", "label": "/z/"}, {"value": "m", "label": "/m/"}, {"value": "n", "label": "/n/"},
        ]),
    ],
    has_visualization=True,
)
def consonant_chart(data: dict) -> dict:
    consonant = choose(data.get("consonant"), ["p", "b", "t", "d", "k", "g", "f", "v", "s", "z", "m", "n"], label="Consonant", default="t")
    places = ["Bilabial", "Labiodental", "Alveolar", "Postalveolar", "Velar", "Glottal"]
    manners = ["Plosive", "Fricative", "Nasal", "Approximant"]
    chart = {
        "p": ("Bilabial", "Plosive", "Voiceless"), "b": ("Bilabial", "Plosive", "Voiced"),
        "t": ("Alveolar", "Plosive", "Voiceless"), "d": ("Alveolar", "Plosive", "Voiced"),
        "k": ("Velar", "Plosive", "Voiceless"), "g": ("Velar", "Plosive", "Voiced"),
        "f": ("Labiodental", "Fricative", "Voiceless"), "v": ("Labiodental", "Fricative", "Voiced"),
        "s": ("Alveolar", "Fricative", "Voiceless"), "z": ("Alveolar", "Fricative", "Voiced"),
        "m": ("Bilabial", "Nasal", "Voiced"), "n": ("Alveolar", "Nasal", "Voiced"),
    }
    place, manner, voicing = chart[consonant]
    pidx = places.index(place)
    midx = manners.index(manner)
    other_rows = [[c, chart[c][0], chart[c][1], chart[c][2]] for c in chart if c != consonant][:6]
    visualization = {
        "type": "scatter_plot",
        "title": "Consonant Chart (Place x Manner)",
        "x_label": "Place of articulation",
        "y_label": "Manner of articulation",
        "series": [
            {
                "name": "Consonants",
                "points": [{"x": places.index(chart[c][0]), "y": manners.index(chart[c][1]), "label": c, "voicing": chart[c][2]} for c in chart],
                "color": "#1f6feb",
            },
            {
                "name": "Selected",
                "points": [{"x": pidx, "y": midx, "label": consonant}],
                "color": "#dc2626",
            },
        ],
        "selected": consonant,
    }
    summary = f"/{consonant}/: {voicing} {place} {manner}."
    return result(
        summary,
        table={"columns": ["Consonant", "Place", "Manner", "Voicing"], "rows": [[consonant, place, manner, voicing]] + other_rows},
        data={"consonant": consonant, "place": place, "manner": manner, "voicing": voicing, "places": places, "manners": manners},
        assumptions=["English pulmonic consonants only; ASCII approximations for IPA glyphs."],
        warnings=["English-only; Arabic consonants include emphatics and uvulars not shown here."],
        visualization=visualization,
    )


@register(
    "ling-word-frequency",
    domain=DOMAIN,
    level="advanced",
    category="corpus",
    name="Word Frequency Analyzer",
    description="Computes word frequency counts, rank, and relative frequency for a target word in a corpus text.",
    fields=[
        ToolField("text", "Corpus text", "textarea", required=True, default="the cat sat on the mat the dog sat on the log the cat chased the mouse"),
        ToolField("target", "Target word", "text", required=True, default="cat"),
    ],
)
def word_frequency(data: dict) -> dict:
    text = text_input(data, "text", required=True)
    target = text_input(data, "target", required=True).lower()
    tokens = re.findall(r"\w+", text.lower())
    total = len(tokens)
    if total == 0:
        raise ToolInputError("Provide text with words.")
    freq = Counter(tokens)
    target_count = freq.get(target, 0)
    target_rank = sorted(freq.values(), reverse=True).index(target_count) + 1 if target_count > 0 else None
    rel_freq = target_count / total if total else 0
    summary = f'"{target}" occurs {target_count} time(s) (rank {target_rank}, relative frequency {pct(rel_freq)}).'
    return result(
        summary,
        formula="Relative frequency = count(target) / total tokens",
        table={"columns": ["Measure", "Value", "Unit"], "rows": [
            ["Total tokens", str(total), "—"],
            ['Target count', str(target_count), "—"],
            ["Target rank", str(target_rank) if target_rank else "not found", "—"],
            ["Relative frequency", pct(rel_freq), "—"],
        ]},
        data={"text": text, "target": target, "total_tokens": total, "target_count": target_count, "target_rank": target_rank, "relative_frequency": rel_freq, "top_words": freq.most_common(10)},
        assumptions=["Case-insensitive tokenization; frequency is raw count, not lemmatized."],
        warnings=["English word segmentation only; not valid for Arabic script."],
    )



# ---- Expert -----------------------------------------------------------------


@register(
    "ling-pos-tagger",
    domain=DOMAIN,
    level="expert",
    category="syntax",
    name="Part-of-Speech Tagger",
    description="Assigns simple part-of-speech tags to English words using a lookup suffix/prefix heuristic.",
    fields=[
        ToolField("sentence", "English sentence", "text", required=True, default="The cat sat on the mat"),
    ],
)
def pos_tagger(data: dict) -> dict:
    sentence = text_input(data, "sentence", required=True)
    tokens = re.findall(r"\w+", sentence)
    if not tokens:
        raise ToolInputError("Provide a sentence with words.")
    noun_suffixes = ("tion", "sion", "ment", "ness", "ity", "ance", "ence", "hood", "ship")
    verb_suffixes = ("ize", "ise", "ate", "ify", "en", "ing", "ed")
    adj_suffixes = ("ous", "ive", "al", "ful", "less", "able", "ible", "ic")
    articles = {"the", "a", "an"}
    pronouns = {"i", "you", "he", "she", "it", "we", "they", "me", "him", "her", "us", "them"}
    prepositions = {"on", "in", "at", "by", "for", "with", "about", "into", "from", "of", "to"}
    conjunctions = {"and", "or", "but", "because", "although", "if", "then"}
    tagged = []
    for tok in tokens:
        low = tok.lower()
        if low in articles:
            tag = "DET"
        elif low in pronouns:
            tag = "PRON"
        elif low in prepositions:
            tag = "ADP"
        elif low in conjunctions:
            tag = "CCONJ"
        elif low.endswith(noun_suffixes):
            tag = "NOUN"
        elif low.endswith(verb_suffixes):
            tag = "VERB"
        elif low.endswith(adj_suffixes):
            tag = "ADJ"
        elif low.endswith("ly"):
            tag = "ADV"
        elif low.endswith("s") and len(low) > 2:
            tag = "NOUN"
        else:
            tag = "NOUN"
        tagged.append({"token": tok, "tag": tag})
    summary = f"Tagged {len(tagged)} tokens: " + ", ".join(f"{t['token']}/{t['tag']}" for t in tagged)
    return result(
        summary,
        table={"columns": ["Token", "POS tag"], "rows": [[t["token"], t["tag"]] for t in tagged]},
        data={"sentence": sentence, "tokens": tokens, "tagged": tagged},
        assumptions=["English-only heuristic tagger; suffix-based; no context disambiguation."],
        warnings=["English-only; Arabic morphology uses a different tagset and tagger. Not a production NLP pipeline."],
    )


@register(
    "ling-syntax-tree",
    domain=DOMAIN,
    level="expert",
    category="syntax",
    name="Constituency Syntax Tree Builder",
    description="Builds a simplified constituency parse tree for a short English sentence (subject-verb-object skeleton).",
    fields=[
        ToolField("sentence", "Simple English sentence (NP VP structure)", "text", required=True, default="The cat sat"),
    ],
    has_visualization=True,
)
def syntax_tree(data: dict) -> dict:
    sentence = text_input(data, "sentence", required=True)
    tokens = re.findall(r"\w+", sentence)
    if len(tokens) < 2:
        raise ToolInputError("Provide at least two words for a sentence.")
    verb_like = {"sat", "ran", "ate", "chased", "sleeps", "runs", "eats", "is", "are", "was", "were"}
    split = 1
    for i, tok in enumerate(tokens):
        if tok.lower() in verb_like or tok.lower().endswith("ing") or tok.lower().endswith("ed"):
            split = i
            break
    np_tokens = tokens[:split]
    vp_tokens = tokens[split:]
    tree = {
        "label": "S",
        "children": [
            {"label": "NP", "children": [{"label": "Det/Noun", "leaf": t} for t in np_tokens]},
            {"label": "VP", "children": [{"label": "Verb", "leaf": t} for t in vp_tokens]},
        ],
    }
    visualization = {
        "type": "syntax_tree",
        "title": "Constituency Parse Tree",
        "tree": tree,
    }
    summary = f'S -> NP {" ".join(np_tokens)} | VP {" ".join(vp_tokens)} (simplified constituency skeleton).'
    return result(
        summary,
        table={"columns": ["Constituent", "Tokens"], "rows": [
            ["NP", " ".join(np_tokens)],
            ["VP", " ".join(vp_tokens)],
        ]},
        data={"sentence": sentence, "tokens": tokens, "tree": tree, "np": np_tokens, "vp": vp_tokens},
        assumptions=["English S -> NP VP skeleton; no recursion or clause structure."],
        warnings=["English-only illustrative parse; not a statistical parser. Arabic word order (VSO/SVO) and agreement differ."],
        visualization=visualization,
    )


@register(
    "ling-lexical-diversity",
    domain=DOMAIN,
    level="expert",
    category="corpus",
    name="Lexical Diversity Analyzer",
    description="Computes type-token ratio (TTR) and MTLD-like lexical diversity for a text.",
    fields=[
        ToolField("text", "Text to analyze", "textarea", required=True, default="the cat sat on the mat and the dog sat on the log the cat chased the mouse and the dog barked"),
    ],
)
def lexical_diversity(data: dict) -> dict:
    text = text_input(data, "text", required=True)
    tokens = re.findall(r"\w+", text.lower())
    total = len(tokens)
    if total == 0:
        raise ToolInputError("Provide text with words.")
    types = len(set(tokens))
    ttr = types / total
    factor = 0.72
    count = 0.0
    start = 0
    while start < total:
        seen = set()
        ttr_seg = 1.0
        end = start
        while end < total and ttr_seg > factor:
            seen.add(tokens[end])
            ttr_seg = len(seen) / (end - start + 1)
            end += 1
        count += 1.0
        start = end
    mtld_approx = total / max(count, 1)
    summary = f"TTR = {fmt(ttr, 3)} ({types} types / {total} tokens); approximate MTLD = {fmt(mtld_approx, 1)}."
    return result(
        summary,
        formula="TTR = types / tokens; MTLD ~ sequential fragments above TTR 0.72",
        table={"columns": ["Measure", "Value", "Unit"], "rows": [
            ["Total tokens", str(total), "—"],
            ["Unique types", str(types), "—"],
            ["TTR", fmt(ttr, 3), "—"],
            ["Approximate MTLD", fmt(mtld_approx, 1), "—"],
        ]},
        data={"text": text, "total_tokens": total, "types": types, "ttr": ttr, "mtld_approx": mtld_approx},
        assumptions=["Case-insensitive tokenization; MTLD is a rough approximation."],
        warnings=["English word segmentation; not valid for Arabic script or tokenless writing systems."],
    )


@register(
    "ling-readability",
    domain=DOMAIN,
    level="expert",
    category="corpus",
    name="Readability and Sentence Complexity Analyzer",
    description="Computes Flesch Reading Ease and Flesch-Kincaid Grade Level for English text.",
    fields=[
        ToolField("text", "English text", "textarea", required=True, default="The cat sat on the mat. The dog ran fast."),
    ],
)
def readability(data: dict) -> dict:
    text = text_input(data, "text", required=True)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    num_sentences = len(sentences)
    words = re.findall(r"\w+", text)
    num_words = len(words)
    if num_words == 0 or num_sentences == 0:
        raise ToolInputError("Provide text with words and sentences.")
    def syllables(w: str) -> int:
        w = w.lower()
        if not w:
            return 0
        groups = re.findall(r"[aeiouy]+", w)
        count = len(groups)
        if w.endswith("e") and count > 1:
            count -= 1
        return max(count, 1)
    total_syllables = sum(syllables(w) for w in words)
    avg_words_per_sentence = num_words / num_sentences
    avg_syllables_per_word = total_syllables / num_words
    fre = 206.835 - 1.015 * avg_words_per_sentence - 84.6 * avg_syllables_per_word
    fk_grade = 0.39 * avg_words_per_sentence + 11.8 * avg_syllables_per_word - 15.59
    if fre >= 90:
        level = "Very easy"
    elif fre >= 80:
        level = "Easy"
    elif fre >= 70:
        level = "Fairly easy"
    elif fre >= 60:
        level = "Plain English"
    elif fre >= 50:
        level = "Fairly difficult"
    elif fre >= 30:
        level = "Difficult"
    else:
        level = "Very difficult"
    summary = f"Flesch Reading Ease = {fmt(fre, 1)} ({level}); Flesch-Kincaid grade ~ {fmt(fk_grade, 1)}."
    return result(
        summary,
        formula="FRE = 206.835 - 1.015*(words/sentences) - 84.6*(syllables/words)",
        table={"columns": ["Measure", "Value", "Unit"], "rows": [
            ["Sentences", str(num_sentences), "—"],
            ["Words", str(num_words), "—"],
            ["Syllables", str(total_syllables), "—"],
            ["Avg words/sentence", fmt(avg_words_per_sentence, 2), "—"],
            ["Avg syllables/word", fmt(avg_syllables_per_word, 2), "—"],
            ["Flesch Reading Ease", fmt(fre, 1), "—"],
            ["FK grade level", fmt(fk_grade, 1), "grade"],
            ["Reading level", level, "—"],
        ]},
        data={"text": text, "sentences": num_sentences, "words": num_words, "syllables": total_syllables, "avg_words_per_sentence": avg_words_per_sentence, "avg_syllables_per_word": avg_syllables_per_word, "flesch_reading_ease": fre, "fk_grade": fk_grade, "level": level},
        assumptions=["English text; syllable heuristic is approximate."],
        warnings=["English-only readability formulas; Arabic readability uses different metrics."],
    )
