# DSM-5 Mouse Map

A public lookup where a researcher picks a DSM-5 disorder and gets an honest
answer to three questions: which criteria of the disorder can be modelled in a
mouse at all, which MGI genotypes come closest to the criterion they care
about, and what limitation is attached to each answer. The useful output is a
scope statement, not a leaderboard. The site makes no comparative claim
against any other model-ranking method.

Five disorders (autism spectrum disorder, schizophrenia, intellectual
disability, major neurocognitive disorder, major depressive disorder) carry
full genotype-level pages over a run of 32,535 MGI genotypes. Two more (OCD,
PTSD) carry criterion-level mappability pages only; no genotype run exists
for them yet.

## Build

    python3 build.py

One command. It reads `inputs/`, re-derives every number on the site from the
run of record, checks the result against the verification targets fixed in
the 2026-08-10 handoff (row count, genotype count, per-disorder and
per-criterion coverage and resolution, curated-list counts, and the required
zero rows), and refuses to render if any check fails. It then writes
`public/data/*.json` and renders `public/*.html`. The site is fully static:
no server, no database, no client-side fetch from any third party.

## Deploy

Static deploy of `public/`. On Vercel: framework preset Other, no build
command needed if `public/` is committed (or set `python3 build.py`), output
directory `public`. `vercel.json` sets clean URLs.

## Inputs

`inputs/` carries the exact files the build consumes, copied from the
pipeline tree so the site is reproducible in isolation:

- `genotype_face_validity_seco_criterion_strictonly_prev25_span1_k4_a2floor_ncdB_constructfiltered.tsv`:
  the genotype run of record, 162,675 rows. `breadth_crit` and `depth_crit`
  are semicolon-joined criterion labels, not counts.
- `match_export_criterion_strictonly_prev25_span1_k4_a2floor_ncdB_constructfiltered.tsv`:
  admitted mouse terms per criterion.
- `target_units_{ASD,SCZ,MDD,ID,NCD}.tsv`: HPO anchors per criterion.
- `ocd_reranked_pairs.tsv`, `ptsd_reranked_pairs.tsv`,
  `ocd_ptsd_symptom_sets.tsv`: the criterion-level screens for OCD and PTSD.
- `MPheno_OBO.ontology`: Mammalian Phenotype Ontology, for term labels.

Note: some input files contain working-pipeline text that must never appear
on the public site (the site serves only `public/`). Rendered criterion
labels and glosses are paraphrases authored in `build.py`; no DSM-5-TR text
is reproduced on any page. Every criterion string is subject to a human read
before deploy.

## Honesty rules the pages enforce

1. Absence of an annotation is not absence of a phenotype; stated on every
   page. A low score is never evidence against a mouse line.
2. No ranking is shown without its resolution.
3. Everything is keyed on genotype (allele), never on gene, and the site
   says why in words.
4. Scores summarize curated annotations, not experiments.
5. No DSM-5-TR verbatim text anywhere; labels and paraphrases only.
