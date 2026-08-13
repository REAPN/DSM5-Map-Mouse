#!/usr/bin/env python3
"""Render public/*.html from public/data/*.json. Called by build.py.

All copy on the site is authored here. Rules honored:
  5.1 absence of an annotation is not absence of a phenotype, on every page
  5.2 no ranking without its resolution
  5.3 keyed on genotype (allele), never on gene, and the site says why
  5.4 annotations, not experiments
  5.5 no DSM-5-TR verbatim text; labels and paraphrases only
ASCII hyphen only; no dash-family characters anywhere in this file.
"""
import json
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "public" / "data"
PUB = ROOT / "public"

# Project palette, from deck_assets/style.py (authoritative).
INK = "#141210"; SEC = "#3a3630"; SURF = "#fbfaf8"; PANEL = "#ffffff"
HAIR = "#8a847a"; FLAT = "#f0eee8"
FV = "#0f6470"; FV_L = "#d9ecef"; FV_E = "#66b0ba"
ALERT = "#9d2235"; ALERT_L = "#f7e2e5"
ROUTE = "#a15c00"; ROUTE_L = "#fbeed6"

FULL = ["ASD", "SCZ", "ID", "NCD", "MDD"]
CRIT_ONLY = ["OCD", "PTSD"]
ORDER = FULL + CRIT_ONLY

ABSENCE_NOTE = (
    "Absence of an annotation is not absence of a phenotype: it can mean "
    "the catalogue of curated MGI annotations carries no admitted mouse "
    "term for the behavior, not that no mouse shows it. A low score is "
    "never evidence against a mouse line."
)

ALLELE_NOTE = (
    "Face validity is evaluated per allele, not over an entire gene. Every "
    "answer on this site is keyed on the MGI genotype, and a gene search "
    "returns each allele separately."
)

EXPAND_NOTE = "We are working to expand the mappability catalogue."


def howto_block(kind="full"):
    """Priming block. Rendered on the landing page and on every disorder
    page before any project-specific term (coverage, resolution, evidenced,
    curated, unreachable, strict pairing) is used."""
    if kind == "full":
        return (
            '<p><b>Evidenced</b> means a genotype\'s curated MGI annotations '
            'include at least one mouse phenotype term admitted for the '
            'criterion. Click <span class="chip ok">evidenced</span> on any '
            'criterion row of a disorder page to see the admitted mouse (MP) '
            'terms and the human (HPO) anchors behind it.</p>'
            '<p><b>Coverage</b> counts the genotypes that evidence a '
            'criterion. <b>Resolution</b> counts the subset whose match also '
            'survives a stricter specificity bar. They are different claims '
            'and are always shown together.</p>'
            '<p><b>Curated</b> marks a genotype on the disorder model list '
            'curated by MGI (Mouse Genome Informatics), not by us. '
            '<b>Unreachable</b> marks a criterion with no admitted mouse '
            'term at all.</p>'
            '<p class="small">Full definitions and a summary of the pipeline '
            'are on the <a href="/methods">Methods</a> page.</p>')
    return (
        '<p>A <b>strict pairing</b> means the human phenotype behind a '
        'criterion maps to at least one mouse phenotype term under the '
        'strict eligibility bar; <b>broad</b> uses the permissive bar. '
        '<b>Structural</b> criteria (onset, duration, impairment, exclusion) '
        'are properties of a clinical course and are not scored. This page '
        'ranks no genotypes: the disorder is mapped at the criterion level '
        'only.</p>'
        '<p class="small">Full definitions and a summary of the pipeline '
        'are on the <a href="/methods">Methods</a> page.</p>')

DISPLAY_CAP = 25

# Opens a <details> drill-down when an "evidenced" chip links to it.
OPEN_DETAILS_JS = """<script>
(function () {
  function openTarget() {
    if (!location.hash) return;
    var el = document.getElementById(location.hash.slice(1));
    if (el && el.tagName === "DETAILS") { el.open = true; el.scrollIntoView(); }
  }
  window.addEventListener("hashchange", openTarget);
  openTarget();
})();
</script>"""

