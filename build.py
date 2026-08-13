#!/usr/bin/env python3
"""Build the DSM-5 mouse mappability catalogue site.

One command: python3 build.py
Reads inputs/, writes public/data/*.json, then renders public/*.html via render.py.

Every number shown on the site is derived here, from the run of record, and
checked against the verification targets from the 2026-08-10 handoff before
any page is written. If a single check fails the build stops.

No DSM-5-TR text is reproduced anywhere. Criterion labels and glosses below
are paraphrases written for this site. HPO and MP labels are open vocabulary.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
INP = ROOT / "inputs"
OUT = ROOT / "public" / "data"

RUN_OF_RECORD = (
    "genotype_face_validity_seco_criterion_strictonly_prev25_span1_k4"
    "_a2floor_ncdB_constructfiltered.tsv"
)
MATCH_EXPORT = (
    "match_export_criterion_strictonly_prev25_span1_k4"
    "_a2floor_ncdB_constructfiltered.tsv"
)

DISORDERS = ["ASD", "SCZ", "ID", "NCD", "MDD"]
CRITERION_DISORDERS = ["OCD", "PTSD"]

DISPLAY_CAP = 25  # genotypes rendered per criterion on the page; the full
                  # ranked list is always in the JSON export. The cap is
                  # stated on every page. Nothing is silently truncated.

# --------------------------------------------------------------------------
# Criterion spine. Labels and glosses are paraphrases authored for this
# site; they are not DSM-5-TR text. cid order defines display order.
# kind: scored = in the genotype run; structural = onset / duration /
# impairment / exclusion criteria that the genotype run does not score.
# --------------------------------------------------------------------------
CRITERIA = {
    "ASD": [
        ("ASD.A1", "A1", "Social-emotional reciprocity",
         "Weak social give and take, with little spontaneous sharing of interest or emotion", "scored"),
        ("ASD.A2", "A2", "Nonverbal communicative behavior",
         "Reduced communicative use of gaze, gesture, and facial expression", "scored"),
        ("ASD.A3", "A3", "Peer relationships",
         "Difficulty forming and keeping social relationships", "scored"),
        ("ASD.B1", "B1", "Repetitive motor patterns",
         "Repetitive movement, repetitive speech, or repetitive use of objects", "scored"),
        ("ASD.B2", "B2", "Insistence on sameness",
         "Rigid routines and marked distress when they change", "scored"),
        ("ASD.B3", "B3", "Restricted fixated interests",
         "Unusually intense and narrow interests", "scored"),
        ("ASD.B4", "B4", "Sensory reactivity",
         "Over- or under-response to sensory stimuli, or unusual sensory fascination", "scored"),
        ("ASD.C", "C", "Early developmental onset", "", "structural"),
        ("ASD.D", "D", "Clinically significant impairment", "", "structural"),
    ],
    "SCZ": [
        ("SCZ.A1", "A1", "Delusions",
         "Firmly held false beliefs maintained despite clear counterevidence", "scored"),
        ("SCZ.A2", "A2", "Hallucinations",
         "Sensory experiences arising with no outside source", "scored"),
        ("SCZ.A3", "A3", "Disorganized speech",
         "Speech that is incoherent or repeatedly derails", "scored"),
        ("SCZ.A4", "A4", "Disorganized or catatonic behavior",
         "Markedly disorganized motor behaviour, including catatonic features", "scored"),
        ("SCZ.A5", "A5", "Negative symptoms",
         "Reduced emotional expression or reduced self-initiated activity", "scored"),
        ("SCZ.B", "B", "Functional decline", "", "structural"),
        ("SCZ.C", "C", "Duration", "", "structural"),
        ("SCZ.F", "F", "Relationship to developmental disorders", "", "structural"),
    ],
    "ID": [
        ("ID.A", "A", "Intellectual functions",
         "Impaired reasoning, problem solving, planning, abstract thought, and learning", "scored"),
        ("ID.B", "B", "Adaptive functioning",
         "Adaptive behaviour falling short of age expectations for independent daily living", "scored"),
        ("ID.C", "C", "Developmental onset", "", "structural"),
    ],
    "NCD": [
        ("NCD.A", "A", "Cognitive decline",
         "A measurable drop in cognitive performance relative to the individual's own baseline, in one or more domains", "scored"),
        ("NCD.B", "B", "Everyday independence",
         "Decline large enough that help is needed with everyday tasks", "scored"),
    ],
    "MDD": [
        ("MDD.A1", "A1", "Depressed mood",
         "Sustained low mood dominating most days", "scored"),
        ("MDD.A2", "A2", "Loss of interest or pleasure",
         "Strongly reduced interest or enjoyment in nearly all activities", "scored"),
        ("MDD.A3", "A3", "Appetite or weight change",
         "Marked change in appetite or body weight", "scored"),
        ("MDD.A4", "A4", "Sleep disturbance",
         "Sleeping far less or far more than usual", "scored"),
        ("MDD.A5", "A5", "Psychomotor change",
         "Observable slowing or agitation of movement", "scored"),
        ("MDD.A6", "A6", "Fatigue or loss of energy",
         "Persistent tiredness or depleted energy", "scored"),
        ("MDD.A7", "A7", "Worthlessness or guilt",
         "A sense of being worthless, or guilt out of proportion to circumstances", "scored"),
        ("MDD.A8", "A8", "Concentration difficulty",
         "Trouble thinking clearly, concentrating, or making decisions", "scored"),
        ("MDD.A9", "A9", "Thoughts of death or suicidality",
         "Repeated thinking about death or suicide", "scored"),
    ],
}

# Criteria adjudicated as having no organism-level mouse analog (biology,
# not curation). Wording rule 5.1 applies: this speaks about the admitted
# vocabulary, never about what a mouse does or does not do.
UNREACHABLE = {
    "SCZ.A1": "Belief content. What a delusion asserts is patient-reported and has no organism-level observable; no mouse phenotype term was admitted for it.",
    "SCZ.A2": "Perceptual experience content. Hallucination reports are first-person; no mouse phenotype term was admitted for it.",
    "SCZ.A3": "Speech structure. Derailment and incoherence are properties of language; no mouse phenotype term was admitted for it.",
    "ASD.A2": "No genotype in the run carries an admitted mouse analog for communicative use of gaze and gesture. The criterion appears in zero of 32,535 genotype records.",
    "MDD.A7": "Self-evaluative content (worthlessness, guilt) is patient-reported; the criterion was adjudicated as having no admissible mouse analog.",
    "MDD.A9": "Ideational content about death is patient-reported; the criterion was adjudicated as having no admissible mouse analog.",
}

# Display overrides for criterion-screen working phrases that sit too close
# to DSM-5-TR wording. The underlying files are untouched; only the rendered
# phrase changes. HPO term labels are always shown verbatim WITH their HPO
# id, because their provenance is the open HPO vocabulary, not DSM.
PHRASE_OVERRIDES = {
    "Markedly diminished interest/participation":
        "Strong loss of interest and participation in activities",
    "Recurrent involuntary intrusive distressing memories":
        "Intrusive, unwanted distressing memories of the trauma",
    "Recurrent distressing trauma-related dreams":
        "Repeated distressing dreams tied to the trauma",
}

# Curation gaps: the admitted mouse vocabulary exists and the catalogue uses
# it, but no genotype on the curated disorder list carries it.
CURATION_GAPS = {
    "MDD.A5": "The catalogue admits psychomotor terms and 1,859 genotypes carry one, but none of the 7 curated depression models does.",
    "MDD.A6": "Admitted mouse terms exist (MP:0002899 fatigue, MP:0012106 impaired exercise endurance) and 132 genotypes carry one, but none of the 7 curated depression models does.",
    "MDD.A8": "An admitted mouse term exists (MP:0020224 decreased alertness) and 207 genotypes carry it, but none of the 7 curated depression models does.",
}

DISORDER_META = {
    "ASD": ("Autism spectrum disorder", "autism"),
    "SCZ": ("Schizophrenia", "schizophrenia"),
    "ID": ("Intellectual disability", "intellectual-disability"),
    "NCD": ("Major neurocognitive disorder", "neurocognitive"),
    "MDD": ("Major depressive disorder", "depression"),
    "OCD": ("Obsessive-compulsive disorder", "ocd"),
    "PTSD": ("Posttraumatic stress disorder", "ptsd"),
}

# Verification targets from the 2026-08-10 handoff, section 3.
# The build refuses to write a site that does not reproduce these.
VERIFY = {
    "rows": 162675, "genotypes": 32535,
    "cov": {"ASD": 3400, "SCZ": 5674, "ID": 2750, "NCD": 4522, "MDD": 3437},
    "res": {"ASD": 1200, "SCZ": 1418, "ID": 1228, "NCD": 1384, "MDD": 1401},
    "curated": {"ASD": 75, "SCZ": 39, "ID": 80, "NCD": 72, "MDD": 7},
    "crit_cov_res": {
        "ASD.A1": (713, 140), "ASD.A3": (681, 49), "ASD.B1": (581, 174),
        "ASD.B2": (1420, 327), "ASD.B3": (11, 11), "ASD.B4": (2643, 766),
        "NCD.A": (4337, 1345), "NCD.B": (251, 47),
    },
    "crit_absent": ["ASD.A2", "SCZ.A1", "SCZ.A2", "SCZ.A3", "MDD.A7", "MDD.A9"],
    "scz_pool_curated": {"SCZ.A4": (5065, 28), "SCZ.A5": (1865, 30)},
    "mdd_pool_curated": {"MDD.A5": (1859, 0), "MDD.A6": (132, 0), "MDD.A8": (207, 0)},
}


def load_mp_labels():
    labels = {}
    term_id = None
    with open(INP / "MPheno_OBO.ontology", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line == "[Term]":
                term_id = None
            elif line.startswith("id: MP:"):
                term_id = line[4:]
            elif line.startswith("name: ") and term_id:
                labels[term_id] = line[6:]
                term_id = None
    return labels


def load_run_of_record():
    rows = []
    with open(INP / RUN_OF_RECORD, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            rows.append({
                "disorder": row["disorder"],
                "id": row["genotype_id"],
                "gene": row["gene"],
                "primary": row["primary"] == "1",
                "score": float(row["score"]) if row["score"] else 0.0,
                "breadth": int(row["breadth"] or 0),
                "depth": int(row["depth"] or 0),
                "bc": [c for c in row["breadth_crit"].split(";") if c],
                "dc": [c for c in row["depth_crit"].split(";") if c],
            })
    return rows


def load_match_export(mp_labels):
    admitted = defaultdict(set)
    with open(INP / MATCH_EXPORT, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            if row["strict"] == "True":
                admitted[row["cid"]].add(row["mp"])
    return {
        cid: sorted(
            [{"id": mp, "label": mp_labels.get(mp, "")} for mp in mps],
            key=lambda t: t["id"],
        )
        for cid, mps in admitted.items()
    }


def load_target_units(disorder):
    anchors = defaultdict(list)
    with open(INP / f"target_units_{disorder}.tsv", encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            item = row["item_id"]
            if item and item != "none":
                anchors[f"{disorder}.{item}"].append({
                    "hpo": row["hpo_id"], "label": row["hpo_label"],
                    "centrality": row["centrality"],
                })
    return anchors


def verify(rows):
    failures = []
    genos = set(r["id"] for r in rows)
    if len(rows) != VERIFY["rows"]:
        failures.append(f"rows {len(rows)} != {VERIFY['rows']}")
    if len(genos) != VERIFY["genotypes"]:
        failures.append(f"genotypes {len(genos)} != {VERIFY['genotypes']}")

    cov = defaultdict(set)
    res = defaultdict(set)
    curated = defaultdict(int)
    ccov = defaultdict(set)
    cres = defaultdict(set)
    ccur = defaultdict(set)
    for r in rows:
        d = r["disorder"]
        if r["bc"]:
            cov[d].add(r["id"])
        if r["dc"]:
            res[d].add(r["id"])
        if r["primary"]:
            curated[d] += 1
        for c in r["bc"]:
            ccov[c].add(r["id"])
            if r["primary"]:
                ccur[c].add(r["id"])
        for c in r["dc"]:
            cres[c].add(r["id"])

    for d in DISORDERS:
        for name, got, want in [
            ("coverage", len(cov[d]), VERIFY["cov"][d]),
            ("resolution", len(res[d]), VERIFY["res"][d]),
            ("curated", curated[d], VERIFY["curated"][d]),
        ]:
            if got != want:
                failures.append(f"{d} {name} {got} != {want}")
    for cid, (wc, wr) in VERIFY["crit_cov_res"].items():
        if (len(ccov[cid]), len(cres[cid])) != (wc, wr):
            failures.append(
                f"{cid} cov/res {len(ccov[cid])}/{len(cres[cid])} != {wc}/{wr}")
    for cid in VERIFY["crit_absent"]:
        if len(ccov[cid]) != 0:
            failures.append(f"{cid} expected absent, found {len(ccov[cid])}")
    for cid, (wp, wcur) in VERIFY["scz_pool_curated"].items():
        if (len(ccov[cid]), len(ccur[cid])) != (wp, wcur):
            failures.append(
                f"{cid} pool/curated {len(ccov[cid])}/{len(ccur[cid])} != {wp}/{wcur}")
    for cid, (wp, wcur) in VERIFY["mdd_pool_curated"].items():
        if (len(ccov[cid]), len(ccur[cid])) != (wp, wcur):
            failures.append(
                f"{cid} pool/curated {len(ccov[cid])}/{len(ccur[cid])} != {wp}/{wcur}")

    if failures:
        for f in failures:
            print("VERIFY FAIL:", f, file=sys.stderr)
        sys.exit(1)
    print(f"verify: all handoff section 3 targets reproduce "
          f"({len(rows)} rows, {len(genos)} genotypes)")
    stats = {"cov": cov, "res": res, "curated": curated,
             "ccov": ccov, "cres": cres, "ccur": ccur}
    return stats


def build_disorder_json(rows, stats, admitted, mp_labels):
    by_disorder = defaultdict(list)
    for r in rows:
        by_disorder[r["disorder"]].append(r)

    for d in DISORDERS:
        anchors = load_target_units(d)
        crits = []
        rankings = {}
        for cid, short, label, gloss, kind in CRITERIA[d]:
            if kind == "structural":
                crits.append({"cid": cid, "short": short, "label": label,
                              "kind": "structural"})
                continue
            cov_g = [r for r in by_disorder[d] if cid in r["bc"]]
            res_ids = set(r["id"] for r in by_disorder[d] if cid in r["dc"])
            cur_n = sum(1 for r in cov_g if r["primary"])
            entry = {
                "cid": cid, "short": short, "label": label, "gloss": gloss,
                "kind": "scored",
                "coverage": len(cov_g), "resolution": len(res_ids),
                "curated_with": cur_n,
                "mp_terms": admitted.get(cid, []),
                "hpo_anchors": anchors.get(cid, []),
            }
            if cid in UNREACHABLE:
                entry["zero_kind"] = "biology"
                entry["zero_note"] = UNREACHABLE[cid]
            elif cid in CURATION_GAPS:
                entry["gap_note"] = CURATION_GAPS[cid]
            crits.append(entry)

            # The run of record's score column is unpopulated (verified:
            # empty in all 162,675 rows), so no score is exported and no
            # ordering claims one. Order = criteria evidenced at coverage,
            # then at resolution, curated first within ties.
            ranked = sorted(cov_g, key=lambda r: (
                -r["breadth"], -r["depth"], -int(r["primary"]), r["id"]))
            rankings[cid] = [
                {"id": r["id"], "gene": r["gene"],
                 "curated": r["primary"],
                 "breadth": r["breadth"], "depth": r["depth"],
                 "crits": [c.split(".", 1)[1] for c in r["bc"]],
                 "crits_res": [c.split(".", 1)[1] for c in r["dc"]],
                 "at_resolution": r["id"] in res_ids}
                for r in ranked
            ]

        # Overall best models: every genotype evidencing any criterion at
        # coverage, ordered by criteria evidenced at coverage, then at
        # resolution, curated first within ties. Example phenotypes = one
        # admitted MP label per evidenced criterion, so a reader knows what
        # to look for in the MGI record.
        overall_pool = [r for r in by_disorder[d] if r["breadth"] > 0]
        overall_pool.sort(key=lambda r: (
            -r["breadth"], -r["depth"], -int(r["primary"]), r["id"]))
        overall_top = []
        for r in overall_pool[:DISPLAY_CAP]:
            examples, seen = [], set()
            for cid in r["bc"]:
                terms = admitted.get(cid, [])
                if terms and terms[0]["label"] not in seen:
                    examples.append(terms[0]["label"])
                    seen.add(terms[0]["label"])
                if len(examples) == 3:
                    break
            overall_top.append({
                "id": r["id"], "gene": r["gene"], "curated": r["primary"],
                "breadth": r["breadth"], "depth": r["depth"],
                "crits": [c.split(".", 1)[1] for c in r["bc"]],
                "crits_res": [c.split(".", 1)[1] for c in r["dc"]],
                "examples": examples,
            })

        name, slug = DISORDER_META[d]
        data = {
            "disorder": d, "name": name, "slug": slug,
            "overall": {"total": len(overall_pool), "top": overall_top},
            "pool": VERIFY["genotypes"],
            "coverage": len(stats["cov"][d]),
            "resolution": len(stats["res"][d]),
            "curated": stats["curated"][d],
            "criteria": crits,
            "rankings": rankings,
            "source": RUN_OF_RECORD,
        }
        with open(OUT / f"{d}.json", "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=True)
        print(f"wrote data/{d}.json "
              f"({sum(len(v) for v in rankings.values())} ranked rows)")


def build_criterion_only_json(mp_labels):
    """OCD and PTSD: criterion-level mappability only. No genotype run
    exists for these disorders and the JSON says so explicitly."""
    sets_rows = defaultdict(list)
    with open(INP / "ocd_ptsd_symptom_sets.tsv", encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            sets_rows[row["disorder"]].append(row)

    for d, fname in [("OCD", "ocd_reranked_pairs.tsv"),
                     ("PTSD", "ptsd_reranked_pairs.tsv")]:
        pairs = defaultdict(lambda: {"strict": [], "broad": 0, "label": ""})
        with open(INP / fname, encoding="utf-8") as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                k = r["hpo_id"] or r["target_id"]
                pairs[k]["label"] = r["hpo_label"]
                if r["strict_eligible"] == "True":
                    pairs[k]["strict"].append(
                        {"id": r["mp_id"], "label": r["mp_label"]})
                if r["broad_eligible"] == "True":
                    pairs[k]["broad"] += 1

        items = []
        for row in sets_rows[d]:
            hpo = row["hpo_term"]
            p = pairs.get(hpo)
            items.append({
                "cid": row["criterion_id"], "role": row["role"],
                "item": row["item"],
                "phenotype": PHRASE_OVERRIDES.get(
                    row["candidate_phenotype"], row["candidate_phenotype"]),
                "predicted": row["predicted_bar"],
                "hpo": hpo, "hpo_label": row["hpo_label"],
                "n_strict": len(p["strict"]) if p else None,
                "n_broad": p["broad"] if p else None,
                "strict_mp": p["strict"] if p else [],
            })
        n_targets = len(pairs)
        n_strict = sum(1 for v in pairs.values() if v["strict"])
        name, slug = DISORDER_META[d]
        data = {
            "disorder": d, "name": name, "slug": slug,
            "criterion_level_only": True,
            "n_targets": n_targets, "n_targets_strict": n_strict,
            "items": items,
            "targets": [
                {"hpo": k, "label": v["label"],
                 "n_strict": len(v["strict"]), "n_broad": v["broad"],
                 "strict_mp": v["strict"]}
                for k, v in sorted(pairs.items())
            ],
            "source": fname,
        }
        with open(OUT / f"{d}.json", "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=True)
        print(f"wrote data/{d}.json ({n_targets} targets, {n_strict} with a strict pair)")


def build_genotype_index(rows):
    """gene -> alleles search index. Keyed on genotype, per honesty rule:
    face validity is a property of an allele, never a gene."""
    idx = defaultdict(dict)
    for r in rows:
        g = idx[r["id"]]
        g["gene"] = r["gene"]
        g.setdefault("d", {})
        # Compact index: a disorder entry is stored only when nonzero; the
        # search UI renders a stored-nothing entry as "0 / 0". Every one of
        # the 32,535 genotypes still has a row; nothing is dropped.
        if r["breadth"] or r["depth"] or r["primary"]:
            g["d"][r["disorder"]] = [
                r["breadth"], r["depth"], 1 if r["primary"] else 0]
    out = [{"id": k, **v} for k, v in idx.items()]
    out.sort(key=lambda g: g["id"])
    with open(OUT / "genotypes.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=True, separators=(",", ":"))
    print(f"wrote data/genotypes.json ({len(out)} genotypes, all of them; no truncation)")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mp_labels = load_mp_labels()
    print(f"MP labels: {len(mp_labels)} terms")
    rows = load_run_of_record()
    stats = verify(rows)
    admitted = load_match_export(mp_labels)
    build_disorder_json(rows, stats, admitted, mp_labels)
    build_criterion_only_json(mp_labels)
    build_genotype_index(rows)
    import render
    render.render_all()
    print("build complete")


if __name__ == "__main__":
    main()
