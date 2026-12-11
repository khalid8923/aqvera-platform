"""Biology tools (40).

Molecular biology, genetics, ecology, physiology, and sequence analysis. All
results come from deterministic sequence operations, population-genetics
formulas, or standard clinical/ecological equations. Predictive models are
labelled where the underlying biology is simplified.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Optional

import numpy as np
from scipy import stats

from app.tools.helpers import (
    choose,
    fmt,
    integer,
    number,
    numbers_input,
    pct,
    require,
    result,
    text_input,
)
from app.tools.registry import register
from app.tools.types import ToolField, ToolInputError

DOMAIN = "biology"
R_GAS = 8.314462618

_DNA_COMPLEMENT = str.maketrans(
    "ACGTNRYSWKMBDHVacgtnryswkmbdhv",
    "TGCANYRSWMKVHDBtgcanyrswmkvhdb",
)

_CODON_GROUPS = {
    "F": ["TTT", "TTC"],
    "L": ["TTA", "TTG", "CTT", "CTC", "CTA", "CTG"],
    "I": ["ATT", "ATC", "ATA"],
    "M": ["ATG"],
    "V": ["GTT", "GTC", "GTA", "GTG"],
    "S": ["TCT", "TCC", "TCA", "TCG", "AGT", "AGC"],
    "P": ["CCT", "CCC", "CCA", "CCG"],
    "T": ["ACT", "ACC", "ACA", "ACG"],
    "A": ["GCT", "GCC", "GCA", "GCG"],
    "Y": ["TAT", "TAC"],
    "*": ["TAA", "TAG", "TGA"],
    "H": ["CAT", "CAC"],
    "Q": ["CAA", "CAG"],
    "N": ["AAT", "AAC"],
    "K": ["AAA", "AAG"],
    "D": ["GAT", "GAC"],
    "E": ["GAA", "GAG"],
    "R": ["CGT", "CGC", "CGA", "CGG", "AGA", "AGG"],
    "G": ["GGT", "GGC", "GGA", "GGG"],
    "C": ["TGT", "TGC"],
    "W": ["TGG"],
}
CODON_TABLE = {codon: amino for amino, codons in _CODON_GROUPS.items() for codon in codons}
AMINO_ACIDS = {amino: codons for amino, codons in _CODON_GROUPS.items() if amino != "*"}
THREE_LETTER = {
    "A": "Ala", "R": "Arg", "N": "Asn", "D": "Asp", "C": "Cys", "E": "Glu",
    "Q": "Gln", "G": "Gly", "H": "His", "I": "Ile", "L": "Leu", "K": "Lys",
    "M": "Met", "F": "Phe", "P": "Pro", "S": "Ser", "T": "Thr", "W": "Trp",
    "Y": "Tyr", "V": "Val", "*": "Stop",
}
RESIDUE_MASSES = {
    "A": 71.0788, "R": 156.1875, "N": 114.1038, "D": 115.0886, "C": 103.1388,
    "E": 129.1155, "Q": 128.1307, "G": 57.0519, "H": 137.1411, "I": 113.1594,
    "L": 113.1594, "K": 128.1741, "M": 131.1926, "F": 147.1766, "P": 97.1167,
    "S": 87.0782, "T": 101.1051, "W": 186.2132, "Y": 163.1760, "V": 99.1326,
}
WATER_MASS = 18.01524


def clean_dna(sequence: str) -> str:
    text = re.sub(r"\s+", "", str(sequence)).upper()
    if not text:
        raise ToolInputError("Provide a DNA sequence.")
    invalid = sorted(set(text) - set("ACGTNRYSWKMBDHV"))
    if invalid:
        raise ToolInputError(f"Invalid DNA character(s): {', '.join(invalid)}")
    return text


def clean_rna(sequence: str) -> str:
    text = re.sub(r"\s+", "", str(sequence)).upper().replace("T", "U")
    if not text:
        raise ToolInputError("Provide an RNA sequence.")
    invalid = sorted(set(text) - set("ACGUN"))
    if invalid:
        raise ToolInputError(f"Invalid RNA character(s): {', '.join(invalid)}")
    return text


def clean_protein(sequence: str, allow_stop: bool = True) -> str:
    text = re.sub(r"\s+", "", str(sequence)).upper()
    if not text:
        raise ToolInputError("Provide a protein sequence.")
    allowed = set(RESIDUE_MASSES) | ({"*"} if allow_stop else set())
    invalid = sorted(set(text) - allowed)
    if invalid:
        raise ToolInputError(f"Invalid amino-acid character(s): {', '.join(invalid)}")
    return text


def complement(sequence: str) -> str:
    return clean_dna(sequence).translate(_DNA_COMPLEMENT)


def reverse_complement(sequence: str) -> str:
    return complement(sequence)[::-1]


def gc_content(sequence: str) -> float:
    text = clean_dna(sequence)
    if not text:
        raise ToolInputError("The sequence is empty.")
    return (text.count("G") + text.count("C")) / len(text)


def translate_rna(rna: str, stop_at_stop: bool = True) -> tuple[str, Optional[str], int]:
    protein = []
    stop_codon = None
    complete = len(rna) // 3
    for index in range(complete):
        codon = rna[index * 3:index * 3 + 3]
        amino = CODON_TABLE.get(codon.replace("U", "T"))
        if amino is None:
            raise ToolInputError(f"Invalid codon: {codon}")
        if amino == "*":
            stop_codon = codon
            if stop_at_stop:
                break
            protein.append("*")
        else:
            protein.append(amino)
    return "".join(protein), stop_codon, complete


def protein_mass(protein: str) -> float:
    return sum(RESIDUE_MASSES[amino] for amino in protein if amino in RESIDUE_MASSES) + WATER_MASS


@register(
    "bio-dna-complement",
    domain=DOMAIN,
    level="core",
    category="sequence",
    name="DNA Complement",
    description="Computes the complement and reverse complement of a DNA sequence with GC content.",
    fields=[
        ToolField("sequence", "DNA sequence", "text", required=True, default="ATGCGTACGTAGCTAGCTAG", rows=4),
        ToolField("mode", "Output", "select", default="both", options=[{"value": "both", "label": "Complement and reverse complement"}, {"value": "reverse", "label": "Reverse complement only"}]),
    ],
)
def dna_complement(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    mode = choose(data.get("mode"), ["both", "reverse"], label="Output", default="both")
    comp = complement(sequence)
    reverse = comp[::-1]
    gc = (sequence.count("G") + sequence.count("C")) / len(sequence)
    if mode == "reverse":
        summary = f"Reverse complement ({len(sequence)} nt, GC {pct(gc)}): {reverse}"
        table = None
    else:
        summary = f"{len(sequence)} nt; GC {pct(gc)}. Complement and reverse complement computed."
        table = {"columns": ["Strand", "Sequence"], "rows": [["Template (5'→3')", sequence], ["Complement (3'→5')", comp], ["Reverse complement (5'→3')", reverse]]}
    return result(
        summary,
        formula="A↔T, G↔C; reverse complement reverses the complement",
        table=table,
        data={"length": len(sequence), "gc": gc, "complement": comp, "reverse_complement": reverse},
        assumptions=["Ambiguous IUPAC symbols are complemented according to standard pairing rules."],
    )


@register(
    "bio-transcription",
    domain=DOMAIN,
    level="core",
    category="sequence",
    name="Transcription",
    description="Converts a DNA coding strand or template strand into the corresponding mRNA.",
    fields=[
        ToolField("sequence", "DNA sequence", "text", required=True, default="ATGCGTACGTAGCTAGCTAG", rows=4),
        ToolField("strand", "Input strand", "select", default="coding", options=[{"value": "coding", "label": "Coding (sense) strand"}, {"value": "template", "label": "Template (antisense) strand"}]),
    ],
)
def transcription(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    strand = choose(data.get("strand"), ["coding", "template"], label="Strand", default="coding")
    if strand == "coding":
        mrna = sequence.replace("T", "U")
        note = "The coding strand has the same sequence as the mRNA except T is replaced by U."
    else:
        mrna = complement(sequence).replace("T", "U")
        note = "The mRNA is the complement of the template strand with U replacing T."
    return result(
        f"mRNA ({len(mrna)} nt): {mrna}",
        formula="Coding DNA: T → U; template DNA: complement then T → U",
        steps=[note],
        data={"mrna": mrna, "length": len(mrna), "gc": (mrna.count("G") + mrna.count("C")) / len(mrna)},
        assumptions=["Transcription starts at the first supplied base; promoters and introns are not modelled."],
    )


@register(
    "bio-translation",
    domain=DOMAIN,
    level="core",
    category="sequence",
    name="Translation",
    description="Translates an mRNA or coding DNA sequence in a chosen reading frame using the standard genetic code.",
    fields=[
        ToolField("sequence", "mRNA or coding DNA", "text", required=True, default="AUGGCUAAAGUUUAA", rows=4),
        ToolField("frame", "Reading frame", "number", default=1, min=1, max=3),
        ToolField("start", "Start codon", "select", default="first_aug", options=[{"value": "first_aug", "label": "Start at first AUG"}, {"value": "frame_start", "label": "Start at frame position"}]),
    ],
)
def translation(data: dict) -> dict:
    raw = re.sub(r"\s+", "", text_input(data, "sequence", required=True)).upper().replace("T", "U")
    if not raw:
        raise ToolInputError("Provide a sequence.")
    invalid = sorted(set(raw) - set("ACGUN"))
    if invalid:
        raise ToolInputError(f"Invalid nucleotide character(s): {', '.join(invalid)}")
    frame = integer(data, "frame", default=1, min_value=1, max_value=3)
    start_mode = choose(data.get("start"), ["first_aug", "frame_start"], label="Start", default="first_aug")
    offset = frame - 1
    if start_mode == "first_aug":
        position = raw.find("AUG", offset)
        if position == -1:
            raise ToolInputError("No AUG start codon was found in the selected frame.")
    else:
        position = offset
    coding = raw[position:]
    protein, stop_codon, complete = translate_rna(coding)
    mass = protein_mass(protein) if protein else 0.0
    return result(
        f"Protein ({len(protein)} aa): {protein or '—'}; stop codon {stop_codon or 'none'}.",
        formula="Read consecutive triplets from the start codon using the standard genetic code",
        table={"columns": ["Property", "Value"], "rows": [["Start position (nt)", position + 1], ["Complete codons", complete], ["Protein length (aa)", len(protein)], ["Stop codon", stop_codon or "none"], ["Estimated mass (Da)", fmt(mass, 2)]]},
        data={"protein": protein, "stop_codon": stop_codon, "length_aa": len(protein), "mass_da": mass, "start_position": position + 1},
        assumptions=["The standard nuclear genetic code is used; the first AUG is assumed to be the start codon in that mode."],
        warnings=["A trailing incomplete codon was ignored."] if len(coding) % 3 else [],
    )


@register(
    "bio-codon-lookup",
    domain=DOMAIN,
    level="core",
    category="sequence",
    name="Codon Lookup",
    description="Looks up the amino acid encoded by a codon or all codons for an amino acid.",
    fields=[
        ToolField("mode", "Mode", "select", default="codon", options=[{"value": "codon", "label": "Codon → amino acid"}, {"value": "amino", "label": "Amino acid → codons"}]),
        ToolField("query", "Codon or amino acid", "text", required=True, default="AUG", placeholder="e.g. AUG or M or Met"),
    ],
)
def codon_lookup(data: dict) -> dict:
    mode = choose(data.get("mode"), ["codon", "amino"], label="Mode", default="codon")
    query = text_input(data, "query", required=True).strip()
    if mode == "codon":
        codon = re.sub(r"\s+", "", query).upper().replace("U", "T")
        if len(codon) != 3 or any(base not in "ACGT" for base in codon):
            raise ToolInputError("Provide a three-letter codon using A, C, G, T, or U.")
        amino = CODON_TABLE[codon]
        return result(
            f"{codon.replace('T', 'U')} encodes {THREE_LETTER[amino]} ({amino}).",
            formula="Standard genetic code",
            data={"codon": codon.replace("T", "U"), "amino_acid": amino, "name": THREE_LETTER[amino], "is_stop": amino == "*"},
        )
    key = query.upper()
    if len(key) == 3:
        key = key[0]
    if key not in AMINO_ACIDS:
        raise ToolInputError("Provide a one-letter code (M) or three-letter name (Met).")
    codons = AMINO_ACIDS[key]
    return result(
        f"{THREE_LETTER[key]} ({key}) is encoded by {len(codons)} codon(s): {', '.join(codon.replace('T', 'U') for codon in codons)}.",
        formula="Standard genetic code",
        table={"columns": ["Codon (RNA)", "Amino acid"], "rows": [[codon.replace("T", "U"), THREE_LETTER[key]] for codon in codons]},
        data={"amino_acid": key, "codons": [codon.replace("T", "U") for codon in codons]},
    )


@register(
    "bio-protein-mass",
    domain=DOMAIN,
    level="core",
    category="sequence",
    name="Protein Molecular Mass",
    description="Estimates protein mass from a sequence using average residue masses plus water.",
    fields=[ToolField("sequence", "Protein sequence (one-letter codes)", "text", required=True, default="MKWVTFISLLFLFSSAYSRGVFRR", rows=4)],
)
def protein_mass_tool(data: dict) -> dict:
    protein = clean_protein(text_input(data, "sequence", required=True), allow_stop=False)
    mass = protein_mass(protein)
    composition = Counter(protein)
    rows = [[THREE_LETTER[amino], amino, count, fmt(RESIDUE_MASSES[amino], 4), fmt(RESIDUE_MASSES[amino] * count, 4)] for amino, count in sorted(composition.items())]
    return result(
        f"{len(protein)} residues; estimated average mass = {fmt(mass, 4)} Da ({fmt(mass / 1000, 6)} kDa).",
        formula="M = Σ residue masses + H₂O (18.01524 Da)",
        table={"columns": ["Residue", "Code", "Count", "Mass each (Da)", "Contribution (Da)"], "rows": rows},
        data={"length": len(protein), "mass_da": mass, "mass_kda": mass / 1000},
        assumptions=["Average residue masses are used; post-translational modifications and isotopic effects are ignored."],
    )


@register(
    "bio-primer-analysis",
    domain=DOMAIN,
    level="core",
    category="molecular-biology",
    name="PCR Primer Analysis",
    description="Computes primer length, GC content, Wallace Tm, salt-adjusted Tm, and reverse complement.",
    fields=[
        ToolField("primer", "Primer sequence (5'→3')", "text", required=True, default="ATGCGTACGTAGCTAGCTAG"),
        ToolField("sodium", "Na⁺ concentration (mM)", "number", default=50, min=0),
    ],
)
def primer_analysis(data: dict) -> dict:
    primer = clean_dna(text_input(data, "primer", required=True))
    sodium = number(data, "sodium", default=50, min_value=0)
    length = len(primer)
    gc = (primer.count("G") + primer.count("C")) / length
    at = 1 - gc
    wallace = 2 * (primer.count("A") + primer.count("T")) + 4 * (primer.count("G") + primer.count("C"))
    salt_tm = 64.9 + 41 * (primer.count("G") + primer.count("C") - 16.4) / length
    if sodium > 0:
        salt_tm = 81.5 + 16.6 * math.log10(sodium / 1000) + 0.41 * gc * 100 - 675 / length
    else:
        salt_tm = float("nan")
    return result(
        f"{length} nt, GC {pct(gc)}; Wallace Tm {fmt(wallace, 2)} °C; salt-adjusted Tm {fmt(salt_tm, 2)} °C.",
        formula="Wallace: Tm = 2(A+T) + 4(G+C); salt-adjusted: Tm = 81.5 + 16.6 log₁₀[Na⁺] + 0.41(%GC) − 675/N",
        table={"columns": ["Property", "Value"], "rows": [["Length (nt)", length], ["GC content", pct(gc)], ["Wallace Tm (°C)", fmt(wallace, 2)], ["Salt-adjusted Tm (°C)", fmt(salt_tm, 2)], ["Reverse complement", reverse_complement(primer)]]},
        data={"length": length, "gc": gc, "wallace_tm": wallace, "salt_tm": salt_tm, "reverse_complement": reverse_complement(primer)},
        assumptions=["Primer concentration is not included; Tm formulas are estimates for short primers."],
    )


@register(
    "bio-hardy-weinberg",
    domain=DOMAIN,
    level="core",
    category="population-genetics",
    name="Hardy–Weinberg Equilibrium",
    description="Computes allele and genotype frequencies and tests observed counts for Hardy–Weinberg equilibrium.",
    fields=[
        ToolField("mode", "Input mode", "select", default="allele", options=[{"value": "allele", "label": "Allele frequency"}, {"value": "counts", "label": "Observed genotype counts"}]),
        ToolField("p", "Dominant allele frequency p", "number", default=0.6, min=0, max=1),
        ToolField("aa_count", "Homozygous dominant count", "number", default=40, min=0),
        ToolField("ab_count", "Heterozygote count", "number", default=40, min=0),
        ToolField("bb_count", "Homozygous recessive count", "number", default=20, min=0),
    ],
)
def hardy_weinberg(data: dict) -> dict:
    mode = choose(data.get("mode"), ["allele", "counts"], label="Mode", default="allele")
    if mode == "allele":
        p = number(data, "p", default=0.6, min_value=0, max_value=1)
        q = 1 - p
        return result(
            f"p = {fmt(p, 6)}, q = {fmt(q, 6)}; AA = {fmt(p * p, 6)}, Aa = {fmt(2 * p * q, 6)}, aa = {fmt(q * q, 6)}.",
            formula="p + q = 1; p² + 2pq + q² = 1",
            table={"columns": ["Genotype", "Frequency"], "rows": [["AA", fmt(p * p, 6)], ["Aa", fmt(2 * p * q, 6)], ["aa", fmt(q * q, 6)]]},
            data={"p": p, "q": q, "AA": p * p, "Aa": 2 * p * q, "aa": q * q},
            assumptions=["Random mating, no selection, mutation, migration, or genetic drift."],
        )
    aa_count = integer(data, "aa_count", default=40, min_value=0)
    ab_count = integer(data, "ab_count", default=40, min_value=0)
    bb_count = integer(data, "bb_count", default=20, min_value=0)
    total = aa_count + ab_count + bb_count
    require(total > 0, "At least one genotype count is required.")
    p = (2 * aa_count + ab_count) / (2 * total)
    q = 1 - p
    expected = [p * p * total, 2 * p * q * total, q * q * total]
    observed = [aa_count, ab_count, bb_count]
    chi_square = sum((obs - exp) ** 2 / exp for obs, exp in zip(observed, expected) if exp > 0)
    p_value = float(stats.chi2.sf(chi_square, 1))
    return result(
        f"p = {fmt(p, 6)}, q = {fmt(q, 6)}; χ² = {fmt(chi_square, 4)}, p = {fmt(p_value, 6)}.",
        formula="p = (2N_AA + N_Aa)/(2N); χ² = Σ(O−E)²/E, df = 1",
        table={"columns": ["Genotype", "Observed", "Expected"], "rows": [["AA", aa_count, fmt(expected[0], 4)], ["Aa", ab_count, fmt(expected[1], 4)], ["aa", bb_count, fmt(expected[2], 4)]]},
        data={"p": p, "q": q, "chi_square": chi_square, "p_value": p_value, "equilibrium": p_value > 0.05},
        assumptions=["Random mating, no selection, mutation, migration, or drift; the chi-square approximation is used."],
    )


def _parse_genotype(genotype: str, loci: int) -> list[tuple[str, str, str]]:
    letters = re.findall(r"[A-Za-z]", genotype)
    if len(letters) != loci * 2:
        raise ToolInputError(f"Provide {loci} locus/loci, for example {'Aa' if loci == 1 else 'AaBb'}.")
    parsed: list[tuple[str, str, str]] = []
    for index in range(loci):
        first, second = letters[index * 2], letters[index * 2 + 1]
        if first.lower() != second.lower():
            raise ToolInputError("Each locus must use the same letter, for example Aa.")
        parsed.append((first.upper(), first, second))
    return parsed


@register(
    "bio-punnett",
    domain=DOMAIN,
    level="core",
    category="genetics",
    name="Punnett Square",
    description="Computes genotype and phenotype ratios for a monohybrid or dihybrid cross with complete dominance.",
    fields=[
        ToolField("mode", "Cross type", "select", default="monohybrid", options=[{"value": "monohybrid", "label": "Monohybrid (one locus)"}, {"value": "dihybrid", "label": "Dihybrid (two loci)"}]),
        ToolField("parent1", "Parent 1 genotype", "text", required=True, default="Aa"),
        ToolField("parent2", "Parent 2 genotype", "text", required=True, default="Aa"),
    ],
)
def punnett(data: dict) -> dict:
    mode = choose(data.get("mode"), ["monohybrid", "dihybrid"], label="Cross type", default="monohybrid")
    loci = 1 if mode == "monohybrid" else 2
    first = _parse_genotype(text_input(data, "parent1", required=True), loci)
    second = _parse_genotype(text_input(data, "parent2", required=True), loci)
    gametes1 = [""]
    gametes2 = [""]
    for _, allele1, allele2 in first:
        gametes1 = [prefix + allele for prefix in gametes1 for allele in (allele1, allele2)]
    for _, allele1, allele2 in second:
        gametes2 = [prefix + allele for prefix in gametes2 for allele in (allele1, allele2)]
    genotypes: Counter[str] = Counter()
    phenotypes: Counter[str] = Counter()
    for gamete1 in gametes1:
        for gamete2 in gametes2:
            pairs = []
            phenotype = []
            for index in range(loci):
                pair = gamete1[index] + gamete2[index]
                ordered = "".join(sorted(pair, key=lambda char: (char.lower(), char.islower())))
                pairs.append(ordered)
                phenotype.append(f"{ordered[0].upper()}_" if ordered[0].isupper() or ordered[1].isupper() else f"{ordered[0].lower()}{ordered[1].lower()}")
            genotypes["".join(pairs)] += 1
            phenotypes[" / ".join(phenotype)] += 1
    total = len(gametes1) * len(gametes2)
    genotype_rows = [[genotype, count, f"{count}/{total}"] for genotype, count in sorted(genotypes.items(), key=lambda item: (-item[1], item[0]))]
    phenotype_rows = [[phenotype, count, f"{count}/{total}"] for phenotype, count in sorted(phenotypes.items(), key=lambda item: (-item[1], item[0]))]
    return result(
        f"{total} equally likely offspring; genotype ratio " + " : ".join(str(count) for _, count, _ in genotype_rows) + ".",
        formula="Combine gametes from each parent; phenotype uses complete dominance at every locus.",
        table={"columns": ["Genotype", "Count", "Fraction"], "rows": genotype_rows + [["— phenotype —", "", ""]] + phenotype_rows},
        data={"genotype_counts": dict(genotypes), "phenotype_counts": dict(phenotypes), "total": total},
        assumptions=["Independent assortment, complete dominance, no linkage, and no lethal genotypes."],
    )


@register(
    "bio-chi-square-genetics",
    domain=DOMAIN,
    level="core",
    category="genetics",
    name="Chi-Square Genetics",
    description="Tests observed phenotype counts against an expected Mendelian ratio.",
    fields=[
        ToolField("observed", "Observed counts", "text", required=True, default="315, 108, 101, 32"),
        ToolField("expected_ratio", "Expected ratio", "text", required=True, default="9, 3, 3, 1"),
    ],
)
def chi_square_genetics(data: dict) -> dict:
    observed = numbers_input(data, "observed", min_items=2, max_items=50)
    ratio = numbers_input(data, "expected_ratio", min_items=2, max_items=50)
    if len(observed) != len(ratio):
        raise ToolInputError("Observed counts and expected ratios must have the same length.")
    require(all(value >= 0 for value in observed), "Observed counts cannot be negative.")
    require(all(value > 0 for value in ratio), "Expected ratios must be positive.")
    total = sum(observed)
    ratio_total = sum(ratio)
    expected = [total * value / ratio_total for value in ratio]
    chi_square = sum((obs - exp) ** 2 / exp for obs, exp in zip(observed, expected))
    degrees = len(observed) - 1
    p_value = float(stats.chi2.sf(chi_square, degrees))
    rows = [[index + 1, fmt(obs, 4), fmt(exp, 4), fmt(obs - exp, 4), fmt((obs - exp) ** 2 / exp, 4)] for index, (obs, exp) in enumerate(zip(observed, expected))]
    return result(
        f"χ² = {fmt(chi_square, 4)} with {degrees} df; p = {fmt(p_value, 6)}; {'consistent' if p_value > 0.05 else 'not consistent'} with the expected ratio at α = 0.05.",
        formula="Eᵢ = total × ratioᵢ/Σratio; χ² = Σ(Oᵢ−Eᵢ)²/Eᵢ",
        table={"columns": ["Class", "Observed", "Expected", "O−E", "Contribution"], "rows": rows},
        data={"chi_square": chi_square, "df": degrees, "p_value": p_value, "total": total},
        assumptions=["Observations are independent and expected counts are large enough for the chi-square approximation."],
    )


@register(
    "bio-population-growth",
    domain=DOMAIN,
    level="core",
    category="ecology",
    name="Population Growth",
    description="Projects population size under exponential or logistic growth and reports doubling time.",
    fields=[
        ToolField("model", "Model", "select", default="logistic", options=[{"value": "exponential", "label": "Exponential"}, {"value": "logistic", "label": "Logistic"}]),
        ToolField("initial", "Initial population N₀", "number", required=True, default=100, min=0),
        ToolField("rate", "Intrinsic growth rate r (per unit time)", "number", required=True, default=0.3),
        ToolField("time", "Time", "number", required=True, default=10, min=0),
        ToolField("carrying", "Carrying capacity K", "number", default=1000, min=1e-9),
    ],
)
def population_growth(data: dict) -> dict:
    model = choose(data.get("model"), ["exponential", "logistic"], label="Model", default="logistic")
    initial = number(data, "initial", required=True, min_value=0)
    rate = number(data, "rate", required=True)
    time = number(data, "time", required=True, min_value=0)
    if model == "exponential":
        population = initial * math.exp(rate * time)
        doubling = math.log(2) / rate if rate > 0 else float("inf")
        formula = "N(t) = N₀e^(rt); t_double = ln2/r"
    else:
        carrying = number(data, "carrying", default=1000, min_value=1e-9)
        require(initial > 0, "Logistic growth requires a positive initial population.")
        population = carrying / (1 + ((carrying - initial) / initial) * math.exp(-rate * time))
        doubling = math.log(2) / rate if rate > 0 else float("inf")
        formula = "N(t) = K/(1 + ((K−N₀)/N₀)e^(−rt))"
    return result(
        f"N({fmt(time, 4)}) = {fmt(population, 6)}; doubling time {fmt(doubling, 6)} time units.",
        formula=formula,
        table={"columns": ["Quantity", "Value"], "rows": [["N₀", fmt(initial, 6)], ["r", fmt(rate, 6)], ["t", fmt(time, 6)], ["N(t)", fmt(population, 6)], ["Doubling time", fmt(doubling, 6)]]},
        data={"population": population, "doubling_time": doubling, "model": model},
        assumptions=["r and K are constant; the logistic model assumes no Allee effect, migration, or age structure."],
    )


@register(
    "bio-mark-recapture",
    domain=DOMAIN,
    level="core",
    category="ecology",
    name="Mark–Recapture",
    description="Estimates population size with the Lincoln–Petersen and Chapman estimators and a confidence interval.",
    fields=[
        ToolField("marked", "Marked in first sample M", "number", required=True, default=100, min=1),
        ToolField("captured", "Captured in second sample C", "number", required=True, default=100, min=1),
        ToolField("recaptured", "Marked recaptured R", "number", required=True, default=10, min=1),
    ],
)
def mark_recapture(data: dict) -> dict:
    marked = number(data, "marked", required=True, min_value=1)
    captured = number(data, "captured", required=True, min_value=1)
    recaptured = number(data, "recaptured", required=True, min_value=1)
    require(recaptured <= marked and recaptured <= captured, "Recaptured cannot exceed either sample size.")
    lincoln = marked * captured / recaptured
    chapman = (marked + 1) * (captured + 1) / (recaptured + 1) - 1
    variance = (marked + 1) * (captured + 1) * (marked - recaptured) * (captured - recaptured) / ((recaptured + 1) ** 2 * (recaptured + 2))
    standard_error = math.sqrt(max(0.0, variance))
    lower = max(0.0, chapman - 1.96 * standard_error)
    upper = chapman + 1.96 * standard_error
    return result(
        f"Lincoln–Petersen N ≈ {fmt(lincoln, 2)}; Chapman N ≈ {fmt(chapman, 2)} (95% CI {fmt(lower, 2)}–{fmt(upper, 2)}).",
        formula="N_LP = MC/R; N_Chapman = (M+1)(C+1)/(R+1) − 1",
        table={"columns": ["Quantity", "Value"], "rows": [["M", fmt(marked, 0)], ["C", fmt(captured, 0)], ["R", fmt(recaptured, 0)], ["Lincoln–Petersen", fmt(lincoln, 2)], ["Chapman", fmt(chapman, 2)], ["SE", fmt(standard_error, 2)], ["95% CI", f"{fmt(lower, 2)}–{fmt(upper, 2)}"]]},
        data={"lincoln_petersen": lincoln, "chapman": chapman, "standard_error": standard_error, "ci_low": lower, "ci_high": upper},
        assumptions=["The population is closed, marks are not lost, marked and unmarked animals are equally catchable, and the second sample is random."],
    )


@register(
    "bio-biodiversity",
    domain=DOMAIN,
    level="core",
    category="ecology",
    name="Biodiversity Indices",
    description="Computes Shannon diversity, Simpson diversity, richness, and evenness from species counts.",
    fields=[
        ToolField("counts", "Species abundances", "text", required=True, default="10, 8, 5, 3, 2", rows=3),
        ToolField("simpson", "Simpson form", "select", default="1-d", options=[{"value": "1-d", "label": "1 − D (diversity)"}, {"value": "d", "label": "D (dominance)"}]),
    ],
)
def biodiversity(data: dict) -> dict:
    counts = numbers_input(data, "counts", min_items=1, max_items=10000)
    require(all(value > 0 for value in counts), "Species abundances must be positive.")
    total = sum(counts)
    proportions = [value / total for value in counts]
    shannon = -sum(p * math.log(p) for p in proportions)
    simpson_d = sum(p * p for p in proportions)
    simpson = simpson_d if choose(data.get("simpson"), ["1-d", "d"], label="Simpson form", default="1-d") == "d" else 1 - simpson_d
    richness = len(counts)
    evenness = shannon / math.log(richness) if richness > 1 else 1.0
    return result(
        f"Richness S = {richness}; Shannon H = {fmt(shannon, 6)}; Simpson = {fmt(simpson, 6)}; evenness = {fmt(evenness, 6)}.",
        formula="H = −Σpᵢln pᵢ; D = Σpᵢ²; J = H/lnS",
        table={"columns": ["Species", "Abundance", "Proportion"], "rows": [[index + 1, fmt(value, 0), fmt(proportion, 6)] for index, (value, proportion) in enumerate(zip(counts, proportions))]},
        data={"richness": richness, "shannon": shannon, "simpson": simpson, "evenness": evenness, "total": total},
        assumptions=["All individuals are sampled from a single community and species are identified without error."],
    )


@register(
    "bio-michaelis-menten",
    domain=DOMAIN,
    level="core",
    category="enzymology",
    name="Michaelis–Menten Kinetics",
    description="Computes enzyme velocity or fits Vmax and Km from substrate–velocity data by Lineweaver–Burk regression.",
    fields=[
        ToolField("mode", "Mode", "select", default="velocity", options=[{"value": "velocity", "label": "Velocity at [S]"}, {"value": "fit", "label": "Fit Vmax and Km"}]),
        ToolField("vmax", "Vmax (µmol/min)", "number", default=10, min=0),
        ToolField("km", "Km (mM)", "number", default=2, min=0),
        ToolField("substrate", "Substrate [S] (mM)", "number", default=5, min=0),
        ToolField("data", "Substrate:velocity pairs", "text", default="1:2.0, 2:3.3, 4:5.0, 8:6.7", rows=3),
    ],
)
def michaelis_menten(data: dict) -> dict:
    mode = choose(data.get("mode"), ["velocity", "fit"], label="Mode", default="velocity")
    if mode == "velocity":
        vmax = number(data, "vmax", default=10, min_value=0)
        km = number(data, "km", default=2, min_value=0)
        substrate = number(data, "substrate", default=5, min_value=0)
        velocity = vmax * substrate / (km + substrate) if km + substrate > 0 else 0.0
        return result(
            f"v = {fmt(velocity, 6)} µmol/min at [S] = {fmt(substrate, 4)} mM ({pct(velocity / vmax if vmax else 0)} of Vmax).",
            formula="v = Vmax[S]/(Km + [S])",
            data={"velocity": velocity, "fraction_vmax": velocity / vmax if vmax else 0, "vmax": vmax, "km": km},
        )
    pairs: list[tuple[float, float]] = []
    for chunk in re.split(r"[,;]+", text_input(data, "data", default="1:2.0, 2:3.3, 4:5.0, 8:6.7")):
        if not chunk.strip():
            continue
        if ":" not in chunk:
            raise ToolInputError("Write substrate:velocity pairs, for example 1:2.0,2:3.3.")
        substrate_text, velocity_text = chunk.split(":", 1)
        try:
            substrate_value = float(substrate_text)
            velocity_value = float(velocity_text)
        except ValueError as exc:
            raise ToolInputError("Substrate and velocity values must be numeric.") from exc
        if substrate_value <= 0 or velocity_value <= 0:
            raise ToolInputError("Substrate and velocity values must be positive.")
        pairs.append((substrate_value, velocity_value))
    if len(pairs) < 2:
        raise ToolInputError("Provide at least two substrate:velocity pairs.")
    x = np.array([1 / substrate for substrate, _ in pairs])
    y = np.array([1 / velocity for _, velocity in pairs])
    slope, intercept = np.polyfit(x, y, 1)
    require(intercept > 0, "The fit did not produce a positive Vmax.")
    vmax = 1 / intercept
    km = slope * vmax
    predicted = np.array([slope * value + intercept for value in x])
    ss_res = float(np.sum((y - predicted) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = 1 - ss_res / ss_tot if ss_tot > 0 else 1.0
    return result(
        f"Vmax = {fmt(vmax, 6)} µmol/min, Km = {fmt(km, 6)} mM (Lineweaver–Burk R² = {fmt(r_squared, 6)}).",
        formula="1/v = (Km/Vmax)(1/[S]) + 1/Vmax; Vmax = 1/intercept; Km = slope·Vmax",
        table={"columns": ["[S]", "v", "1/[S]", "1/v"], "rows": [[fmt(substrate, 6), fmt(velocity, 6), fmt(1 / substrate, 6), fmt(1 / velocity, 6)] for substrate, velocity in pairs]},
        data={"vmax": vmax, "km": km, "r_squared": r_squared, "points": len(pairs)},
        assumptions=["The enzyme follows Michaelis–Menten kinetics and the Lineweaver–Burk transform weights the data points unevenly."],
    )


@register(
    "bio-cardiac-output",
    domain=DOMAIN,
    level="core",
    category="physiology",
    name="Cardiac Output",
    description="Computes cardiac output and cardiac index from heart rate, stroke volume, and body surface area.",
    fields=[
        ToolField("heart_rate", "Heart rate (beats/min)", "number", required=True, default=70, min=1),
        ToolField("stroke_volume", "Stroke volume (mL/beat)", "number", required=True, default=70, min=0),
        ToolField("bsa", "Body surface area (m², optional)", "number", default=1.8, min=1e-9),
    ],
)
def cardiac_output(data: dict) -> dict:
    heart_rate = number(data, "heart_rate", required=True, min_value=1)
    stroke_volume = number(data, "stroke_volume", required=True, min_value=0)
    bsa = number(data, "bsa", default=1.8, min_value=1e-9)
    output = heart_rate * stroke_volume / 1000
    index = output / bsa
    return result(
        f"Cardiac output = {fmt(output, 4)} L/min; cardiac index = {fmt(index, 4)} L/min/m².",
        formula="CO = HR × SV; CI = CO/BSA",
        data={"cardiac_output": output, "cardiac_index": index, "heart_rate": heart_rate, "stroke_volume": stroke_volume},
        assumptions=["Stroke volume is constant over the measured period and BSA is supplied or estimated for an average adult."],
    )


@register(
    "bio-lung-function",
    domain=DOMAIN,
    level="core",
    category="physiology",
    name="Lung Function",
    description="Computes the FEV1/FVC ratio, percent predicted FVC, and a simplified spirometry interpretation.",
    fields=[
        ToolField("fev1", "FEV₁ (mL)", "number", required=True, default=3000, min=0),
        ToolField("fvc", "FVC (mL)", "number", required=True, default=4000, min=1e-9),
        ToolField("predicted_fvc", "Predicted FVC (mL)", "number", default=4000, min=1e-9),
    ],
)
def lung_function(data: dict) -> dict:
    fev1 = number(data, "fev1", required=True, min_value=0)
    fvc = number(data, "fvc", required=True, min_value=1e-9)
    predicted = number(data, "predicted_fvc", default=4000, min_value=1e-9)
    ratio = fev1 / fvc
    predicted_percent = fvc / predicted
    if ratio < 0.70 and predicted_percent >= 0.80:
        interpretation = "obstructive pattern"
    elif ratio < 0.70 and predicted_percent < 0.80:
        interpretation = "mixed pattern"
    elif ratio >= 0.70 and predicted_percent < 0.80:
        interpretation = "restrictive pattern"
    else:
        interpretation = "normal ratio and FVC"
    return result(
        f"FEV₁/FVC = {fmt(ratio, 4)} ({pct(ratio)}); FVC {pct(predicted_percent)} predicted; {interpretation}.",
        formula="FEV₁/FVC = FEV₁ ÷ FVC; % predicted = measured/predicted × 100",
        table={"columns": ["Measure", "Value"], "rows": [["FEV₁ (mL)", fmt(fev1, 0)], ["FVC (mL)", fmt(fvc, 0)], ["FEV₁/FVC", fmt(ratio, 4)], ["FVC % predicted", pct(predicted_percent)], ["Interpretation", interpretation]]},
        data={"ratio": ratio, "predicted_percent": predicted_percent, "interpretation": interpretation},
        assumptions=["Simplified interpretation using a fixed 0.70 ratio threshold; full spirometry requires bronchodilator response and reference equations."],
        warnings=["This is an educational calculation, not a diagnosis."],
    )


@register(
    "bio-bmi",
    domain=DOMAIN,
    level="core",
    category="physiology",
    name="BMI & Body Surface Area",
    description="Computes body mass index, WHO category, and Mosteller body surface area.",
    fields=[
        ToolField("weight", "Weight (kg)", "number", required=True, default=70, min=1e-9),
        ToolField("height", "Height (cm)", "number", required=True, default=175, min=1e-9),
    ],
)
def bmi(data: dict) -> dict:
    weight = number(data, "weight", required=True, min_value=1e-9)
    height_cm = number(data, "height", required=True, min_value=1e-9)
    height_m = height_cm / 100
    value = weight / height_m ** 2
    if value < 18.5:
        category = "underweight"
    elif value < 25:
        category = "normal weight"
    elif value < 30:
        category = "overweight"
    elif value < 35:
        category = "obesity class I"
    elif value < 40:
        category = "obesity class II"
    else:
        category = "obesity class III"
    bsa = math.sqrt(height_cm * weight / 3600)
    return result(
        f"BMI = {fmt(value, 4)} kg/m² ({category}); BSA = {fmt(bsa, 4)} m².",
        formula="BMI = m/h²; BSA (Mosteller) = √(height·weight/3600)",
        data={"bmi": value, "category": category, "bsa": bsa},
        assumptions=["BMI is a screening measure and does not distinguish muscle from fat mass."],
    )


@register(
    "bio-creatinine-clearance",
    domain=DOMAIN,
    level="core",
    category="physiology",
    name="Creatinine Clearance",
    description="Estimates creatinine clearance with the Cockcroft–Gault equation.",
    fields=[
        ToolField("age", "Age (years)", "number", required=True, default=50, min=18, max=120),
        ToolField("weight", "Weight (kg)", "number", required=True, default=70, min=1e-9),
        ToolField("creatinine", "Serum creatinine (mg/dL)", "number", required=True, default=1.0, min=1e-9),
        ToolField("sex", "Sex", "select", default="male", options=[{"value": "male", "label": "Male"}, {"value": "female", "label": "Female"}]),
    ],
)
def creatinine_clearance(data: dict) -> dict:
    age = number(data, "age", required=True, min_value=18, max_value=120)
    weight = number(data, "weight", required=True, min_value=1e-9)
    creatinine = number(data, "creatinine", required=True, min_value=1e-9)
    sex = choose(data.get("sex"), ["male", "female"], label="Sex", default="male")
    clearance = (140 - age) * weight / (72 * creatinine)
    if sex == "female":
        clearance *= 0.85
    return result(
        f"Estimated creatinine clearance = {fmt(clearance, 4)} mL/min.",
        formula="CrCl = ((140 − age) × weight)/(72 × SCr) × 0.85 if female",
        data={"clearance": clearance, "age": age, "weight": weight, "creatinine": creatinine, "sex": sex},
        assumptions=["Cockcroft–Gault estimates creatinine clearance, not measured GFR; it assumes stable renal function and actual body weight."],
        warnings=["Clinical interpretation requires current guidelines and patient-specific factors."],
    )


@register(
    "bio-serum-osmolarity",
    domain=DOMAIN,
    level="core",
    category="physiology",
    name="Serum Osmolarity",
    description="Estimates serum osmolarity from sodium, glucose, and blood urea nitrogen.",
    fields=[
        ToolField("sodium", "Sodium (mmol/L)", "number", required=True, default=140, min=0),
        ToolField("glucose", "Glucose (mg/dL)", "number", required=True, default=90, min=0),
        ToolField("bun", "BUN (mg/dL)", "number", required=True, default=14, min=0),
    ],
)
def serum_osmolarity(data: dict) -> dict:
    sodium = number(data, "sodium", required=True, min_value=0)
    glucose = number(data, "glucose", required=True, min_value=0)
    bun = number(data, "bun", required=True, min_value=0)
    osmolarity = 2 * sodium + glucose / 18 + bun / 2.8
    return result(
        f"Estimated serum osmolarity = {fmt(osmolarity, 4)} mOsm/L.",
        formula="Osm ≈ 2[Na⁺] + [glucose]/18 + [BUN]/2.8",
        data={"osmolarity": osmolarity, "sodium": sodium, "glucose": glucose, "bun": bun},
        assumptions=["All concentrations are in the stated units and the patient is not in a special osmotic state such as alcohol or mannitol excess."],
        warnings=["This is an estimate; measured osmolality is preferred when accurate values are required."],
    )


@register(
    "bio-iv-infusion",
    domain=DOMAIN,
    level="core",
    category="pharmacology",
    name="IV Infusion Rate",
    description="Converts a weight-based dose and drug concentration into an infusion rate.",
    fields=[
        ToolField("dose", "Dose (mg/kg/h)", "number", required=True, default=5, min=0),
        ToolField("weight", "Weight (kg)", "number", required=True, default=70, min=1e-9),
        ToolField("concentration", "Drug concentration (mg/mL)", "number", required=True, default=2, min=1e-9),
        ToolField("drop_factor", "Drop factor (gtt/mL)", "number", default=20, min=1e-9),
    ],
)
def iv_infusion(data: dict) -> dict:
    dose = number(data, "dose", required=True, min_value=0)
    weight = number(data, "weight", required=True, min_value=1e-9)
    concentration = number(data, "concentration", required=True, min_value=1e-9)
    drop_factor = number(data, "drop_factor", default=20, min_value=1e-9)
    dose_per_hour = dose * weight
    rate_ml_h = dose_per_hour / concentration
    drops_min = rate_ml_h * drop_factor / 60
    return result(
        f"Dose {fmt(dose_per_hour, 4)} mg/h → {fmt(rate_ml_h, 4)} mL/h ({fmt(drops_min, 4)} drops/min).",
        formula="Rate (mL/h) = dose (mg/kg/h) × weight / concentration (mg/mL); drops/min = rate × drop factor / 60",
        data={"dose_per_hour": dose_per_hour, "rate_ml_h": rate_ml_h, "drops_min": drops_min},
        assumptions=["The infusion is continuous, the concentration is uniform, and the drop factor is accurate."],
        warnings=["Verify every dose against local protocols and a second clinician before administration."],
    )


@register(
    "bio-dna-concentration",
    domain=DOMAIN,
    level="core",
    category="molecular-biology",
    name="Nucleic Acid Quantification",
    description="Converts A260 absorbance into nucleic-acid concentration and total yield.",
    fields=[
        ToolField("a260", "A260 absorbance", "number", required=True, default=0.5, min=0),
        ToolField("type", "Nucleic acid", "select", default="dsdna", options=[
            {"value": "dsdna", "label": "Double-stranded DNA (50 ng/µL per A260)"},
            {"value": "ssdna", "label": "Single-stranded DNA (33)"},
            {"value": "rna", "label": "RNA (40)"},
        ]),
        ToolField("dilution", "Dilution factor", "number", default=1, min=1e-9),
        ToolField("volume", "Sample volume (µL)", "number", default=100, min=0),
    ],
)
def dna_concentration(data: dict) -> dict:
    a260 = number(data, "a260", required=True, min_value=0)
    nucleic_type = choose(data.get("type"), ["dsdna", "ssdna", "rna"], label="Nucleic acid", default="dsdna")
    dilution = number(data, "dilution", default=1, min_value=1e-9)
    volume = number(data, "volume", default=100, min_value=0)
    factor = {"dsdna": 50.0, "ssdna": 33.0, "rna": 40.0}[nucleic_type]
    concentration = a260 * factor * dilution
    yield_ug = concentration * volume / 1000
    return result(
        f"{fmt(concentration, 4)} ng/µL ({nucleic_type}); total yield {fmt(yield_ug, 6)} µg in {fmt(volume, 4)} µL.",
        formula="c (ng/µL) = A260 × conversion factor × dilution",
        table={"columns": ["Quantity", "Value"], "rows": [["A260", fmt(a260, 4)], ["Dilution", fmt(dilution, 4)], ["Conversion factor", fmt(factor, 0)], ["Concentration (ng/µL)", fmt(concentration, 4)], ["Total yield (µg)", fmt(yield_ug, 6)]]},
        data={"concentration": concentration, "yield_ug": yield_ug, "factor": factor, "type": nucleic_type},
        assumptions=["A260 is measured in a 1 cm path-length cuvette and the sample is free of protein, phenol, and other absorbing contaminants."],
        warnings=["Check A260/A280 and A260/A230 ratios before relying on the concentration."],
    )


def _global_align(first: str, second: str, match: float, mismatch: float, gap: float) -> tuple[float, str, str]:
    rows, cols = len(first), len(second)
    if rows > 300 or cols > 300:
        raise ToolInputError("Global alignment is limited to 300 bases per sequence.")
    scores = np.zeros((rows + 1, cols + 1))
    trace = np.zeros((rows + 1, cols + 1), dtype=int)
    for i in range(1, rows + 1):
        scores[i, 0] = scores[i - 1, 0] + gap
        trace[i, 0] = 1
    for j in range(1, cols + 1):
        scores[0, j] = scores[0, j - 1] + gap
        trace[0, j] = 2
    for i in range(1, rows + 1):
        for j in range(1, cols + 1):
            diagonal = scores[i - 1, j - 1] + (match if first[i - 1] == second[j - 1] else mismatch)
            up = scores[i - 1, j] + gap
            left = scores[i, j - 1] + gap
            best = max(diagonal, up, left)
            scores[i, j] = best
            trace[i, j] = 0 if best == diagonal else 1 if best == up else 2
    aligned_first: list[str] = []
    aligned_second: list[str] = []
    i, j = rows, cols
    while i > 0 or j > 0:
        direction = trace[i, j]
        if direction == 0:
            aligned_first.append(first[i - 1])
            aligned_second.append(second[j - 1])
            i -= 1
            j -= 1
        elif direction == 1:
            aligned_first.append(first[i - 1])
            aligned_second.append("-")
            i -= 1
        else:
            aligned_first.append("-")
            aligned_second.append(second[j - 1])
            j -= 1
    return float(scores[rows, cols]), "".join(reversed(aligned_first)), "".join(reversed(aligned_second))


@register(
    "bio-global-alignment",
    domain=DOMAIN,
    level="advanced",
    category="bioinformatics",
    name="Global Sequence Alignment",
    description="Aligns two nucleotide sequences end-to-end with Needleman–Wunsch dynamic programming.",
    fields=[
        ToolField("seq1", "First sequence", "text", required=True, default="GATTACA"),
        ToolField("seq2", "Second sequence", "text", required=True, default="GCATGCT"),
        ToolField("match", "Match score", "number", default=2),
        ToolField("mismatch", "Mismatch penalty", "number", default=-1),
        ToolField("gap", "Gap penalty", "number", default=-2),
    ],
)
def global_alignment(data: dict) -> dict:
    first = clean_dna(text_input(data, "seq1", required=True))
    second = clean_dna(text_input(data, "seq2", required=True))
    match = number(data, "match", default=2)
    mismatch = number(data, "mismatch", default=-1)
    gap = number(data, "gap", default=-2)
    score, aligned_first, aligned_second = _global_align(first, second, match, mismatch, gap)
    matches = sum(1 for a, b in zip(aligned_first, aligned_second) if a == b and a != "-")
    identity = matches / len(aligned_first) if aligned_first else 0.0
    return result(
        f"Global alignment score {fmt(score, 4)}; {matches}/{len(aligned_first)} columns identical ({pct(identity)}).",
        formula="Needleman–Wunsch dynamic programming with linear gap penalty",
        table={"columns": ["Sequence", "Aligned result"], "rows": [["Sequence 1", aligned_first], ["Sequence 2", aligned_second], ["Match line", "".join("|" if a == b and a != "-" else " " for a, b in zip(aligned_first, aligned_second))]]},
        data={"score": score, "aligned1": aligned_first, "aligned2": aligned_second, "identity": identity, "matches": matches},
        assumptions=["Linear gap penalty and no affine gap costs; the alignment is one optimal solution when ties exist."],
    )


@register(
    "bio-local-alignment",
    domain=DOMAIN,
    level="advanced",
    category="bioinformatics",
    name="Local Sequence Alignment",
    description="Finds the best local alignment between two nucleotide sequences with Smith–Waterman.",
    fields=[
        ToolField("seq1", "First sequence", "text", required=True, default="GGTTGACTA"),
        ToolField("seq2", "Second sequence", "text", required=True, default="TGTTACGG"),
        ToolField("match", "Match score", "number", default=3),
        ToolField("mismatch", "Mismatch penalty", "number", default=-3),
        ToolField("gap", "Gap penalty", "number", default=-2),
    ],
)
def local_alignment(data: dict) -> dict:
    first = clean_dna(text_input(data, "seq1", required=True))
    second = clean_dna(text_input(data, "seq2", required=True))
    match = number(data, "match", default=3)
    mismatch = number(data, "mismatch", default=-3)
    gap = number(data, "gap", default=-2)
    rows, cols = len(first), len(second)
    if rows > 300 or cols > 300:
        raise ToolInputError("Local alignment is limited to 300 bases per sequence.")
    scores = np.zeros((rows + 1, cols + 1))
    trace = np.zeros((rows + 1, cols + 1), dtype=int)
    best = 0.0
    best_i = best_j = 0
    for i in range(1, rows + 1):
        for j in range(1, cols + 1):
            diagonal = scores[i - 1, j - 1] + (match if first[i - 1] == second[j - 1] else mismatch)
            up = scores[i - 1, j] + gap
            left = scores[i, j - 1] + gap
            value = max(0.0, diagonal, up, left)
            scores[i, j] = value
            trace[i, j] = 0 if value == diagonal and value > 0 else 1 if value == up and value > 0 else 2 if value == left and value > 0 else 3
            if value > best:
                best = value
                best_i, best_j = i, j
    i, j = best_i, best_j
    aligned_first: list[str] = []
    aligned_second: list[str] = []
    while i > 0 and j > 0 and scores[i, j] > 0:
        direction = trace[i, j]
        if direction == 0:
            aligned_first.append(first[i - 1])
            aligned_second.append(second[j - 1])
            i -= 1
            j -= 1
        elif direction == 1:
            aligned_first.append(first[i - 1])
            aligned_second.append("-")
            i -= 1
        elif direction == 2:
            aligned_first.append("-")
            aligned_second.append(second[j - 1])
            j -= 1
        else:
            break
    aligned_first_text = "".join(reversed(aligned_first))
    aligned_second_text = "".join(reversed(aligned_second))
    return result(
        f"Best local alignment score {fmt(best, 4)} between positions {i + 1}–{best_i} and {j + 1}–{best_j}.",
        formula="Smith–Waterman dynamic programming; negative scores reset to zero",
        table={"columns": ["Sequence", "Local alignment"], "rows": [["Sequence 1", aligned_first_text], ["Sequence 2", aligned_second_text], ["Match line", "".join("|" if a == b and a != "-" else " " for a, b in zip(aligned_first_text, aligned_second_text))]]},
        data={"score": best, "aligned1": aligned_first_text, "aligned2": aligned_second_text, "start1": i + 1, "end1": best_i, "start2": j + 1, "end2": best_j},
        assumptions=["Linear gap penalty; one optimal local alignment is returned."],
    )


@register(
    "bio-orf-finder",
    domain=DOMAIN,
    level="advanced",
    category="sequence",
    name="Open Reading Frame Finder",
    description="Finds ATG-to-stop open reading frames in all six reading frames.",
    fields=[
        ToolField("sequence", "DNA sequence", "text", required=True, default="ATGAAACCCGGGTTTAAATGGCCCTAG", rows=4),
        ToolField("min_aa", "Minimum protein length (aa)", "number", default=5, min=1, max=10000),
        ToolField("both_strands", "Search both strands", "select", default="yes", options=[{"value": "yes", "label": "Yes"}, {"value": "no", "label": "Forward strand only"}]),
    ],
)
def orf_finder(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    min_aa = integer(data, "min_aa", default=5, min_value=1, max_value=10000)
    both = choose(data.get("both_strands"), ["yes", "no"], label="Both strands", default="yes") == "yes"
    strands = [("+", sequence)]
    if both:
        strands.append(("-", reverse_complement(sequence)))
    orfs: list[dict[str, Any]] = []
    for label, strand in strands:
        for frame in range(3):
            index = frame
            while index + 3 <= len(strand):
                codon = strand[index:index + 3]
                if codon == "ATG":
                    position = index
                    protein: list[str] = []
                    stop = None
                    while position + 3 <= len(strand):
                        current = strand[position:position + 3]
                        amino = CODON_TABLE[current]
                        if amino == "*":
                            stop = current
                            break
                        protein.append(amino)
                        position += 3
                    if stop and len(protein) >= min_aa:
                        start_coord = index + 1 if label == "+" else len(sequence) - index
                        end_coord = position + 3 if label == "+" else len(sequence) - (position + 3) + 1
                        orfs.append({"strand": label, "frame": frame + 1, "start": start_coord, "end": end_coord, "length_aa": len(protein), "protein": "".join(protein), "stop": stop})
                    index += 3
                else:
                    index += 3
    orfs.sort(key=lambda item: item["length_aa"], reverse=True)
    rows = [[item["strand"], item["frame"], item["start"], item["end"], item["length_aa"], item["protein"][:60] + ("…" if len(item["protein"]) > 60 else "")] for item in orfs[:50]]
    return result(
        f"{len(orfs)} ORF(s) with at least {min_aa} amino acids; longest {orfs[0]['length_aa'] if orfs else 0} aa.",
        formula="Scan each frame for ATG, translate until TAA/TAG/TGA, and keep ORFs above the length threshold",
        table={"columns": ["Strand", "Frame", "Start", "End", "aa", "Protein"], "rows": rows},
        data={"orfs": orfs[:50], "count": len(orfs)},
        assumptions=["The standard genetic code is used and the first ATG in each scanning window is treated as a start codon."],
    )


_RESTRICTION_ENZYMES = {
    "EcoRI": ("GAATTC", 1),
    "BamHI": ("GGATCC", 1),
    "HindIII": ("AAGCTT", 1),
    "XbaI": ("TCTAGA", 1),
    "XhoI": ("CTCGAG", 1),
    "PstI": ("CTGCAG", 5),
    "KpnI": ("GGTACC", 5),
    "SacI": ("GAGCTC", 5),
    "SmaI": ("CCCGGG", 3),
    "NotI": ("GCGGCCGC", 2),
}


@register(
    "bio-restriction-digest",
    domain=DOMAIN,
    level="advanced",
    category="molecular-biology",
    name="Restriction Digest",
    description="Finds restriction sites for common enzymes and computes fragment sizes after digestion.",
    fields=[
        ToolField("sequence", "DNA sequence", "text", required=True, default="GAATTCGGATCCAAGCTTTCTAGACTCGAG", rows=4),
        ToolField("enzymes", "Enzymes (comma-separated)", "text", required=True, default="EcoRI, BamHI, HindIII"),
    ],
)
def restriction_digest(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    raw_enzymes = text_input(data, "enzymes", required=True)
    names = [name.strip() for name in re.split(r"[,;]+", raw_enzymes) if name.strip()]
    if not names:
        raise ToolInputError("Name at least one restriction enzyme.")
    cuts: set[int] = set()
    sites: list[list[Any]] = []
    for name in names:
        key = next((enzyme for enzyme in _RESTRICTION_ENZYMES if enzyme.lower() == name.lower()), None)
        if not key:
            raise ToolInputError(f"Unsupported enzyme: {name}. Supported: {', '.join(_RESTRICTION_ENZYMES)}.")
        recognition, offset = _RESTRICTION_ENZYMES[key]
        reverse = reverse_complement(recognition)
        for start in range(len(sequence) - len(recognition) + 1):
            if sequence[start:start + len(recognition)] == recognition:
                cut = start + offset
                cuts.add(cut)
                sites.append([key, "+", start + 1, cut + 1])
            if sequence[start:start + len(recognition)] == reverse:
                cut = len(sequence) - (start + offset)
                cuts.add(cut)
                sites.append([key, "−", start + 1, cut + 1])
    boundaries = [0] + sorted(cut for cut in cuts if 0 < cut < len(sequence)) + [len(sequence)]
    fragments = [(boundaries[index + 1] - boundaries[index]) for index in range(len(boundaries) - 1)]
    sites.sort(key=lambda item: (item[3], item[0]))
    rows = [[site[0], site[1], site[2], site[3]] for site in sites]
    return result(
        f"{len(sites)} cut site(s); {len(fragments)} fragment(s): {', '.join(str(size) for size in fragments)} bp.",
        formula="Cut positions are offsets within each recognition site; fragments are distances between consecutive cuts.",
        table={"columns": ["Enzyme", "Strand", "Site start", "Cut position"], "rows": rows},
        data={"sites": sites, "fragments": fragments, "cuts": sorted(cuts)},
        assumptions=["The DNA is linear, unmethylated, and fully digested; star activity and overlapping sites are ignored."],
    )


@register(
    "bio-gc-window",
    domain=DOMAIN,
    level="advanced",
    category="sequence",
    name="Sliding-Window GC Content",
    description="Computes GC content in sliding windows along a DNA sequence.",
    fields=[
        ToolField("sequence", "DNA sequence", "text", required=True, default="ATGCGTACGTAGCTAGCTAGCTAGCTAGC", rows=4),
        ToolField("window", "Window size (nt)", "number", required=True, default=10, min=1, max=100000),
        ToolField("step", "Step size (nt)", "number", default=5, min=1, max=100000),
    ],
)
def gc_window(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    window = integer(data, "window", required=True, min_value=1, max_value=100000)
    step = integer(data, "step", default=5, min_value=1, max_value=100000)
    require(window <= len(sequence), "The window cannot be longer than the sequence.")
    values = []
    rows = []
    for start in range(0, len(sequence) - window + 1, step):
        segment = sequence[start:start + window]
        gc = (segment.count("G") + segment.count("C")) / len(segment)
        values.append(gc)
        if len(rows) < 200:
            rows.append([start + 1, start + window, fmt(gc, 6), pct(gc)])
    return result(
        f"{len(values)} window(s); mean GC {pct(float(np.mean(values)))}; min {pct(min(values))}; max {pct(max(values))}.",
        formula="GC% = (G + C)/window length",
        table={"columns": ["Start", "End", "GC fraction", "GC %"], "rows": rows},
        data={"gc_values": values, "mean": float(np.mean(values)), "min": min(values), "max": max(values)},
        assumptions=["Ambiguous bases count as non-GC; windows are non-overlapping only when step equals window."],
        warnings=["Only the first 200 windows are shown in the table."] if len(values) > 200 else [],
    )


@register(
    "bio-jukes-cantor",
    domain=DOMAIN,
    level="advanced",
    category="evolution",
    name="Jukes–Cantor Distance",
    description="Computes p-distance, transition/transversion counts, and Jukes–Cantor evolutionary distance.",
    fields=[
        ToolField("seq1", "Sequence 1", "text", required=True, default="ACGTACGTACGT"),
        ToolField("seq2", "Sequence 2", "text", required=True, default="ACGTTCGAACGT"),
    ],
)
def jukes_cantor(data: dict) -> dict:
    first = clean_dna(text_input(data, "seq1", required=True))
    second = clean_dna(text_input(data, "seq2", required=True))
    if len(first) != len(second):
        raise ToolInputError("The aligned sequences must have equal length.")
    differences = 0
    transitions = 0
    transversions = 0
    purines = {"A", "G"}
    for a, b in zip(first, second):
        if a == b:
            continue
        differences += 1
        if (a in purines) == (b in purines):
            transitions += 1
        else:
            transversions += 1
    p = differences / len(first) if first else 0.0
    if p >= 0.75:
        distance = float("inf")
        warning = ["The sequences are saturated; the Jukes–Cantor correction is undefined at p ≥ 0.75."]
    else:
        distance = -0.75 * math.log(1 - 4 * p / 3)
        warning = []
    return result(
        f"p-distance = {fmt(p, 6)}; Jukes–Cantor d = {fmt(distance, 6)}; {transitions} transition(s), {transversions} transversion(s).",
        formula="p = differences/L; d_JC = −(3/4)ln(1 − 4p/3)",
        table={"columns": ["Quantity", "Value"], "rows": [["Length", len(first)], ["Differences", differences], ["Transitions", transitions], ["Transversions", transversions], ["p-distance", fmt(p, 6)], ["JC distance", fmt(distance, 6)]]},
        data={"p_distance": p, "jc_distance": distance, "transitions": transitions, "transversions": transversions},
        assumptions=["Sites evolve independently under the Jukes–Cantor model with equal base frequencies and equal substitution rates."],
        warnings=warning,
    )


@register(
    "bio-linkage-disequilibrium",
    domain=DOMAIN,
    level="advanced",
    category="population-genetics",
    name="Linkage Disequilibrium",
    description="Computes D, D′, and r² from two-locus haplotype counts.",
    fields=[
        ToolField("ab", "Haplotype AB count", "number", required=True, default=40, min=0),
        ToolField("ab_lower", "Haplotype Ab count", "number", required=True, default=10, min=0),
        ToolField("a_lower_b", "Haplotype aB count", "number", required=True, default=10, min=0),
        ToolField("a_lower_b_lower", "Haplotype ab count", "number", required=True, default=40, min=0),
    ],
)
def linkage_disequilibrium(data: dict) -> dict:
    ab = number(data, "ab", required=True, min_value=0)
    ab_lower = number(data, "ab_lower", required=True, min_value=0)
    a_lower_b = number(data, "a_lower_b", required=True, min_value=0)
    a_lower_lower = number(data, "a_lower_b_lower", required=True, min_value=0)
    total = ab + ab_lower + a_lower_b + a_lower_lower
    require(total > 0, "At least one haplotype count is required.")
    f_ab = ab / total
    f_a = (ab + ab_lower) / total
    f_b = (ab + a_lower_b) / total
    q_a = 1 - f_a
    q_b = 1 - f_b
    disequilibrium = f_ab - f_a * f_b
    if disequilibrium >= 0:
        maximum = min(f_a * q_b, q_a * f_b)
    else:
        maximum = min(f_a * f_b, q_a * q_b)
    d_prime = disequilibrium / maximum if maximum > 0 else 0.0
    denominator = f_a * q_a * f_b * q_b
    r_squared = disequilibrium ** 2 / denominator if denominator > 0 else 0.0
    return result(
        f"D = {fmt(disequilibrium, 6)}, D′ = {fmt(d_prime, 6)}, r² = {fmt(r_squared, 6)}.",
        formula="D = f(AB) − f(A)f(B); D′ = D/D_max; r² = D²/(p_A q_A p_B q_B)",
        table={"columns": ["Haplotype", "Count", "Frequency"], "rows": [["AB", fmt(ab, 0), fmt(f_ab, 6)], ["Ab", fmt(ab_lower, 0), fmt(ab_lower / total, 6)], ["aB", fmt(a_lower_b, 0), fmt(a_lower_b / total, 6)], ["ab", fmt(a_lower_lower, 0), fmt(a_lower_lower / total, 6)]]},
        data={"D": disequilibrium, "D_prime": d_prime, "r_squared": r_squared, "p_A": f_a, "p_B": f_b, "total": total},
        assumptions=["Haplotype frequencies are estimated from the supplied counts and the two loci are biallelic."],
    )


@register(
    "bio-enzyme-inhibition",
    domain=DOMAIN,
    level="advanced",
    category="enzymology",
    name="Enzyme Inhibition",
    description="Computes apparent Km and Vmax and reaction velocity for competitive, noncompetitive, or uncompetitive inhibition.",
    fields=[
        ToolField("mode", "Inhibition type", "select", default="competitive", options=[
            {"value": "competitive", "label": "Competitive"},
            {"value": "noncompetitive", "label": "Noncompetitive"},
            {"value": "uncompetitive", "label": "Uncompetitive"},
        ]),
        ToolField("vmax", "Uninhibited Vmax (µmol/min)", "number", required=True, default=10, min=1e-12),
        ToolField("km", "Uninhibited Km (mM)", "number", required=True, default=2, min=1e-12),
        ToolField("inhibitor", "Inhibitor concentration [I] (mM)", "number", required=True, default=1, min=0),
        ToolField("ki", "Ki (mM)", "number", required=True, default=1, min=1e-12),
        ToolField("substrate", "Substrate [S] (mM)", "number", default=5, min=0),
    ],
)
def enzyme_inhibition(data: dict) -> dict:
    mode = choose(data.get("mode"), ["competitive", "noncompetitive", "uncompetitive"], label="Inhibition type", default="competitive")
    vmax = number(data, "vmax", required=True, min_value=1e-12)
    km = number(data, "km", required=True, min_value=1e-12)
    inhibitor = number(data, "inhibitor", required=True, min_value=0)
    ki = number(data, "ki", required=True, min_value=1e-12)
    substrate = number(data, "substrate", default=5, min_value=0)
    factor = 1 + inhibitor / ki
    if mode == "competitive":
        km_app = km * factor
        vmax_app = vmax
        formula = "Km_app = Km(1 + [I]/Ki); Vmax unchanged"
    elif mode == "noncompetitive":
        km_app = km
        vmax_app = vmax / factor
        formula = "Vmax_app = Vmax/(1 + [I]/Ki); Km unchanged"
    else:
        km_app = km / factor
        vmax_app = vmax / factor
        formula = "Km_app = Km/(1 + [I]/Ki); Vmax_app = Vmax/(1 + [I]/Ki)"
    velocity = vmax_app * substrate / (km_app + substrate) if km_app + substrate > 0 else 0.0
    return result(
        f"{mode.title()} inhibition: Km_app = {fmt(km_app, 6)} mM, Vmax_app = {fmt(vmax_app, 6)} µmol/min, v = {fmt(velocity, 6)} µmol/min.",
        formula=formula,
        table={"columns": ["Parameter", "Uninhibited", "Inhibited"], "rows": [["Km (mM)", fmt(km, 6), fmt(km_app, 6)], ["Vmax (µmol/min)", fmt(vmax, 6), fmt(vmax_app, 6)], ["v at [S] (µmol/min)", fmt(vmax * substrate / (km + substrate), 6), fmt(velocity, 6)]]},
        data={"km_app": km_app, "vmax_app": vmax_app, "velocity": velocity, "factor": factor},
        assumptions=["Single-substrate Michaelis–Menten kinetics with rapid equilibrium binding and no substrate inhibition."],
    )


@register(
    "bio-pharmacokinetics",
    domain=DOMAIN,
    level="advanced",
    category="pharmacology",
    name="One-Compartment Pharmacokinetics",
    description="Computes concentration, clearance, and exposure after an intravenous bolus dose.",
    fields=[
        ToolField("dose", "Dose (mg)", "number", required=True, default=500, min=1e-9),
        ToolField("volume", "Volume of distribution Vd (L)", "number", required=True, default=50, min=1e-9),
        ToolField("half_life", "Elimination half-life (h)", "number", required=True, default=6, min=1e-9),
        ToolField("time", "Time after dose (h)", "number", required=True, default=2, min=0),
        ToolField("bioavailability", "Bioavailability F", "number", default=1, min=0, max=1),
    ],
)
def pharmacokinetics(data: dict) -> dict:
    dose = number(data, "dose", required=True, min_value=1e-9)
    volume = number(data, "volume", required=True, min_value=1e-9)
    half_life = number(data, "half_life", required=True, min_value=1e-9)
    time = number(data, "time", required=True, min_value=0)
    bioavailability = number(data, "bioavailability", default=1, min_value=0, max_value=1)
    elimination = math.log(2) / half_life
    initial = dose * bioavailability / volume
    concentration = initial * math.exp(-elimination * time)
    clearance = elimination * volume
    auc = initial / elimination
    return result(
        f"C({fmt(time, 4)} h) = {fmt(concentration, 6)} mg/L; C₀ = {fmt(initial, 6)} mg/L; CL = {fmt(clearance, 6)} L/h; AUC = {fmt(auc, 6)} mg·h/L.",
        formula="C(t) = (F·Dose/Vd)e^(−kt); k = ln2/t½; CL = kVd; AUC = C₀/k",
        data={"concentration": concentration, "initial": initial, "clearance": clearance, "auc": auc, "elimination_rate": elimination},
        assumptions=["One-compartment model with first-order elimination, instantaneous IV bolus input, and constant Vd."],
    )


@register(
    "bio-codon-usage",
    domain=DOMAIN,
    level="advanced",
    category="bioinformatics",
    name="Codon Usage & RSCU",
    description="Counts codons in a coding sequence and computes relative synonymous codon usage.",
    fields=[
        ToolField("sequence", "Coding DNA sequence", "text", required=True, default="ATGGCTGAACTGAAATTTGGCCCCGGTGGTAAA", rows=4),
    ],
)
def codon_usage(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    if len(sequence) % 3 != 0:
        raise ToolInputError("The coding sequence length must be a multiple of three.")
    counts: Counter[str] = Counter()
    for index in range(0, len(sequence), 3):
        codon = sequence[index:index + 3]
        if CODON_TABLE[codon] != "*":
            counts[codon] += 1
    if not counts:
        raise ToolInputError("The sequence contains no coding codons.")
    by_amino: dict[str, list[str]] = {}
    for codon in counts:
        by_amino.setdefault(CODON_TABLE[codon], []).append(codon)
    rows = []
    for amino, codons in sorted(by_amino.items()):
        total = sum(counts[codon] for codon in codons)
        expected = total / len(codons)
        for codon in sorted(codons):
            rscu = counts[codon] / expected if expected else 0.0
            rows.append([codon, THREE_LETTER[amino], counts[codon], fmt(rscu, 4)])
    gc3 = sum(1 for index in range(0, len(sequence), 3) if sequence[index + 2] in "GC") / (len(sequence) // 3)
    return result(
        f"{sum(counts.values())} codons analysed; GC3 = {pct(gc3)}; codons with RSCU > 1.5 are over-represented.",
        formula="RSCU = observed count / (total for amino acid / synonymous codon count)",
        table={"columns": ["Codon", "Amino acid", "Count", "RSCU"], "rows": rows},
        data={"codon_counts": dict(counts), "gc3": gc3},
        assumptions=["The sequence is in frame and stop codons are excluded from RSCU; no comparison to a reference set is made."],
    )


@register(
    "bio-sequence-entropy",
    domain=DOMAIN,
    level="expert",
    category="bioinformatics",
    name="Sequence Entropy",
    description="Computes Shannon entropy and dinucleotide complexity for a nucleotide sequence.",
    fields=[ToolField("sequence", "DNA sequence", "text", required=True, default="ATGCGTACGTAGCTAGCTAGCTAGCTAGC", rows=4)],
)
def sequence_entropy(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    counts = Counter(sequence)
    probabilities = [count / len(sequence) for count in counts.values()]
    entropy = -sum(probability * math.log2(probability) for probability in probabilities)
    dinucleotides = Counter(sequence[index:index + 2] for index in range(len(sequence) - 1))
    dinucleotide_entropy = 0.0
    for count in dinucleotides.values():
        probability = count / sum(dinucleotides.values())
        dinucleotide_entropy -= probability * math.log2(probability)
    maximum = math.log2(len(counts)) if len(counts) > 1 else 0.0
    relative = entropy / maximum if maximum else 1.0
    return result(
        f"Shannon entropy = {fmt(entropy, 6)} bits (max {fmt(maximum, 4)}; relative {pct(relative)}); dinucleotide entropy {fmt(dinucleotide_entropy, 6)} bits.",
        formula="H = −Σpᵢlog₂pᵢ; H_max = log₂(number of observed symbols)",
        table={"columns": ["Base", "Count", "Frequency"], "rows": [[base, counts[base], pct(counts[base] / len(sequence))] for base in sorted(counts)]},
        data={"entropy": entropy, "max_entropy": maximum, "relative_entropy": relative, "dinucleotide_entropy": dinucleotide_entropy},
        assumptions=["Entropy is computed over the observed bases in this sequence, not over a reference genome."],
    )


@register(
    "bio-effective-codons",
    domain=DOMAIN,
    level="expert",
    category="bioinformatics",
    name="Effective Number of Codons",
    description="Estimates codon usage bias with Wright's effective number of codons (ENc).",
    fields=[ToolField("sequence", "Coding DNA sequence", "text", required=True, default="ATGGCTGAACTGAAATTTGGCCCCGGTGGTAAA", rows=4)],
)
def effective_codons(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    if len(sequence) % 3 != 0:
        raise ToolInputError("The coding sequence length must be a multiple of three.")
    counts: Counter[str] = Counter()
    for index in range(0, len(sequence), 3):
        codon = sequence[index:index + 3]
        if CODON_TABLE[codon] != "*":
            counts[codon] += 1
    if sum(counts.values()) < 10:
        raise ToolInputError("Provide at least 10 coding codons for a meaningful estimate.")
    by_amino: dict[str, list[str]] = {}
    for codon in counts:
        by_amino.setdefault(CODON_TABLE[codon], []).append(codon)
    homozygosity: dict[int, list[float]] = {}
    for amino, codons in by_amino.items():
        n = sum(counts[codon] for codon in codons)
        if n < 2:
            continue
        frequencies = [counts[codon] / n for codon in codons if codon in counts]
        f_value = (n * sum(frequency ** 2 for frequency in frequencies) - 1) / (n - 1)
        homozygosity.setdefault(len(codons), []).append(max(f_value, 1e-9))
    if not homozygosity:
        raise ToolInputError("Not enough repeated amino acids to estimate codon bias.")
    nc = 2.0
    for degeneracy, weight in ((2, 9), (3, 1), (4, 5), (6, 3)):
        values = homozygosity.get(degeneracy)
        if values:
            nc += weight / float(np.mean(values))
    nc = max(20.0, min(61.0, nc))
    rows = [[degeneracy, len(values), fmt(float(np.mean(values)), 6) if values else "—"] for degeneracy, values in sorted(homozygosity.items())]
    return result(
        f"Effective number of codons ENc = {fmt(nc, 4)} (20 = maximal bias, 61 = no bias).",
        formula="ENc = 2 + 9/F₂ + 1/F₃ + 5/F₄ + 3/F₆; F = (nΣp² − 1)/(n − 1)",
        table={"columns": ["Degeneracy", "Families", "Mean F"], "rows": rows},
        data={"enc": nc, "families": {str(key): len(value) for key, value in homozygosity.items()}},
        assumptions=["Wright's ENc estimator is applied to the observed codons; absent families are skipped and ENc is clamped to 20–61."],
    )


_KYTE_DOOLITTLE = {
    "A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C": 2.5, "Q": -3.5,
    "E": -3.5, "G": -0.4, "H": -3.2, "I": 4.5, "L": 3.8, "K": -3.9,
    "M": 1.9, "F": 2.8, "P": -1.6, "S": -0.8, "T": -0.7, "W": -0.9,
    "Y": -1.3, "V": 4.2,
}


@register(
    "bio-hydropathy",
    domain=DOMAIN,
    level="expert",
    category="protein-structure",
    name="Hydropathy & Transmembrane Prediction",
    description="Computes a Kyte–Doolittle hydropathy profile and predicts hydrophobic transmembrane segments.",
    fields=[
        ToolField("sequence", "Protein sequence", "text", required=True, default="MKKLLLLLLLAAAVVVVVVVGGGKKK", rows=4),
        ToolField("window", "Window size", "number", default=19, min=5, max=51),
        ToolField("threshold", "Transmembrane threshold", "number", default=1.6),
    ],
)
def hydropathy(data: dict) -> dict:
    protein = clean_protein(text_input(data, "sequence", required=True), allow_stop=False)
    window = integer(data, "window", default=19, min_value=5, max_value=51)
    threshold = number(data, "threshold", default=1.6)
    if window > len(protein):
        raise ToolInputError("The window must not exceed the protein length.")
    values = [sum(_KYTE_DOOLITTLE[amino] for amino in protein[index:index + window]) / window for index in range(len(protein) - window + 1)]
    segments = []
    start = None
    for index, value in enumerate(values):
        if value >= threshold and start is None:
            start = index
        elif value < threshold and start is not None:
            segments.append((start + 1, index + window - 1, float(np.mean(values[start:index]))))
            start = None
    if start is not None:
        segments.append((start + 1, len(protein), float(np.mean(values[start:]))))
    rows = [[index + 1, fmt(value, 4)] for index, value in enumerate(values[:200])]
    return result(
        f"Mean hydropathy {fmt(float(np.mean(values)), 4)}; maximum {fmt(max(values), 4)}; {len(segments)} predicted transmembrane segment(s).",
        formula="Kyte–Doolittle average over a sliding window; values ≥ threshold are hydrophobic candidates",
        table={"columns": ["Window start", "Mean hydropathy"], "rows": rows},
        data={"values": values, "segments": segments, "mean": float(np.mean(values)), "max": max(values)},
        assumptions=["The Kyte–Doolittle scale and a simple threshold are used; membrane topology requires experimental validation."],
        warnings=["Only the first 200 windows are shown in the table."] if len(values) > 200 else [],
    )


@register(
    "bio-primer-design",
    domain=DOMAIN,
    level="expert",
    category="molecular-biology",
    name="Primer Design",
    description="Searches a template for candidate forward primers meeting length, GC, Tm, and repeat constraints.",
    fields=[
        ToolField("template", "Template DNA", "text", required=True, default="ATGCGTACGTAGCTAGCTAGCTAGCTAGCTAGCGTATCGATCGTAGCTAGCTAG", rows=4),
        ToolField("min_length", "Minimum primer length (nt)", "number", default=18, min=10, max=35),
        ToolField("max_length", "Maximum primer length (nt)", "number", default=24, min=10, max=35),
        ToolField("min_gc", "Minimum GC (%)", "number", default=40, min=0, max=100),
        ToolField("max_gc", "Maximum GC (%)", "number", default=60, min=0, max=100),
        ToolField("min_tm", "Minimum Tm (°C)", "number", default=55),
        ToolField("max_tm", "Maximum Tm (°C)", "number", default=65),
    ],
)
def primer_design(data: dict) -> dict:
    template = clean_dna(text_input(data, "template", required=True))
    minimum = integer(data, "min_length", default=18, min_value=10, max_value=35)
    maximum = integer(data, "max_length", default=24, min_value=10, max_value=35)
    min_gc = number(data, "min_gc", default=40, min_value=0, max_value=100) / 100
    max_gc = number(data, "max_gc", default=60, min_value=0, max_value=100) / 100
    min_tm = number(data, "min_tm", default=55)
    max_tm = number(data, "max_tm", default=65)
    require(minimum <= maximum, "Minimum length cannot exceed maximum length.")
    require(min_gc <= max_gc, "Minimum GC cannot exceed maximum GC.")
    candidates = []
    for length in range(minimum, maximum + 1):
        for start in range(len(template) - length + 1):
            primer = template[start:start + length]
            gc = (primer.count("G") + primer.count("C")) / length
            if not min_gc <= gc <= max_gc:
                continue
            tm = 64.9 + 41 * (primer.count("G") + primer.count("C") - 16.4) / length
            if not min_tm <= tm <= max_tm:
                continue
            if re.search(r"(A{4,}|T{4,}|G{4,}|C{4,})", primer):
                continue
            if primer[-1] not in "GC":
                continue
            score = -abs(tm - 60) - abs(gc - 0.5) * 20
            candidates.append((score, primer, start + 1, length, gc, tm))
    candidates.sort(key=lambda item: item[0], reverse=True)
    rows = [[primer, position, length, pct(gc), fmt(tm, 2), fmt(score, 4)] for score, primer, position, length, gc, tm in candidates[:15]]
    return result(
        f"{len(candidates)} candidate forward primer(s); best score {fmt(candidates[0][0], 4) if candidates else '—'}.",
        formula="Tm ≈ 64.9 + 41(GC − 16.4)/N; score favors Tm near 60 °C and GC near 50%",
        table={"columns": ["Primer", "Start", "Length", "GC", "Tm (°C)", "Score"], "rows": rows},
        data={"candidates": [{"primer": primer, "start": position, "length": length, "gc": gc, "tm": tm, "score": score} for score, primer, position, length, gc, tm in candidates[:15]], "count": len(candidates)},
        assumptions=["Candidates are forward primers only; specificity, dimerization, and off-target binding must be checked against the full genome."],
    )


@register(
    "bio-variant-effect",
    domain=DOMAIN,
    level="expert",
    category="genetics",
    name="Variant Effect",
    description="Classifies a coding variant as synonymous, missense, or nonsense and identifies transitions.",
    fields=[
        ToolField("mode", "Input mode", "select", default="codon", options=[{"value": "codon", "label": "Reference and alternate codon"}, {"value": "substitution", "label": "Sequence position and alternate base"}]),
        ToolField("ref_codon", "Reference codon", "text", default="GAG"),
        ToolField("alt_codon", "Alternate codon", "text", default="GAG"),
        ToolField("sequence", "Coding sequence", "text", default="ATGGAGTTTAAACCCGGG", rows=3),
        ToolField("position", "Variant position (1-based)", "number", default=5, min=1),
        ToolField("alt_base", "Alternate base", "text", default="A"),
    ],
)
def variant_effect(data: dict) -> dict:
    mode = choose(data.get("mode"), ["codon", "substitution"], label="Mode", default="codon")
    if mode == "codon":
        reference = re.sub(r"\s+", "", text_input(data, "ref_codon", default="GAG")).upper().replace("U", "T")
        alternate = re.sub(r"\s+", "", text_input(data, "alt_codon", default="GAG")).upper().replace("U", "T")
        require(len(reference) == 3 and len(alternate) == 3, "Provide two three-letter codons.")
        position = None
    else:
        sequence = clean_dna(text_input(data, "sequence", default="ATGGAGTTTAAACCCGGG"))
        position = integer(data, "position", default=5, min_value=1, max_value=len(sequence))
        alternate_base = text_input(data, "alt_base", default="A").upper()
        require(alternate_base in "ACGT", "Alternate base must be A, C, G, or T.")
        codon_start = ((position - 1) // 3) * 3
        reference = sequence[codon_start:codon_start + 3]
        require(len(reference) == 3, "The variant is not within a complete codon.")
        alternate = list(reference)
        alternate[(position - 1) % 3] = alternate_base
        alternate = "".join(alternate)
    require(all(base in "ACGT" for base in reference + alternate), "Codons must contain only A, C, G, and T.")
    ref_amino = CODON_TABLE[reference]
    alt_amino = CODON_TABLE[alternate]
    if ref_amino == alt_amino:
        consequence = "synonymous"
    elif alt_amino == "*":
        consequence = "nonsense"
    elif ref_amino == "*":
        consequence = "stop-loss"
    else:
        consequence = "missense"
    differences = [(index, a, b) for index, (a, b) in enumerate(zip(reference, alternate)) if a != b]
    substitution_type = "none"
    if len(differences) == 1:
        _, a, b = differences[0]
        purines = {"A", "G"}
        substitution_type = "transition" if (a in purines) == (b in purines) else "transversion"
    return result(
        f"{reference}→{alternate}: {THREE_LETTER[ref_amino]}→{THREE_LETTER[alt_amino]} ({consequence}); {substitution_type}.",
        formula="Translate both codons with the standard genetic code; compare amino acids and base chemistry",
        table={"columns": ["Property", "Value"], "rows": [["Reference codon", reference], ["Alternate codon", alternate], ["Reference amino acid", THREE_LETTER[ref_amino]], ["Alternate amino acid", THREE_LETTER[alt_amino]], ["Consequence", consequence], ["Substitution type", substitution_type]]},
        data={"reference_codon": reference, "alternate_codon": alternate, "reference_amino": ref_amino, "alternate_amino": alt_amino, "consequence": consequence, "substitution_type": substitution_type, "position": position},
        assumptions=["The variant is in a coding region, the reading frame is known, and only single-nucleotide changes are classified for transition/transversion."],
    )


@register(
    "bio-crispr-guide",
    domain=DOMAIN,
    level="expert",
    category="genome-editing",
    name="CRISPR Guide Finder",
    description="Finds candidate SpCas9 guides adjacent to a PAM and scores GC, homopolymer, and self-complementarity.",
    fields=[
        ToolField("sequence", "Target DNA", "text", required=True, default="ATGCGTACGTAGCTAGCTAGGGTACCATGCGTAGCTAGCTAGGG", rows=4),
        ToolField("guide_length", "Guide length (nt)", "number", default=20, min=15, max=30),
        ToolField("pam", "PAM (N = any base)", "text", default="NGG"),
        ToolField("max_guides", "Maximum guides", "number", default=10, min=1, max=50),
    ],
)
def crispr_guide(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    length = integer(data, "guide_length", default=20, min_value=15, max_value=30)
    pam = re.sub(r"\s+", "", text_input(data, "pam", default="NGG")).upper()
    max_guides = integer(data, "max_guides", default=10, min_value=1, max_value=50)
    require(len(pam) >= 2 and all(base in "ACGTN" for base in pam), "PAM must contain A, C, G, T, or N.")
    pam_reverse = reverse_complement(pam.replace("N", "N"))
    def matches(text: str, pattern: str) -> bool:
        return all(p == "N" or p == base for p, base in zip(pattern, text))
    candidates = []
    for label, strand in (("+", sequence), ("−", reverse_complement(sequence))):
        for start in range(len(strand) - length - len(pam) + 1):
            guide = strand[start:start + length]
            pam_seq = strand[start + length:start + length + len(pam)]
            if not matches(pam_seq, pam):
                continue
            gc = (guide.count("G") + guide.count("C")) / length
            if gc == 0 or gc == 1:
                continue
            if re.search(r"(T{4,}|A{4,}|G{4,}|C{4,})", guide):
                continue
            reverse = reverse_complement(guide)
            self_pairs = sum(1 for a, b in zip(guide, reverse) if a == b)
            score = 100 - abs(gc - 0.5) * 120 - self_pairs * 2
            candidates.append((score, guide, label, start + 1, gc, pam_seq, self_pairs))
    candidates.sort(key=lambda item: item[0], reverse=True)
    rows = [[guide, strand, position, pct(gc), pam_seq, fmt(score, 2)] for score, guide, strand, position, gc, pam_seq, _ in candidates[:max_guides]]
    return result(
        f"{len(candidates)} candidate guide(s); top score {fmt(candidates[0][0], 2) if candidates else '—'}.",
        formula="Scan for PAM matches, extract the adjacent guide, and score GC closeness to 50% minus self-complementarity penalties",
        table={"columns": ["Guide (5'→3')", "Strand", "Start", "GC", "PAM", "Score"], "rows": rows},
        data={"guides": [{"guide": guide, "strand": strand, "start": position, "gc": gc, "pam": pam_seq, "score": score} for score, guide, strand, position, gc, pam_seq, _ in candidates[:max_guides]], "count": len(candidates)},
        assumptions=["SpCas9-style PAM scanning only; genome-wide off-targets, chromatin context, and repair outcomes are not evaluated."],
        warnings=["Candidate guides require experimental validation and off-target analysis before use."],
    )


@register(
    "bio-growth-curve",
    domain=DOMAIN,
    level="expert",
    category="microbiology",
    name="Growth Curve Analysis",
    description="Fits the exponential phase of a growth curve and estimates growth rate, doubling time, and R².",
    fields=[
        ToolField("time", "Time points", "text", required=True, default="0, 1, 2, 3, 4, 5, 6", rows=3),
        ToolField("od", "OD measurements", "text", required=True, default="0.05, 0.08, 0.13, 0.21, 0.34, 0.55, 0.89", rows=3),
    ],
)
def growth_curve(data: dict) -> dict:
    times = numbers_input(data, "time", min_items=2, max_items=1000)
    ods = numbers_input(data, "od", min_items=2, max_items=1000)
    if len(times) != len(ods):
        raise ToolInputError("Time and OD arrays must have the same length.")
    require(all(value >= 0 for value in times), "Time points cannot be negative.")
    pairs = [(time, od) for time, od in zip(times, ods) if od > 0]
    if len(pairs) < 2:
        raise ToolInputError("Provide at least two positive OD measurements.")
    x = np.array([time for time, _ in pairs])
    y = np.log(np.array([od for _, od in pairs]))
    slope, intercept = np.polyfit(x, y, 1)
    require(slope > 0, "The OD values do not show positive exponential growth.")
    predicted = slope * x + intercept
    ss_res = float(np.sum((y - predicted) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = 1 - ss_res / ss_tot if ss_tot > 0 else 1.0
    doubling = math.log(2) / slope
    return result(
        f"Growth rate μ = {fmt(slope, 6)} h⁻¹; doubling time {fmt(doubling, 6)} h; R² = {fmt(r_squared, 6)}.",
        formula="ln(OD) = μt + ln(OD₀); t_double = ln2/μ",
        table={"columns": ["Time", "OD", "ln(OD)"], "rows": [[fmt(time, 4), fmt(od, 4), fmt(math.log(od), 6)] for time, od in pairs]},
        data={"growth_rate": slope, "doubling_time": doubling, "r_squared": r_squared, "intercept": intercept},
        assumptions=["The selected points lie in exponential phase and OD is proportional to biomass within the measuring range."],
    )


@register(
    "bio-isoelectric-point",
    domain=DOMAIN,
    level="expert",
    category="protein-structure",
    name="Isoelectric Point",
    description="Computes a protein's isoelectric point from residue pKa values by charge balance.",
    fields=[ToolField("sequence", "Protein sequence", "text", required=True, default="MKWVTFISLLFLFSSAYSRGVFRR", rows=4)],
)
def isoelectric_point(data: dict) -> dict:
    protein = clean_protein(text_input(data, "sequence", required=True), allow_stop=False)
    counts = Counter(protein)
    def charge(ph: float) -> float:
        positive = 1 / (1 + 10 ** (ph - 9.69))
        positive += counts["K"] / (1 + 10 ** (ph - 10.5))
        positive += counts["R"] / (1 + 10 ** (ph - 12.4))
        positive += counts["H"] / (1 + 10 ** (ph - 6.0))
        negative = 1 / (1 + 10 ** (2.34 - ph))
        negative += counts["D"] / (1 + 10 ** (3.86 - ph))
        negative += counts["E"] / (1 + 10 ** (4.25 - ph))
        negative += counts["C"] / (1 + 10 ** (8.33 - ph))
        negative += counts["Y"] / (1 + 10 ** (10.07 - ph))
        return positive - negative
    low, high = 0.0, 14.0
    for _ in range(100):
        middle = (low + high) / 2
        if charge(middle) > 0:
            low = middle
        else:
            high = middle
    pI = (low + high) / 2
    return result(
        f"pI = {fmt(pI, 4)}; net charge at pH 7 = {fmt(charge(7.0), 6)}.",
        formula="Net charge = Σ positive contributions − Σ negative contributions; solve charge(pH) = 0",
        table={"columns": ["Residue", "Count"], "rows": [[THREE_LETTER[amino], counts[amino]] for amino in "KRHDECY" if counts[amino]]},
        data={"pI": pI, "charge_at_7": charge(7.0), "length": len(protein)},
        assumptions=["Standard pKa values are used without local electrostatic or structural effects; results are estimates."],
    )


_NN_PARAMETERS = {
    "AA": (-7.9, -22.2), "TT": (-7.9, -22.2),
    "AT": (-7.2, -20.4), "TA": (-7.2, -21.3),
    "CA": (-8.5, -22.7), "TG": (-8.5, -22.7),
    "GT": (-8.4, -22.4), "AC": (-8.4, -22.4),
    "CT": (-7.8, -21.0), "AG": (-7.8, -21.0),
    "GA": (-8.2, -22.2), "TC": (-8.2, -22.2),
    "CG": (-10.6, -27.2), "GC": (-9.8, -24.4),
    "GG": (-8.0, -19.9), "CC": (-8.0, -19.9),
}


@register(
    "bio-dna-melting",
    domain=DOMAIN,
    level="expert",
    category="molecular-biology",
    name="DNA Melting Temperature",
    description="Estimates duplex melting temperature with nearest-neighbor thermodynamics and a GC formula.",
    fields=[
        ToolField("sequence", "DNA duplex sequence (one strand)", "text", required=True, default="ATGCGTACGTAGCTAGCTAG"),
        ToolField("primer_conc", "Strand concentration (nM)", "number", default=250, min=1e-9),
        ToolField("sodium", "Na⁺ concentration (mM)", "number", default=50, min=1e-9),
    ],
)
def dna_melting(data: dict) -> dict:
    sequence = clean_dna(text_input(data, "sequence", required=True))
    primer_conc = number(data, "primer_conc", default=250, min_value=1e-9)
    sodium = number(data, "sodium", default=50, min_value=1e-9)
    if len(sequence) < 4:
        raise ToolInputError("Provide at least four bases for a nearest-neighbor estimate.")
    enthalpy = 0.2
    entropy = -5.7
    for index in range(len(sequence) - 1):
        pair = sequence[index:index + 2]
        parameters = _NN_PARAMETERS.get(pair)
        if not parameters:
            raise ToolInputError(f"No nearest-neighbor parameters for {pair}.")
        enthalpy += parameters[0]
        entropy += parameters[1]
    for base in (sequence[0], sequence[-1]):
        if base in "GC":
            enthalpy += 0.1
            entropy += -2.8
        else:
            enthalpy += 2.3
            entropy += 4.1
    concentration = primer_conc * 1e-9
    denominator = entropy + R_GAS * math.log(concentration / 4)
    if denominator == 0:
        raise ToolInputError("The melting temperature is undefined for these parameters.")
    tm = enthalpy * 1000 / denominator - 273.15 + 16.6 * math.log10(sodium / 1000)
    gc = (sequence.count("G") + sequence.count("C")) / len(sequence)
    tm_gc = 64.9 + 41 * (sequence.count("G") + sequence.count("C") - 16.4) / len(sequence)
    return result(
        f"Nearest-neighbor Tm ≈ {fmt(tm, 4)} °C; GC formula Tm = {fmt(tm_gc, 4)} °C; GC = {pct(gc)}.",
        formula="Tm = ΔH/(ΔS + R ln(C_T/4)) − 273.15 + salt correction; GC Tm = 64.9 + 41(GC − 16.4)/N",
        table={"columns": ["Quantity", "Value"], "rows": [["ΔH (kcal/mol)", fmt(enthalpy, 4)], ["ΔS (cal/mol·K)", fmt(entropy, 4)], ["Nearest-neighbor Tm (°C)", fmt(tm, 4)], ["GC Tm (°C)", fmt(tm_gc, 4)], ["GC content", pct(gc)]]},
        data={"tm_nn": tm, "tm_gc": tm_gc, "enthalpy": enthalpy, "entropy": entropy, "gc": gc},
        assumptions=["SantaLucia unified nearest-neighbor parameters with a simple salt correction; the sequence is treated as a non-self-complementary duplex."],
    )


@register(
    "bio-fst",
    domain=DOMAIN,
    level="expert",
    category="population-genetics",
    name="FST Differentiation",
    description="Computes FST from allele frequencies in two populations using heterozygosity.",
    fields=[
        ToolField("p1", "Allele frequency p in population 1", "number", required=True, default=0.2, min=0, max=1),
        ToolField("p2", "Allele frequency p in population 2", "number", required=True, default=0.8, min=0, max=1),
    ],
)
def fst(data: dict) -> dict:
    p1 = number(data, "p1", required=True, min_value=0, max_value=1)
    p2 = number(data, "p2", required=True, min_value=0, max_value=1)
    q1 = 1 - p1
    q2 = 1 - p2
    hs = (2 * p1 * q1 + 2 * p2 * q2) / 2
    p_bar = (p1 + p2) / 2
    ht = 2 * p_bar * (1 - p_bar)
    fst_value = (ht - hs) / ht if ht > 0 else 0.0
    return result(
        f"FST = {fmt(fst_value, 6)}; Hs = {fmt(hs, 6)}, Ht = {fmt(ht, 6)}.",
        formula="FST = (Ht − Hs)/Ht; Hs = mean(2pq); Ht = 2p̄(1 − p̄)",
        table={"columns": ["Quantity", "Value"], "rows": [["p₁", fmt(p1, 6)], ["p₂", fmt(p2, 6)], ["Hs", fmt(hs, 6)], ["Ht", fmt(ht, 6)], ["FST", fmt(fst_value, 6)]]},
        data={"fst": fst_value, "hs": hs, "ht": ht, "p_bar": p_bar},
        assumptions=["Two populations, one biallelic locus, and equal sample sizes; no correction for sampling error."],
    )


# === APPEND ===