# Landing-page search. Matches disorders and the methods page by name, and
# genotypes by gene symbol or MGI ID. __PAGES__ is replaced at render time.
SEARCH_JS = """<script>
(function () {
  var idx = null, loading = false,
      box = document.getElementById("q"),
      out = document.getElementById("searchout"),
      hint = out.innerHTML;
  var PAGES = __PAGES__;
  var FULLD = ["ASD", "SCZ", "ID", "NCD", "MDD"];
  var BYABBR = {};
  PAGES.forEach(function (p) { BYABBR[p.abbr] = p.url; });
  function pageHits(q) {
    var html = "", i, p, hit;
    for (i = 0; i < PAGES.length; i++) {
      p = PAGES[i];
      hit = p.abbr.toLowerCase() === q || p.slug === q ||
            p.name.toLowerCase().indexOf(q) !== -1;
      if (!hit && p.words) hit = p.words.some(function (w) {
        return w.indexOf(q) !== -1;
      });
      if (!hit) continue;
      var sub = p.kind === "full" ? "disorder page with genotype rankings"
              : p.kind === "crit" ? "criterion-level entry, no genotype rankings yet"
              : "methods summary";
      html += '<a class="pagehit" href="' + p.url + '"><b>' + p.abbr +
              "</b> " + p.name + ": " + sub + "</a>";
    }
    return html;
  }
  function row(g) {
    var cells = FULLD.map(function (d) {
      var v = g.d[d];
      if (!v) return '<td class="num">0 / 0</td>';
      var cur = v[2] ? ' <span class="chip cur">curated</span>' : "";
      return '<td class="num"><a href="' + BYABBR[d] + '" title="Open the ' +
        d + ' page">' + v[0] + " / " + v[1] + "</a>" + cur + "</td>";
    }).join("");
    return "<tr><td class=\\"mono\\"><a href=\\"https://www.informatics.jax.org/accession/"
      + g.id + "\\">" + g.id + "</a></td><td><i>" + g.gene + "</i></td>" + cells + "</tr>";
  }
  function genoHits(q) {
    var hits = [], i, g;
    var qid = /^\\d+$/.test(q) ? "mgi:" + q : q;
    for (i = 0; i < idx.length; i++) {
      g = idx[i];
      if (g.gene.toLowerCase() === q || g.id.toLowerCase() === qid) hits.push(g);
    }
    if (!hits.length) {
      for (i = 0; i < idx.length && hits.length < 400; i++) {
        g = idx[i];
        if (g.gene.toLowerCase().indexOf(q) === 0) hits.push(g);
      }
    }
    if (!hits.length) return "";
    hits.sort(function (a, b) {
      function s(g) {
        var t = 0, k;
        for (k in g.d) t += g.d[k][0] + g.d[k][1];
        return t;
      }
      return s(b) - s(a) || (a.id < b.id ? -1 : 1);
    });
    var shown = hits.slice(0, 200);
    var note = "<p>" + shown.length + " allele(s) shown" +
      (hits.length > shown.length ? " of " + hits.length + " matches (narrow the query for the rest)" : "") +
      ". Answers are keyed on the allele: alleles of the same gene score independently, and often very differently.</p>";
    return note +
      '<table><thead><tr><th>MGI genotype</th><th>Gene</th>' +
      FULLD.map(function (d) { return "<th class=\\"num\\">" + d + " cov / res</th>"; }).join("") +
      "</tr></thead><tbody>" + shown.map(row).join("") + "</tbody></table>";
  }
  function render() {
    var q = box.value.trim().toLowerCase();
    try {
      history.replaceState(null, "", q.length >= 2 ?
        "?q=" + encodeURIComponent(box.value.trim()) : location.pathname);
    } catch (e) {}
    if (q.length < 2) { out.innerHTML = hint; return; }
    var ph = pageHits(q);
    if (!idx) {
      out.innerHTML = ph + '<p class="small">Loading the genotype index...</p>';
      if (!loading) {
        loading = true;
        fetch("/data/genotypes.json")
          .then(function (r) { return r.json(); })
          .then(function (j) { idx = j; render(); });
      }
      return;
    }
    var gh = genoHits(q);
    if (!ph && !gh) {
      out.innerHTML = "<p>No match. Try a gene symbol (Pten), an MGI genotype ID, " +
        "or a disorder name. The index covers all 32,535 scored genotypes.</p>";
      return;
    }
    out.innerHTML = ph + gh;
  }
  box.addEventListener("input", render);
  var q0 = new URLSearchParams(location.search).get("q");
  if (q0) { box.value = q0; render(); }
})();
</script>"""


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def css():
    return f"""
:root {{
  --ink: {INK}; --sec: {SEC}; --surf: {SURF}; --panel: {PANEL};
  --hair: {HAIR}; --flat: {FLAT};
  --fv: {FV}; --fv-l: {FV_L}; --fv-e: {FV_E};
  --alert: {ALERT}; --alert-l: {ALERT_L};
  --route: {ROUTE}; --route-l: {ROUTE_L};
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0; background: var(--surf); color: var(--ink);
  font: 16px/1.55 "Source Serif 4", Georgia, "Times New Roman", serif;
}}
a {{ color: var(--fv); }}
code, .mono {{ font-family: "SF Mono", "Cascadia Code", Consolas, monospace; font-size: 0.86em; overflow-wrap: anywhere; }}
.tscroll {{ overflow-x: auto; }}
.skip {{ position: absolute; left: -9999px; }}
.skip:focus {{ position: static; display: inline-block; padding: 8px 12px; background: var(--fv); color: #fff; }}
.wrap {{ max-width: 1060px; margin: 0 auto; padding: 0 20px; }}
header.site {{ border-bottom: 3px solid var(--ink); background: var(--panel); }}
header.site .wrap {{ display: flex; align-items: baseline; gap: 18px; padding: 14px 20px; flex-wrap: wrap; }}
.brand {{ font-weight: 700; font-size: 1.05rem; letter-spacing: 0.02em; text-decoration: none; color: var(--ink); }}
.brand b {{ color: var(--fv); }}
nav.d {{ display: flex; flex-wrap: wrap; align-items: baseline; }}
nav.d a {{ text-decoration: none; color: var(--sec); font-size: 0.92rem; padding: 10px 7px; }}
nav.d a.on {{ color: var(--fv); font-weight: 700; border-bottom: 2px solid var(--fv); }}
nav.d a.thin {{ color: var(--route); }}
h1 {{ font-size: 1.7rem; margin: 26px 0 4px; }}
h2 {{ font-size: 1.2rem; margin: 34px 0 10px; border-bottom: 1px solid var(--hair); padding-bottom: 5px; }}
h3 {{ font-size: 1.02rem; margin: 20px 0 8px; }}
h1 .abbr {{ font-size: 1.05rem; color: var(--sec); font-weight: 400; letter-spacing: 0.04em; }}
.lede {{ font-size: 1.04rem; color: var(--sec); max-width: 760px; }}
.notice {{ border-left: 4px solid var(--fv); background: var(--fv-l); padding: 10px 14px; margin: 18px 0; font-size: 0.95rem; }}
.notice.alert {{ border-color: var(--alert); background: var(--alert-l); }}
.notice.route {{ border-color: var(--route); background: var(--route-l); }}
.tiles {{ display: flex; gap: 12px; flex-wrap: wrap; margin: 18px 0; }}
.tile {{ background: var(--panel); border: 1px solid var(--hair); border-radius: 6px; padding: 10px 16px; min-width: 150px; }}
.tile .n {{ font-size: 1.5rem; font-weight: 700; color: var(--fv); }}
.tile .n.warm {{ color: var(--route); }}
.tile .l {{ font-size: 0.82rem; color: var(--sec); }}
table {{ border-collapse: collapse; width: 100%; background: var(--panel); font-size: 0.92rem; }}
th {{ text-align: left; font-size: 0.78rem; letter-spacing: 0.04em; text-transform: uppercase; color: var(--sec); border-bottom: 2px solid var(--ink); padding: 7px 9px; }}
td {{ border-bottom: 1px solid var(--flat); padding: 7px 9px; vertical-align: top; }}
tr:hover td, tr:focus-within td {{ background: var(--fv-l); }}
.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.bar {{ height: 9px; border-radius: 4px; background: var(--fv-e); min-width: 2px; display: inline-block; vertical-align: middle; }}
.bar.res {{ background: var(--fv); }}
.barbox {{ width: 170px; }}
.barrow {{ display: flex; align-items: center; gap: 6px; margin: 1px 0; }}
.barrow .cap {{ font-size: 0.78rem; color: var(--sec); min-width: 86px; font-variant-numeric: tabular-nums; }}
.chip {{ display: inline-block; border-radius: 4px; padding: 3px 9px; font-size: 0.76rem; font-weight: 600; letter-spacing: 0.02em; }}
.chip.ok {{ background: var(--fv-l); color: var(--fv); }}
.chip.zero {{ background: var(--alert-l); color: var(--alert); }}
.chip.gap {{ background: var(--route-l); color: var(--route); }}
.chip.cov {{ background: var(--panel); color: var(--fv); border: 1px solid var(--fv-e); }}
.chip.struct {{ background: var(--flat); color: var(--sec); }}
.chip.cur {{ background: var(--fv); color: var(--panel); }}
a.chip {{ text-decoration: underline; text-underline-offset: 2px; }}
a.chip:hover {{ filter: brightness(0.92); }}
.crit-list {{ font-variant-numeric: tabular-nums; white-space: nowrap; }}
.crit-list b {{ color: var(--fv); }}
.mp {{ display: inline-block; background: var(--flat); border-radius: 4px; padding: 1px 7px; margin: 2px 3px 2px 0; font-size: 0.8rem; color: var(--sec); }}
.mp b {{ color: var(--fv); font-weight: 600; }}
details {{ background: var(--panel); border: 1px solid var(--hair); border-radius: 6px; margin: 10px 0; }}
details summary {{ cursor: pointer; padding: 10px 14px; font-weight: 600; }}
details .inner {{ padding: 4px 14px 14px; }}
.zero-row {{ border-left: 4px solid var(--alert); background: var(--panel); padding: 10px 14px; margin: 10px 0; }}
.gap-row {{ border-left: 4px solid var(--route); background: var(--panel); padding: 10px 14px; margin: 10px 0; }}
.zero-row b {{ color: var(--alert); }}
.gap-row b {{ color: var(--route); }}
.cards {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 14px; margin: 20px 0; }}
.card {{ background: var(--panel); border: 1px solid var(--hair); border-radius: 8px; padding: 14px 16px; text-decoration: none; color: var(--ink); display: block; }}
.card:hover {{ border-color: var(--fv); }}
.card h3 {{ margin: 0 0 2px; color: var(--fv); }}
.card .sub {{ color: var(--sec); font-size: 0.85rem; }}
.card .row {{ font-size: 0.88rem; margin-top: 8px; }}
.card.thin h3 {{ color: var(--route); }}
footer {{ margin-top: 50px; border-top: 1px solid var(--hair); padding: 18px 0 40px; color: var(--sec); font-size: 0.85rem; }}
input.search {{ width: 100%; max-width: 640px; font: inherit; font-size: 1.05rem; padding: 12px 14px; border: 2px solid var(--ink); border-radius: 6px; background: var(--panel); }}
input.search:focus {{ outline: 2px solid var(--fv); border-color: var(--fv); }}
a.chip {{ text-decoration: none; cursor: pointer; }}
.pagehit {{ display: block; background: var(--panel); border: 1px solid var(--hair); border-left: 4px solid var(--fv); border-radius: 6px; padding: 8px 14px; margin: 8px 0; text-decoration: none; color: var(--ink); font-size: 0.95rem; }}
.pagehit b {{ color: var(--fv); }}
#searchout {{ margin-top: 12px; }}
.small {{ font-size: 0.85rem; color: var(--sec); }}
.legend span {{ margin-right: 16px; font-size: 0.85rem; color: var(--sec); }}
.dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 5px; vertical-align: baseline; }}
"""


def nav(active=None):
    links = ['<a href="/" class="%s">Overview</a>' % ("on" if active == "index" else "")]
    for d in ORDER:
        data = json.loads((DATA / f"{d}.json").read_text())
        cls = []
        if active == d:
            cls.append("on")
        if d in CRIT_ONLY:
            cls.append("thin")
        links.append(
            f'<a href="/disorder/{data["slug"]}" class="{" ".join(cls)}">{d}</a>')
    links.append('<a href="/methods" class="%s">Methods</a>'
                 % ("on" if active == "methods" else ""))
    return ('<header class="site"><div class="wrap">'
            '<a class="brand" href="/">DSM-5 <b>Mouse Map</b>'
            '<span class="small"> mappability catalogue</span></a>'
            '<nav class="d">' + "".join(links) + "</nav></div></header>")


FAVICON = ("data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' "
           "viewBox='0 0 16 16'><rect width='16' height='16' rx='3' "
           "fill='%230f6470'/><text x='8' y='12' font-size='10' "
           "font-family='Georgia' fill='white' text-anchor='middle'>M"
           "</text></svg>")


def page(title, body, active=None):
    # Every table scrolls inside its own container on narrow screens
    # instead of inflating the page width.
    body = (body.replace("<table>", '<div class="tscroll"><table>')
                .replace("</table>", "</table></div>"))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="icon" href="{FAVICON}">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{nav(active)}
<main class="wrap" id="main">
{body}
</main>
<footer><div class="wrap">
<p>Every number on this site re-derives from the run of record by
<code>build.py</code> in the repository. Genotype run of record:
<code>genotype_face_validity_seco_criterion_strictonly_prev25_span1_k4_a2floor_ncdB_constructfiltered.tsv</code>.
Mouse phenotype vocabulary: Mammalian Phenotype Ontology. Human anchors: Human Phenotype Ontology.
Human and mouse phenotype labels on this site are quoted from those two open
ontologies, each shown with its term id; they are not quotations of any
diagnostic manual.
Criterion labels on this site are paraphrases; no DSM-5-TR text is reproduced.
This resource makes no comparative claim against any other model-ranking method.</p>
<p>{ABSENCE_NOTE} {EXPAND_NOTE}</p>
</div></footer>
{OPEN_DETAILS_JS}
</body>
</html>"""


def barpair(cov, res, maxv):
    wc = max(2, round(160 * cov / maxv)) if cov else 0
    wr = max(2, round(160 * res / maxv)) if res else 0
    rows = []
    rows.append(
        f'<div class="barrow"><span class="cap">{cov:,} coverage</span>'
        + (f'<span class="bar" style="width:{wc}px"></span>' if cov else "")
        + "</div>")
    rows.append(
        f'<div class="barrow"><span class="cap">{res:,} resolution</span>'
        + (f'<span class="bar res" style="width:{wr}px"></span>' if res else "")
        + "</div>")
    return f'<div class="barbox">{"".join(rows)}</div>'


def render_full_disorder(d):
    data = json.loads((DATA / f"{d}.json").read_text())
    name, slug = data["name"], data["slug"]
    scored = [c for c in data["criteria"] if c["kind"] == "scored"]
    structural = [c for c in data["criteria"] if c["kind"] == "structural"]
    maxcov = max([c["coverage"] for c in scored] + [1])

    zeros = [c for c in scored if c.get("zero_kind")]
    gaps = [c for c in scored if c.get("gap_note")]

    body = [f'<h1>{esc(name)} <span class="abbr">{d}</span></h1>']
    body.append(
        f'<p class="lede">Which criteria of {esc(name.lower())} can be '
        'modelled in a mouse at all, which MGI genotypes come closest to each '
        'criterion, and what limitation attaches to each answer. '
        'A scope statement, not a leaderboard.</p>')

    body.append('<h2>How to read this page</h2>')
    body.append(howto_block("full"))

    body.append('<div class="tiles">'
        f'<div class="tile"><div class="n">{data["pool"]:,}</div><div class="l">MGI genotypes scored</div></div>'
        f'<div class="tile"><div class="n">{data["coverage"]:,}</div><div class="l">evidence any criterion at coverage</div></div>'
        f'<div class="tile"><div class="n">{data["resolution"]:,}</div><div class="l">evidence any criterion at resolution</div></div>'
        f'<div class="tile"><div class="n warm">{data["curated"]:,}</div><div class="l">genotypes on MGI\'s curated {d} list</div></div>'
        '</div>')

    if d == "MDD":
        body.append('<div class="notice route"><b>Pilot run.</b> '
            'MDD was scored as a pilot. Only 7 genotypes sit on its curated '
            'list, by far the smallest of the five disorders, so curated-list '
            'statements on this page divide by 7 and should be read '
            'accordingly. The other four runs (ASD, SCZ, ID, NCD) were '
            'properly powered.</div>')

    body.append(f'<div class="notice">{ABSENCE_NOTE}</div>')

    # ladder
    body.append('<h2>The criterion ladder</h2>')
    body.append('<p class="small legend">'
        f'<span><span class="dot" style="background:{FV_E}"></span>coverage: '
        'genotype carries an admitted mouse term for the criterion</span>'
        f'<span><span class="dot" style="background:{FV}"></span>resolution: '
        'the match additionally survives the stricter specificity bar</span>'
        '</p>'
        '<p class="small">Bar length is relative to the largest criterion '
        'pool on this page.</p>')
    rows = []
    for c in scored:
        ev = (f'<a class="chip ok" href="#c-{esc(c["cid"])}" title="See the '
              'admitted mouse terms and human anchors">evidenced</a>'
              if c["coverage"] else '<span class="chip ok">evidenced</span>')
        if c.get("zero_kind"):
            status = '<span class="chip zero">no admitted analog</span>'
        elif c.get("gap_note"):
            status = ev + ' <span class="chip gap">curation gap</span>'
        else:
            status = ev
        rows.append(
            "<tr>"
            f'<td class="mono">{esc(c["short"])}</td>'
            f'<td><b>{esc(c["label"])}</b><br><span class="small">{esc(c["gloss"])}</span></td>'
            f'<td>{barpair(c["coverage"], c["resolution"], maxcov)}</td>'
            f'<td class="num">{c["curated_with"]:,} of {data["curated"]}</td>'
            f"<td>{status}</td>"
            "</tr>")
    for c in structural:
        rows.append(
            "<tr>"
            f'<td class="mono">{esc(c["short"])}</td>'
            f'<td><b>{esc(c["label"])}</b></td>'
            '<td><span class="small">not genotype-scored</span></td>'
            '<td class="num"></td>'
            '<td><span class="chip struct">structural criterion</span></td>'
            "</tr>")
    body.append('<table><thead><tr><th>Code</th><th>Criterion</th>'
                '<th>Genotypes, of 32,535</th><th>Curated models with it</th>'
                '<th>Status</th></tr></thead><tbody>'
                + "".join(rows) + "</tbody></table>")
    if structural:
        body.append('<p class="small">Structural criteria (onset, duration, '
            'impairment, exclusion) are properties of a clinical course, not '
            'of a phenotype annotation. The genotype run does not score '
            'them.</p>')

    # unreachable
    if zeros:
        body.append('<h2>Unreachable criteria</h2>')
        body.append('<p>Each row is a statement about the admitted annotation '
            'vocabulary, made under the rule that absence of an annotation is '
            'not absence of a phenotype.</p>')
        for c in zeros:
            body.append(f'<div class="zero-row"><b>{esc(c["short"])} '
                f'{esc(c["label"])}: 0 of 32,535 genotypes.</b> '
                f'{esc(c["zero_note"])}</div>')

    # curation gaps
    if gaps:
        body.append('<h2>Curation gaps</h2>')
        body.append('<p>Here the mouse vocabulary exists and the catalogue '
            'uses it, but no genotype on the curated disorder list carries '
            'it. This does not say no such assay was ever run.</p>')
        for c in gaps:
            body.append(f'<div class="gap-row"><b>{esc(c["short"])} '
                f'{esc(c["label"])}.</b> {esc(c["gap_note"])}</div>')

    # drill-down
    body.append('<h2>Closest genotypes by criterion</h2>')
    body.append(f'<p class="small">Tables show the top {DISPLAY_CAP} genotypes '
        'among those evidencing the criterion at coverage, ordered by how '
        'many criteria they evidence at coverage, then at resolution, with '
        'curated models first within ties. The run of record carries no '
        'aggregate score, so none is shown. The complete ordered list for '
        f'every criterion is in <a href="/data/{d}.json">the JSON export</a>. '
        'Rankings are keyed on genotype, never on gene: face validity is '
        'evaluated per allele.</p>')
    for c in scored:
        if c["coverage"] == 0:
            continue
        ranked = data["rankings"][c["cid"]]
        shown = ranked[:DISPLAY_CAP]
        hidden = len(ranked) - len(shown)
        trs = []
        for g in shown:
            chips = []
            if g["curated"]:
                chips.append('<span class="chip cur">curated</span>')
            chips.append('<span class="chip ok">resolution</span>'
                         if g["at_resolution"] else
                         '<span class="chip cov">coverage only</span>')
            res = set(g["crits_res"])
            crit_list = " ".join(
                f"<b>{esc(s)}</b>" if s in res else esc(s)
                for s in g["crits"])
            trs.append("<tr>"
                f'<td class="mono"><a href="https://www.informatics.jax.org/accession/{esc(g["id"])}">{esc(g["id"])}</a></td>'
                f'<td><i>{esc(g["gene"])}</i></td>'
                f'<td class="num">{g["breadth"]} / {g["depth"]}</td>'
                f'<td class="crit-list">{crit_list}</td>'
                f'<td>{" ".join(chips)}</td>'
                "</tr>")
        mp = "".join(f'<span class="mp"><b>{esc(t["id"])}</b> {esc(t["label"])}</span>'
                     for t in c["mp_terms"])
        anchors = "".join(f'<span class="mp"><b>{esc(a["hpo"])}</b> {esc(a["label"])}</span>'
                          for a in c["hpo_anchors"])
        note = (f'<p class="small">Showing {len(shown)} of {len(ranked)}; '
                f'{hidden:,} more in the JSON export.</p>' if hidden > 0 else
                f'<p class="small">All {len(ranked)} genotypes shown.</p>')
        body.append(f"""<details id="c-{esc(c["cid"])}"><summary>{esc(c["short"])} {esc(c["label"])}
<span class="small">({c["coverage"]:,} at coverage, {c["resolution"]:,} at resolution)</span></summary>
<div class="inner">
{note}
<table><thead><tr><th>MGI genotype</th><th>Gene</th>
<th>Criteria evidenced (coverage / resolution)</th>
<th>Which criteria (bold also at resolution)</th><th>Status</th></tr></thead>
<tbody>{"".join(trs)}</tbody></table>
<h3>Admitted mouse terms carrying this criterion</h3>
<p>{mp if mp else '<span class="small">none admitted</span>'}</p>
<p class="small">A genotype appears above because its MGI annotations include
at least one of these terms (or an admitted descendant). Per-genotype term
attribution lives in the MGI annotation record linked from each genotype.</p>
<h3>Human phenotype anchors</h3>
<p>{anchors if anchors else '<span class="small">none</span>'}</p>
</div></details>""")

    # limitations (the absence disclaimer is stated once prominently near
    # the top of the page and again in the site-wide footer, not here)
    body.append('<h2>Limitations</h2>')
    body.append("<p>" + esc(ALLELE_NOTE) + "</p>")
    body.append('<p>Every number summarizes curated annotations, not '
        'experiments. A statement that a genotype does not evidence a '
        'criterion means the annotation record carries no admitted term for '
        'it; whether the assay was ever run is outside this catalogue. '
        'Orderings hold within one criterion of one disorder and are not '
        'comparable across disorders.</p>')

    (PUB / "disorder").mkdir(exist_ok=True)
    (PUB / "disorder" / f"{slug}.html").write_text(
        page(f"{name} | DSM-5 Mouse Map", "\n".join(body), active=d))
    print(f"wrote disorder/{slug}.html")


def render_criterion_only(d):
    data = json.loads((DATA / f"{d}.json").read_text())
    name, slug = data["name"], data["slug"]
    body = [f'<h1>{esc(name)} <span class="abbr">{d}</span></h1>']
    body.append('<div class="notice route"><b>Criterion-level entry only.</b> '
        f'{d} has been mapped at the criterion level: which symptom '
        'phenotypes have an admissible mouse analog in principle. No genotype '
        'run exists for it yet, so this page ranks nothing and names no '
        f'model. Genotype rankings comparable to the five full disorders are '
        f'future work. {EXPAND_NOTE}</div>')
    body.append('<h2>How to read this page</h2>')
    body.append(howto_block("crit"))
    body.append(f'<div class="notice">{ABSENCE_NOTE}</div>')

    body.append('<div class="tiles">'
        f'<div class="tile"><div class="n">{data["n_targets"]}</div><div class="l">human symptom phenotypes screened</div></div>'
        f'<div class="tile"><div class="n">{data["n_targets_strict"]}</div><div class="l">with at least one strict mouse pairing</div></div>'
        '</div>')

    body.append('<h2>The criterion ladder</h2>')
    body.append('<p class="small">Symptom items with their screening verdicts. '
        '"Strict pairs" counts human-to-mouse term pairings that pass the '
        'strict eligibility bar; "broad" the permissive bar. An item with no '
        'admissible pairing is named with the reason.</p>')
    rows = []
    for it in data["items"]:
        hpo = it["hpo"]
        if it["predicted"] == "not_scored":
            verdict = '<span class="chip struct">structural, not scored</span>'
            detail = ""
        elif it["n_strict"]:
            verdict = '<span class="chip ok">strict pairing</span>'
            detail = f'{it["n_strict"]} strict / {it["n_broad"]} broad'
        elif it["n_strict"] == 0 and it["n_broad"]:
            verdict = '<span class="chip gap">broad only</span>'
            detail = f'0 strict / {it["n_broad"]} broad'
        elif it["n_strict"] == 0:
            verdict = '<span class="chip zero">no eligible pairing</span>'
            detail = "0 strict / 0 broad"
        else:
            verdict = '<span class="chip zero">no admitted analog</span>'
            detail = "not screened at pair level"
        mp = "".join(f'<span class="mp"><b>{esc(t["id"])}</b> {esc(t["label"])}</span>'
                     for t in it["strict_mp"])
        rows.append("<tr>"
            f'<td class="mono">{esc(it["cid"])}</td>'
            f'<td>{esc(it["phenotype"])}'
            + (f'<br><span class="small mono">{esc(hpo)} {esc(it["hpo_label"])}</span>' if hpo else "")
            + "</td>"
            f'<td>{verdict}<br><span class="small">{detail}</span></td>'
            f"<td>{mp}</td>"
            "</tr>")
    body.append('<table><thead><tr><th>Criterion</th><th>Symptom phenotype</th>'
                '<th>Verdict</th><th>Strict mouse pairings</th></tr></thead>'
                '<tbody>' + "".join(rows) + "</tbody></table>")

    if d == "OCD":
        body.append('<div class="notice route"><b>Caveat.</b> The compulsions '
            'axis is the well-mapped pole (repetitive and grooming behavior '
            'terms). Obsession content and mental compulsions were adjudicated '
            'as having no organism-level analog: thought content is '
            'patient-reported. One distress item reaches strict eligibility '
            'only through a general anxiety proxy term and should be read as '
            'such.</div>')
    if d == "PTSD":
        body.append('<div class="notice route"><b>Reading this page.</b> '
            'Cue-locked items (conditioned fear, startle, avoidance of '
            'trauma-associated stimuli) are the well-mapped pole. Belief '
            'content items (negative beliefs about self or world, distorted '
            'self-blame) were adjudicated as having no organism-level analog, '
            'the same firewall as delusion content in schizophrenia. Note '
            'that the intrusion item does carry a strict pairing through slow '
            'extinction of fear memory; the pre-registered expectation that '
            'it would not map was refuted by the screen.</div>')

    body.append('<h2>All screened human phenotypes</h2>')
    trs = []
    for t in data["targets"]:
        mp = "".join(f'<span class="mp"><b>{esc(x["id"])}</b> {esc(x["label"])}</span>'
                     for x in t["strict_mp"])
        trs.append("<tr>"
            f'<td class="mono">{esc(t["hpo"])}</td>'
            f'<td>{esc(t["label"])}</td>'
            f'<td class="num">{t["n_strict"]}</td>'
            f'<td class="num">{t["n_broad"]}</td>'
            f"<td>{mp}</td></tr>")
    body.append(f'<p class="small">All {len(data["targets"])} screened targets '
                'shown; nothing is truncated. Full detail in '
                f'<a href="/data/{d}.json">the JSON export</a>.</p>')
    body.append('<table><thead><tr><th>HPO</th><th>Human phenotype</th>'
                '<th class="num">Strict</th><th class="num">Broad</th>'
                '<th>Strict mouse pairings</th></tr></thead><tbody>'
                + "".join(trs) + "</tbody></table>")

    (PUB / "disorder").mkdir(exist_ok=True)
    (PUB / "disorder" / f"{slug}.html").write_text(
        page(f"{name} | DSM-5 Mouse Map", "\n".join(body), active=d))
    print(f"wrote disorder/{slug}.html")


def render_index():
    cards = []
    pages = []
    for d in ORDER:
        data = json.loads((DATA / f"{d}.json").read_text())
        pages.append({"abbr": d, "name": data["name"],
                      "slug": data["slug"], "kind": "full" if d in FULL else "crit",
                      "url": f'/disorder/{data["slug"]}'})
        if d in FULL:
            zeros = sum(1 for c in data["criteria"]
                        if c["kind"] == "scored" and c.get("zero_kind"))
            zline = (f'<span class="chip zero">{zeros} unreachable</span> '
                     if zeros else "")
            pilot = ('<span class="chip struct">pilot</span> ' if d == "MDD" else "")
            cards.append(f"""<a class="card" href="/disorder/{data["slug"]}">
<h3>{esc(data["name"])}</h3><div class="sub">{d}</div>
<div class="row">{data["coverage"]:,} of {data["pool"]:,} genotypes evidence a
criterion at coverage; {data["resolution"]:,} at resolution. MGI curated list
of {data["curated"]}.</div>
<div class="row">{zline}{pilot}<span class="chip ok">genotype rankings</span></div></a>""")
        else:
            cards.append(f"""<a class="card thin" href="/disorder/{data["slug"]}">
<h3>{esc(data["name"])}</h3><div class="sub">{d}</div>
<div class="row">{data["n_targets_strict"]} of {data["n_targets"]} screened
symptom phenotypes carry a strict mouse pairing.</div>
<div class="row"><span class="chip gap">criterion level only, no genotype
rankings yet</span></div></a>""")
    pages.append({"abbr": "Methods", "name": "Methods: what counts as evidence",
                  "slug": "methods", "kind": "page", "url": "/methods",
                  "words": ["methods", "evidence", "curated", "pipeline",
                            "coverage", "resolution", "how to read"]})

    body = [f"""
<h1>Which parts of a DSM-5 diagnosis can a mouse model?</h1>
<input class="search" id="q" type="search"
 placeholder="Gene (Pten), MGI ID, or disorder"
 aria-label="Search genes, MGI genotype IDs, or disorders"
 autocomplete="off">
<div id="searchout" class="small" role="status" aria-live="polite">Searches
the 32,535 scored MGI genotypes by gene symbol or genotype ID, and the seven
disorders by name. The genotype index (about 3 MB) loads on first use.</div>
<p class="small">{ALLELE_NOTE} {EXPAND_NOTE}</p>
<p class="lede">Mouse models of psychiatric disorder at times fail to
translate to humans, in part because their scopes of inference were never
strictly assessed against the syndromic conditions they were designed for.
This site is a lookup over the 32,535 MGI mouse genotypes that carry four or
more curated mammalian phenotypes, across seven DSM-5 disorders and
counting.</p>
<p class="lede">Pick a disorder or genotype to assess which criteria can be
modelled in a mouse at all, which genotypes come closest to the criterion you
care about, and what limitation attaches to each answer. A scope statement,
not a leaderboard: this site makes no comparative claim against any other
method.</p>
<div class="notice">{ABSENCE_NOTE}</div>
<h2>Disorders</h2>
<p class="small"><b>Coverage</b>: a genotype carries an admitted mouse term
for a criterion. <b>Resolution</b>: the match also survives a stricter bar.
Full definitions under How to read, below, and on
<a href="/methods">Methods</a>.</p>
<div class="cards">{"".join(cards)}</div>
<p class="small">Genotype rankings exist for five disorders: four properly
powered runs (ASD, SCZ, ID, NCD) and one pilot (MDD, MGI curated list of 7).
OCD and PTSD are criterion-level entries. {EXPAND_NOTE}</p>
<h2>How to read this site</h2>
{howto_block("full")}
<p>Every number summarizes curated annotations, not experiments: a zero says
the annotation record carries no admitted term, not that an assay was run and
failed. Criterion labels are paraphrases written for this resource; no
DSM-5-TR text is reproduced. Intellectual disability and major neurocognitive
disorder share one genotype on their MGI curated lists; the curated lists
themselves are pairwise disjoint.</p>
{SEARCH_JS.replace("__PAGES__", json.dumps(pages))}
"""]
    (PUB / "index.html").write_text(page(
        "DSM-5 Mouse Map: mouse model mappability catalogue",
        "\n".join(body), active="index"))
    print("wrote index.html")


def render_methods():
    body = ['<h1>Methods in brief</h1>']
    body.append('<p class="lede">What each term on this site claims, and how '
        'every number is produced. Every number re-derives from the run of '
        'record by <code>build.py</code> in the repository.</p>')

    body.append('<h2>What counts as evidence</h2>')
    body.append('<p>Evidence on this site is curated annotation, never a new '
        'experiment. MGI (Mouse Genome Informatics) curates phenotype '
        'annotations for mouse genotypes using the Mammalian Phenotype (MP) '
        'Ontology. A genotype <b>evidences</b> a criterion when its '
        'annotation record includes at least one MP term admitted for that '
        'criterion, or an admitted descendant of one.</p>')
    body.append('<p>Which MP terms are admitted for a criterion is fixed '
        'before any genotype is scored. Each criterion is anchored to human '
        'phenotype (HPO) terms, each anchor is paired to candidate mouse '
        'terms, and only pairings that pass a strict eligibility bar are '
        'admitted. Every disorder page lists the admitted MP terms and HPO '
        'anchors under each criterion: click '
        '<span class="chip ok">evidenced</span> on a criterion row.</p>')
    body.append('<p><b>Coverage</b> counts genotypes with at least one '
        'admitted term for the criterion. <b>Resolution</b> counts the '
        'subset whose match also survives a stricter specificity bar. No '
        'ranking is shown without its resolution. Coverage and coverage at '
        'resolution are the face-validity readout of this catalogue; no '
        'aggregate score is shown, because the run of record carries none. '
        'Tables order genotypes by criteria evidenced at coverage, then at '
        'resolution, with curated models first within ties. If an aggregate '
        'score is added later it will be defined explicitly on this page; '
        'such a score would summarize discrimination, not face validity. '
        'Orderings hold within one criterion of one disorder and are not '
        'comparable across disorders.</p>')

    body.append('<h2>What curated means</h2>')
    body.append('<p>The <span class="chip cur">curated</span> chip marks a '
        'genotype on the disorder model list curated by MGI. We did not '
        'curate these lists and make no claim beyond quoting them.</p>')

    body.append('<h2>The runs</h2>')
    body.append('<p>Genotype rankings exist for five disorders over a pool '
        'of 32,535 MGI genotypes, each carrying four or more curated '
        'mammalian phenotype annotations. Four runs were properly powered: '
        'autism spectrum disorder, schizophrenia, intellectual disability, '
        'and major neurocognitive disorder. The fifth, major depressive '
        'disorder, was a pilot: its MGI curated list holds 7 genotypes and '
        'its curated-list statements should be read against that '
        'denominator. OCD and PTSD are mapped at the criterion level only; '
        f'no genotype run exists for them yet. {EXPAND_NOTE}</p>')

    body.append('<h2>Why per allele</h2>')
    body.append('<p>Among curated genes with three or more scored alleles, '
        'roughly nine in ten have one allele indistinguishable from '
        'background while another scores; Pten alone has 99 catalogued '
        f'alleles running from five evidenced criteria to zero. {ALLELE_NOTE}</p>')

    body.append('<h2>Unreachable criteria</h2>')
    body.append('<p>Some criteria carry no admitted mouse term at all. Each '
        'such row states its reason on the disorder page; most concern '
        'first-person reported content with no organism-level observable. '
        f'This is a statement about the admitted vocabulary. {ABSENCE_NOTE}</p>')

    body.append('<h2>Provenance</h2>')
    body.append('<p>Genotype run of record: <code>'
        'genotype_face_validity_seco_criterion_strictonly_prev25_span1_k4'
        '_a2floor_ncdB_constructfiltered.tsv</code>. Mouse phenotype '
        'vocabulary: Mammalian Phenotype Ontology. Human anchors: Human '
        'Phenotype Ontology. Phenotype labels are quoted from those two open '
        'ontologies with their term IDs. Criterion labels are paraphrases '
        'written for this resource; no DSM-5-TR text is reproduced. This '
        'resource makes no comparative claim against any other model-ranking '
        'method.</p>')

    (PUB / "methods.html").write_text(page(
        "Methods | DSM-5 Mouse Map", "\n".join(body), active="methods"))
    print("wrote methods.html")


def render_all():
    (PUB / "assets").mkdir(exist_ok=True)
    (PUB / "assets" / "style.css").write_text(css())
    for d in FULL:
        render_full_disorder(d)
    for d in CRIT_ONLY:
        render_criterion_only(d)
    render_index()
    render_methods()


if __name__ == "__main__":
    render_all()
