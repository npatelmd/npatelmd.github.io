#!/usr/bin/env python3
"""Builds the site into plain HTML. Run: python3 build.py
Edit data/publications.json and data/abstracts.json for papers; edit this file for everything else.
"""
import html, json, math, pathlib, re
import hashlib
from collections import Counter

SITE = "https://neelpatel.health"   # the custom domain; also written to CNAME for GitHub Pages
UPDATED = "2026-12-24"
UPDATED_TEXT = "December 24, 2026"
ROOT = pathlib.Path(__file__).parent
PUBS = json.loads((ROOT / "data/publications.json").read_text())
ABS = json.loads((ROOT / "data/abstracts.json").read_text())
e = html.escape

# ---------- change these when your position changes ----------
EMAIL = "npate114@uthsc.edu"
HOSPITAL = "Ascension Saint Thomas Hospital West"
STREET, CITY, STATE, ZIP = "4220 Harding Pike", "Nashville", "TN", "37205"
AFFILIATION = "University of Tennessee Health Science Center"
# Shown once, on the patient page. Set to "" after fellowship ends in June 2027.
TRAINING_NOTE = ("Dr. Patel is completing his cardiology fellowship, which runs from July 2024 to June 2027. "
                 "During this training he cares for patients together with a supervising cardiologist.")

TOPICS = [
    ("coronary", "Coronary disease and heart attack", ["Coronary and", "heart attack"]),
    ("rhythm", "Heart failure, rhythm and cardiac arrest", ["Heart failure", "and rhythm"]),
    ("valve", "Valve and structural heart disease", ["Valve and", "structural"]),
    ("vascular", "Vascular disease and pulmonary embolism", ["Vascular"]),
    ("global", "Global Burden of Disease", ["Global Burden", "of Disease"]),
    ("other", "Artificial intelligence and other topics", ["AI and other", "topics"]),
]
TNAME = {k: n for k, n, _ in TOPICS}

PROFILES = [
    ("Google Scholar", "https://scholar.google.com/citations?user=uZwVRtgAAAAJ&hl=en", "Publications and citation counts"),
    ("ORCID", "https://orcid.org/0000-0003-0738-998X", "0000-0003-0738-998X"),
    ("PubMed", "https://pubmed.ncbi.nlm.nih.gov/?term=Patel+Neel+Navinkumar%5BAuthor%5D+OR+Patel+Neel+Navinkumar%5BInvestigator%5D", "Papers indexed under his full name"),
    ("Web of Science", "https://www.webofscience.com/wos/author/record/Q-1457-2018", "Researcher ID Q-1457-2018"),
    ("Scopus", "https://www.scopus.com/authid/detail.uri?authorId=57214100896", "Author ID 57214100896"),
    ("ResearchGate", "https://www.researchgate.net/profile/Neel-Patel-96", "Research profile"),
    ("NPI Registry", "https://npiregistry.cms.hhs.gov/provider-view/1679140479", "NPI 1679140479"),
    ("Doximity", "https://www.doximity.com/pub/neel-patel-md-751c21bb", "Physician profile"),
    ("LinkedIn", "https://www.linkedin.com/in/neel-navinkumar-patel-md/", "Professional updates"),
    ("X", "https://x.com/NPatelMD", "@NPatelMD"),
]

NAV = [("/patients/", "Patient care"), ("/research/", "Research"), ("/publications/", "Publications"),
       ("/recognition/", "Recognition"),
       ("/cv/", "CV"), ("/media/", "Talks and media"), ("/contact/", "Contact")]


def ext(url, text):
    return f'<a href="{e(url)}" rel="noopener">{text}</a>'


def doi(d):
    return f"https://doi.org/{d}"


def pub_url(p):
    return doi(p["doi"]) if p.get("doi") else p.get("url")


def authors_html(p):
    a = p["authors"]
    if isinstance(a, str):
        if p["topic"] == "global":
            return e(a) + ", including <b>Neel Navinkumar Patel</b>"
        return e(a) + " (<b>Patel N</b> among the authors)"
    return ", ".join(f"<b>{e(x[1:])}</b>" if x.startswith("*") else e(x) for x in a)


def authors_text(p):
    a = p["authors"]
    return a if isinstance(a, str) else ", ".join(x.lstrip("*") for x in a)


def cite(p):
    s = str(p["year"])
    if p.get("volume"):
        s += f"; {p['volume']}"
        if p.get("issue"):
            s += f"({p['issue']})"
    if p.get("pages"):
        s += f": {p['pages']}"
    return s


def pub_li(p):
    u = pub_url(p)
    t = ext(u, e(p["title"])) if u else e(p["title"])
    links = []
    if p.get("pmid"):
        links.append(ext(f"https://pubmed.ncbi.nlm.nih.gov/{p['pmid']}/", f"PubMed {p['pmid']}"))
    if p.get("pmcid"):
        links.append(ext(f"https://pmc.ncbi.nlm.nih.gov/articles/{p['pmcid']}/", "Free full text"))
    search = " ".join([p["title"], authors_text(p), p["journal"], p["abbr"], str(p["year"]), TNAME[p["topic"]]]).lower()
    lead = "1" if p.get("position") == 1 else "0"
    return (f'<li class="pub" data-topic="{p["topic"]}" data-year="{p["year"]}" data-lead="{lead}" data-search="{e(search)}">'
            f'<h3>{t}</h3><p class="authors">{authors_html(p)}</p>'
            f'<p class="src"><i>{e(p["journal"])}</i> {e(cite(p))}{"".join(f"<span>{l}</span>" for l in links)}</p></li>')


# ---------- polar map of publications ----------
RINGS = ["2018 to 2021", "2023", "2024", "2025", "2026"]
RING_Q = ["early", "2023", "2024", "2025", "2026"]


def ring_of(y):
    return 0 if y <= 2022 else y - 2022


def polar_map():
    cnt = Counter((p["topic"], ring_of(p["year"])) for p in PUBS)
    mx = max(cnt.values())
    C, r0, step = 300, 42, 37.5

    def pt(r, deg):
        a = math.radians(deg - 90)
        return C + r * math.cos(a), C + r * math.sin(a)

    def ps(r, deg):
        return "{:.1f} {:.1f}".format(*pt(r, deg))

    out = []
    for i, (k, name, lab) in enumerate(TOPICS):
        a0, a1 = i * 60 - 30, i * 60 + 30
        for r in range(5):
            n = cnt[(k, r)]
            ri, ro = r0 + r * step, r0 + (r + 1) * step
            d = f"M{ps(ri,a0)}A{ri} {ri} 0 0 1 {ps(ri,a1)}L{ps(ro,a1)}A{ro} {ro} 0 0 0 {ps(ro,a0)}Z"
            if not n:
                out.append(f'<path class="none" d="{d}"/>')
                continue
            tx, ty = pt((ri + ro) / 2, i * 60)
            pct = round(18 + 82 * n / mx)
            label = e(f"{name}, {RINGS[r]}: {n} paper{'s' if n > 1 else ''}")
            out.append(f'<a href="/publications/?topic={k}&amp;year={RING_Q[r]}" aria-label="{label}" data-label="{label}">'
                       f'<path d="{d}" style="--p:{pct}%"/><text class="{"hot" if pct > 75 else "mid" if pct > 45 else "cool"}" x="{tx:.1f}" y="{ty:.1f}" dy=".35em">{n}</text></a>')
        lx, ly = pt(r0 + 5 * step + 34, i * 60)
        side = 0 if i in (0, 3) else (1 if i in (1, 2) else -1)
        lx -= 14 * side
        anchor = {0: "middle", 1: "start", -1: "end"}[side]
        ly -= 8 if len(lab) == 2 else 0
        out.append(f'<text class="sector" x="{lx:.0f}" y="{ly:.0f}" style="text-anchor:{anchor}">'
                   + "".join(f'<tspan x="{lx:.0f}" dy="{"1.15em" if j else 0}">{e(t)}</tspan>' for j, t in enumerate(lab)) + "</text>")
    return ('<svg class="polar" viewBox="-70 0 740 600" role="group" aria-label="Papers by topic and year. The same papers are in the publication list.">'
            + "".join(out) + f'<text class="core" x="{C}" y="{C}" dy=".35em">{len(PUBS)}</text></svg>')


# ---------- page shell ----------
PERSON = {
    "@context": "https://schema.org", "@type": "Person", "@id": SITE + "/#neel-patel",
    "name": "Neel N. Patel, MD", "givenName": "Neel", "additionalName": "Navinkumar", "familyName": "Patel",
    "honorificSuffix": "MD", "alternateName": ["Neel Navinkumar Patel", "Neel N Patel", "NN Patel"],
    "jobTitle": "Physician, Cardiovascular Medicine", "url": SITE + "/", "image": SITE + "/assets/neel-patel.jpg",
    "email": "mailto:" + EMAIL,
    "affiliation": [
        {"@type": "CollegeOrUniversity", "name": AFFILIATION},
        {"@type": "Hospital", "name": HOSPITAL,
         "address": {"@type": "PostalAddress", "streetAddress": STREET, "addressLocality": CITY,
                     "addressRegion": STATE, "postalCode": ZIP, "addressCountry": "US"}}],
    "alumniOf": [
        {"@type": "CollegeOrUniversity", "name": "B.J. Medical College, Gujarat University"},
        {"@type": "Organization", "name": "New York Medical College / Landmark Medical Center, Internal Medicine Residency"}],
    "knowsLanguage": ["en", "gu", "hi"],
    "knowsAbout": ["Cardiology", "Echocardiography", "Nuclear cardiology", "Cardiac CT",
                   "Cardiovascular outcomes research", "Artificial intelligence in medicine"],
    "identifier": [{"@type": "PropertyValue", "propertyID": "NPI", "value": "1679140479"},
                   {"@type": "PropertyValue", "propertyID": "ORCID", "value": "0000-0003-0738-998X"}],
    "description": "Physician in cardiovascular medicine and clinical researcher in cardiovascular outcomes, cardiac imaging and the safe use of artificial intelligence in cardiology.",
    "award": ["Winner, American College of Cardiology Heart Tank for the Cardiovascular Investigator, Interventional Cardiology, 2025",
              "Guardian Angel Award, Ascension Saint Thomas, 2026", "Champion, ACC Tennessee Chapter Jeopardy, 2026 (team)",
              "Dr. P.C. Shah Gold Medal, Gujarat University, 2016"],
    "hasCredential": [
        {"@type": "EducationalOccupationalCredential", "credentialCategory": "Board certification", "name": "Internal Medicine",
         "recognizedBy": {"@type": "Organization", "name": "American Board of Internal Medicine"}},
        {"@type": "EducationalOccupationalCredential", "credentialCategory": "Examination passed (testamur)", "name": "Adult Echocardiography (ASCeXAM)",
         "recognizedBy": {"@type": "Organization", "name": "National Board of Echocardiography"}},
        {"@type": "EducationalOccupationalCredential", "credentialCategory": "Examination passed (testamur)", "name": "Nuclear Cardiology",
         "recognizedBy": {"@type": "Organization", "name": "Certification Board of Nuclear Cardiology"}}],
    "memberOf": [{"@type": "Organization", "name": n} for n in (
        "American College of Cardiology", "European Society of Cardiology", "American Heart Association", "Society for Cardiovascular Angiography and Interventions")],
    "sameAs": [u for n, u, _ in PROFILES if n != "PubMed"],
}


def stamp(name):
    """Address of a style or script file with a mark that changes whenever the file does, so browsers never mix old and new."""
    return f"/assets/{name}?v={hashlib.sha256((ROOT / 'assets' / name).read_bytes()).hexdigest()[:10]}"


def page(path, title, desc, body, extra_ld=None, cls=""):
    url = SITE + path
    nav = "".join(f'<li><a href="{h}"{" aria-current=page" if h == path else ""}>{t}</a></li>' for h, t in NAV)
    ld = list(extra_ld or [])
    if path == "/":
        ld += [PERSON, {"@context": "https://schema.org", "@type": "ProfilePage", "url": url,
                        "dateModified": UPDATED, "mainEntity": {"@id": SITE + "/#neel-patel"}}]
    lds = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    robots = '<meta name="robots" content="noindex">' if path == "/404.html" else f'<link rel="canonical" href="{url}">'
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="author" content="Neel N. Patel, MD">
{robots}
<meta property="og:type" content="{'profile' if path == '/' else 'website'}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/share.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Neel N. Patel, MD, cardiovascular medicine">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@NPatelMD">
<meta name="color-scheme" content="light">
<link rel="icon" href="/assets/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/icon-180.png">
<link rel="preload" href="/assets/fonts/mona-sans-latin-wdth-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/source-serif-4-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
<meta name="theme-color" content="#0d1b2e">
<link rel="stylesheet" href="{stamp("site.css")}">
{lds}
</head>
<body class="{cls}">
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap">
<a class="brand" href="/">Neel N. Patel, MD</a>
<button class="menu" type="button" aria-expanded="false" aria-controls="nav" hidden>Menu</button>
<nav id="nav" aria-label="Main"><ul>{nav}</ul></nav>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
<div><p class="sig">Neel N. Patel, MD</p><p>Cardiovascular medicine</p></div>
<div><h2>Pages</h2><ul>{"".join(f'<li><a href="{h}">{t}</a></li>' for h, t in NAV + [("/about/", "Biography")])}</ul></div>
<div><h2>Profiles</h2><ul>{"".join(f'<li>{ext(PURL[n], "X (Twitter)" if n == "X" else n)}</li>' for n in MAIN)}</ul></div>
<div><h2>Contact</h2><ul><li><a href="mailto:{EMAIL}">{EMAIL}</a></li><li>{HOSPITAL}</li><li>{STREET}</li><li>{CITY}, {STATE} {ZIP}</li></ul></div>
<p class="fine"><span>This site gives general information. It is not medical advice, and it does not speak for any hospital or university.</span> <span>Last updated {UPDATED_TEXT}</span></p>
</div></footer>
<script src="{stamp("site.js")}" defer></script>
</body>
</html>
"""
    f = ROOT / "404.html" if path == "/404.html" else ROOT / path.strip("/") / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(doc)


def rows(items):
    """items: (when, title html, detail html)"""
    return '<dl class="rows">' + "".join(
        f"<div><dt>{w}</dt><dd><strong>{t}</strong>{f'<p>{d}</p>' if d else ''}</dd></div>" for w, t, d in items) + "</dl>"


def head(title, lede):
    return f'<div class="headband"><div class="wrap pagehead"><h1>{title}</h1><p class="lede">{lede}</p></div></div>'


def sec(id_, title, body):
    return f'<section class="wrap split" id="{id_}"><h2>{title}</h2><div>{body}</div></section>'


npub = len(PUBS)
ngbd = sum(p["topic"] == "global" for p in PUBS)
BY = {p.get("pmid"): p for p in PUBS}

STUDIES = [
    ("42264287", "Is cardiac AI ready for the clinic?",
     "A sole-author state-of-the-art review of bias, validation and rollout of AI tools in cardiology. It finds that current use has run ahead of the evidence for safety, fairness and effectiveness, and applies a framework that follows a tool from development through monitoring after launch."),
    ("38686873", "Where you live and the risk of dying from cardiac arrest",
     "Using CDC death records by US county from 2016 to 2020, this study found that cardiac arrest mortality in the most socially vulnerable counties was more than twice that in the least vulnerable: 141 against 64.8 deaths per 100,000."),
    ("39243243", "Do busier hospitals have fewer readmissions after cardiogenic shock?",
     "Among 49,558 admissions for heart attack with cardiogenic shock, 18.5% were followed by a readmission within 30 days. The rate was not linked to how many coronary stent procedures the hospital performed."),
    ("37725853", "Who has a cardiac arrest in hospital with HFpEF?",
     "In 2.9 million hospital stays of people with heart failure and a preserved ejection fraction, cardiac arrest occurred in 1.48%. Complete heart block, left bundle branch block and liver disease were the leading predictors."),
    ("41202926", "Frailty and mitral valve clip repair",
     "Among 27,062 patients treated with transcatheter edge-to-edge repair, those with high frailty had longer stays, more complications and higher in-hospital mortality than those with low frailty."),
    ("41835301", "An aortic pseudoaneurysm that ruptured into the right ventricle",
     "A first-author case report of a rupture with no earlier published report that the authors could find, from echocardiography through emergency surgical repair."),
]


def study(pmid, q, txt):
    p = BY[pmid]
    return (f'<article class="study"><h3>{ext(pub_url(p), e(q))}</h3><p>{e(txt)}</p>'
            f'<p class="src"><i>{e(p["journal"])}</i> {e(cite(p))}</p></article>')


# ---------- clinical content ----------
CONDITIONS = [
    ("coronary-disease", "Coronary artery disease and chest pain", "Narrowed heart arteries can cause chest pressure, breathlessness or a heart attack. Care combines medicines, risk factor control and, when needed, a procedure to restore blood flow."),
    ("heart-failure", "Heart failure", "The heart does not pump or fill as well as the body needs, which leads to breathlessness, swelling and tiredness. Several medicines now help people live longer and stay out of the hospital."),
    ("valve-disease", "Heart valve disease", "A valve may be too tight or may leak. Ultrasound shows how severe it is and helps decide between watching closely and repairing or replacing the valve."),
    ("rhythm", "Atrial fibrillation and other rhythm problems", "An irregular or fast heartbeat may cause palpitations, or nothing at all. Treatment aims to control symptoms and, in atrial fibrillation, to lower the risk of stroke."),
    ("prevention", "High blood pressure, cholesterol and prevention", "Treating these early lowers the chance of a heart attack or stroke. Care starts with your own risk, your family history and daily habits."),
    ("cardiomyopathy", "Hypertrophic cardiomyopathy", "The heart muscle is thicker than normal, often for inherited reasons. Imaging guides treatment, and close relatives may need testing too."),
    ("amyloidosis", "Cardiac amyloidosis", "Abnormal protein builds up in the heart and makes it stiff. It is often mistaken for other causes of heart failure, and finding it early matters because treatments exist."),
    ("cardio-oncology", "Heart care during and after cancer treatment", "Some cancer treatments can affect the heart. Checking the heart before, during and after treatment can catch problems early."),
    ("vascular", "Blood vessel disease", "Blocked leg arteries, clots and enlarged vessels are found with ultrasound or CT and treated with medicines, exercise or procedures."),
]
TESTS = [
    ("Echocardiogram", "An ultrasound of the heart. A probe is moved across your chest while you lie on your side. It shows how well the heart squeezes and how the valves open and close. It uses no radiation."),
    ("Transesophageal echocardiogram", "An ultrasound taken from inside the food pipe, which sits right behind the heart. It gives a closer view of the valves and is usually done with sedation. You will be asked not to eat or drink beforehand and will need someone to take you home."),
    ("Exercise and nuclear stress tests (SPECT or PET)", "A stress test shows how the heart responds to work, usually on a treadmill. A nuclear test adds pictures of blood flow to the heart muscle, using a small amount of radioactive tracer. If you cannot exercise, a medicine can be used instead. You may be asked to avoid caffeine beforehand."),
    ("Coronary CT angiogram", "A CT scan that shows the arteries of the heart after contrast dye is given through a vein. Tell the team about any kidney disease, pregnancy or past reaction to contrast."),
    ("Vascular ultrasound", "An ultrasound of the arteries or veins in the neck, belly, arms or legs. It looks for narrowing, blockages and clots."),
    ("Heart catheterization", "A thin tube is passed through an artery or vein, usually from the wrist, groin or neck, to measure pressures in the heart or to look at the coronary arteries with contrast dye."),
]
ADDRESS = f"<address>{HOSPITAL}<br>{STREET}<br>{CITY}, {STATE} {ZIP}</address>"

# ---------- drawings of heart tests ----------
def _pt(cx, cy, rad, deg):
    a = math.radians(deg)
    return f"{cx + rad*math.cos(a):.1f} {cy + rad*math.sin(a):.1f}"


def _wave(beat, n, x0, y0):
    """Repeat one beat (list of dx, y) n times as a polyline."""
    pts, x = [], x0
    for _ in range(n):
        for dx, y in beat:
            x += dx
            pts.append(f"{x:.1f},{y0 - y:.1f}")
    return " ".join(pts)


def art(kind):
    if kind == "echo":
        arcs = "".join(f'<path d="M{_pt(100,12,d,125)}A{d} {d} 0 0 0 {_pt(100,12,d,55)}" class="f"/>' for d in (40, 75, 110, 145))
        body = (f'<path d="M100 12L{_pt(100,12,174,125)}A174 174 0 0 0 {_pt(100,12,174,55)}Z" class="sector"/>{arcs}'
                '<path class="l" d="M104 50C80 48 62 82 58 116C54 146 62 170 82 170C92 170 97 164 97 156C99 164 106 171 118 171C138 171 146 148 143 118C140 82 126 52 104 50Z"/>'
                '<path class="l" d="M101 66C95 84 95 100 97 156"/>'
                '<path class="r" d="M58 120L73 108M96 120L82 108M97 120L114 106M143 120L126 106"/>')
    elif kind == "stress":
        grid = "".join(f'<path class="f" d="M{x} 20V180M20 {x}H180"/>' for x in range(20, 181, 20))
        beat = [(9, 0), (4, 6), (4, 0), (5, 0), (2, -5), (4, 52), (4, -16), (3, 0), (7, 2), (6, 13), (7, 0)]
        body = grid + f'<polyline class="r" points="20,112 {_wave(beat, 3, 15, 112)} 180,112"/>'
    elif kind == "nuclear":
        cols = ["#ffd166", "#ffb347", "#f98b3c", "#e85d3f", "#c23b5c", "#8b3a86", "#c23b5c", "#e85d3f", "#f98b3c", "#ffb347", "#ffd166", "#ffe29a"]
        segs = ""
        for k, c in enumerate(cols):
            a0, a1 = k * 30 - 90, k * 30 - 60
            segs += f'<path d="M{_pt(100,100,40,a0)}A40 40 0 0 1 {_pt(100,100,40,a1)}L{_pt(100,100,72,a1)}A72 72 0 0 0 {_pt(100,100,72,a0)}Z" fill="{c}"/>'
        body = f'<circle cx="100" cy="100" r="84" class="f"/><g filter="url(#soft)">{segs}</g><path class="f" d="M100 8V28M100 172V192M8 100H28M172 100H192"/>'
    elif kind == "ct":
        body = ('<path class="sector" d="M84 40C52 44 34 74 42 108C50 142 88 164 118 184C146 160 168 128 162 90C158 58 128 34 84 40Z"/>'
                '<path class="r w4" d="M98 40C100 52 106 58 112 62"/><path class="r w3" d="M112 62C124 84 126 116 120 172"/>'
                '<path class="r w3" d="M112 62C134 66 150 84 152 112"/><path class="r w3" d="M90 42C66 52 52 74 54 102C56 124 74 140 94 150"/>'
                '<path class="r" d="M121 96C134 104 140 116 142 132M123 122C112 130 104 136 98 148M143 82C146 74 152 70 158 72M58 118C68 116 76 120 82 128M118 80C106 86 98 94 94 106"/>')
    else:
        beat = [(3, 0), (5, 62), (4, 74), (6, 40), (5, 8), (3, -16), (5, -10), (4, 6), (6, 14), (7, 6), (6, 2)]
        p = _wave(beat, 3, 20, 122)
        body = ('<path class="f" d="M20 122H182M20 42H182M20 82H182M20 162H182"/>'
                f'<polygon class="fill" points="20,122 {p} 182,122"/><polyline class="l" points="20,122 {p} 182,122"/>')
    return f'<svg class="art" viewBox="0 0 200 200" aria-hidden="true">{body}</svg>'


# ---------- photographs ----------
SIZES = json.loads((ROOT / "data/photos.json").read_text())


def fig(name, cap, alt, sizes="(max-width:48rem) 92vw, 45vw", title=""):
    """A photograph, always shown whole. Row layouts use --ar so pictures in a row share one height."""
    w, h = SIZES[name]
    s = f"/assets/photos/{name}"
    t = f"<strong>{title}</strong>" if title else ""
    return (f'<figure style="--ar:{w/h:.4f}"><a class="zoom" href="{s}.webp"><img src="{s}.webp" srcset="{s}-s.webp 640w, {s}.webp {w}w" sizes="{sizes}" '
            f'width="{w}" height="{h}" alt="{alt}" loading="lazy"></a><figcaption>{t}{cap}</figcaption></figure>')


def row(*figs): return '<div class="photos">' + "".join(figs) + "</div>"


CATH = ("cathlab", "", "Dr. Patel in a sterile gown, mask and cap in the catheterization lab, beside a colleague")
STAGE = ("stage", "Presenting RAD-SAFE at the Heart Tank Tournament of Champions. ACC.26, New Orleans, March 2026.", "Dr. Patel at the podium at ACC.26 with the RAD-SAFE title slide on the screen behind him")
TCT = ("tct", "Presenting on frailty in surgical aortic valve replacement. TCT 2022, Boston.", "Dr. Patel presenting at a research station at the TCT 2022 conference")
FINAL = ("finalists", "On stage at the Heart Tank Tournament of Champions. ACC.26, New Orleans.", "Heart Tank participants, Dr. Patel among them, on stage at ACC.26")
JEOP = ("jeopardy", "With the winning team at the ACC Tennessee Chapter meeting, 2026.", "Dr. Patel, right, with two colleagues in front of the ACC Tennessee Chapter screen")
ANGEL = ("angel", "With the Guardian Angel certificate. Ascension Saint Thomas, 2026.", "Dr. Patel in a white coat holding the Guardian Angel certificate with a colleague")

TESTS_HOME = [("echo", "echocardiogram", "Echocardiography", "Heart ultrasound, from the chest and from the esophagus"),
              ("stress", "exercise-and-nuclear-stress-tests", "Stress testing", "How the heart responds to exercise"),
              ("nuclear", "exercise-and-nuclear-stress-tests", "Nuclear imaging", "Blood flow to the heart muscle, with SPECT and PET"),
              ("ct", "coronary-ct-angiogram", "Coronary CT", "The heart arteries in detail, without a catheter"),
              ("vascular", "vascular-ultrasound", "Vascular imaging", "Blood flow in the neck, belly, arms and legs")]


MAIN = ["Google Scholar", "ResearchGate", "LinkedIn", "X"]
PURL = {n: u for n, u, _ in PROFILES}


def profile_links(cls):
    return f'<ul class="{cls}">' + "".join(f'<li>{ext(PURL[n], "X (Twitter)" if n == "X" else n)}</li>' for n in MAIN) + "</ul>"


def more(href, text): return f'<p class="more"><a href="{href}">{text}</a></p>'


# ---------- home ----------
f1, f2, f3 = STUDIES[0], STUDIES[1], STUDIES[3]


def talk(kind, when, url, t, d):
    return f'<li><a href="{url}" rel="noopener"><span class="kind">{kind}</span><strong>{t}</strong><span class="what">{d}</span><span class="when">{when}</span></a></li>'


home = f"""
<section class="hero">
<div class="who">
<h1>Neel N. Patel, MD</h1>
<p class="lede">Physician in cardiovascular medicine, clinical researcher and teacher.</p>
<p class="acts"><a class="btn" href="/patients/">Patient care</a><a class="btn alt" href="/research/">Research</a></p>
{profile_links("social")}
</div>
<picture><source srcset="/assets/portrait.webp" type="image/webp"><img src="/assets/portrait.jpg" width="1200" height="1680" alt="Portrait of Dr. Neel Patel in a navy suit and blue tie" fetchpriority="high"></picture>
</section>

<section class="wrap" aria-label="At a glance"><dl class="facts">
<div><dt>Board certified</dt><dd>Internal medicine, American Board of Internal Medicine</dd></div>
<div><dt>Imaging board exams passed</dt><dd>Adult echocardiography and nuclear cardiology</dd></div>
<div><dt>Editorial role</dt><dd>Associate Editor, <i>European Heart Journal Open</i>, 2027 to 2029</dd></div>
<div><dt>Languages</dt><dd>English, Gujarati and Hindi</dd></div>
</dl></section>

<section class="care"><div class="wrap">
{fig(*CATH, sizes="(max-width:60rem) 92vw, 38vw")}
<div><h2>Patient care</h2>
<p class="big">Dr. Patel cares for people with heart and blood vessel disease in the hospital, the cardiac intensive care unit and the clinic, from prevention through treatment.</p>
<ul>{"".join(f'<li><a href="/patients/#{i}">{t}</a></li>' for i, t, _ in CONDITIONS)}</ul>
{more("/patients/", "Conditions, tests and how to see Dr. Patel")}</div>
</div></section>

<section class="reads"><svg width="0" height="0" aria-hidden="true" style="position:absolute"><filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5"/></filter></svg><div class="wrap"><h2>Heart tests he performs and reads</h2>
<ul>{"".join(f'<li><a href="/patients/#{a}">{art(k)}<strong>{t}</strong><span>{d}</span></a></li>' for k, a, t, d in TESTS_HOME)}</ul></div></section>

<section class="work"><div class="wrap">
<header><h2>Research</h2><div><p class="big">He uses national data to learn who does well after heart disease and heart procedures, who does not, and why. He also studies how to make artificial intelligence safe for patients.</p>
<p class="links2">{more("/research/", "About his research").replace("p>", "span>").replace("<p", "<span")}{more("/publications/", f"All {npub} publications").replace("p>", "span>").replace("<p", "<span")}</p></div></header>
<div class="papers">{study(*f1)}{study(*f2)}{study(*f3)}</div>
</div></section>

<section class="usedby"><div class="wrap">
<header><h2>Where his research has been used</h2>{more("/recognition/", "Recognition and impact")}</header>
<ul>
<li><strong>{ext("https://doi.org/10.1161/CIR.0000000000001412", "American Heart Association")}</strong><p>The 2026 Heart Disease and Stroke Statistics cite two of his studies, on cardiac arrest and on congenital heart disease.</p></li>
<li><strong>{ext("https://doi.org/10.1186/s40560-025-00791-1", "Japanese Circulation Society")}</strong><p>A 2025 expert consensus on cardiogenic shock lists his study among its evidence.</p></li>
<li><strong>{ext("https://doi.org/10.1161/JAHA.125.043469", "Community CPR planning")}</strong><p>An NIH-funded study cites his findings in support of its method for locating neighborhoods that most need CPR training.</p></li>
</ul></div></section>

<section class="stagebox"><div class="wrap">
{fig(*STAGE, sizes="(max-width:60rem) 92vw, 60vw")}
<div><h2>RAD-SAFE</h2>
<p class="big">A low-cost, real-time radiation safety bundle for the cardiac catheterization lab. It won the American College of Cardiology's Heart Tank for interventional cardiology in December 2025.</p>
{more("/research/#innovation", "About the project")}</div></div></section>

<section class="media"><div class="wrap">
<header><h2>Talks and media</h2>{more("/media/", "All talks, photographs and news")}</header>
<ul>
{talk("Video", "December 2025", "https://youtu.be/YvjEfLMvYo0", "Winning pitch at the ACC Heart Tank", "RAD-SAFE, a radiation safety bundle for the cath lab")}
{talk("Podcast", "September 2025", "https://www.cardionerds.com/426-case-report-a-ruptured-saccular-aortic-aneurysm-into-the-right-ventricle-university-of-tennessee-nashville/", "CardioNerds episode 426", "An aortic aneurysm that ruptured into the right ventricle")}
{talk("Video", "March 2025", "https://youtu.be/cJWLCds-bfU", "Reading the ECG with AI", "Interview with Dr. Antonius Büscher for the ACC")}
</ul></div></section>

<section class="honors"><div class="wrap">
<header><h2>Recognition</h2>{more("/recognition/#awards", "Awards and roles")}</header>
{row(fig(ANGEL[0], "Ascension Saint Thomas, 2026. Patients and their loved ones use this award to honor a caregiver.", ANGEL[2], title="Guardian Angel Award"),
     fig(JEOP[0], "ACC Tennessee Chapter, 2026. Team member.", JEOP[2], title="Jeopardy champion"),
     fig(FINAL[0], "American College of Cardiology. Winner in interventional cardiology, 2025, and finalist in the Tournament of Champions at ACC.26.", FINAL[2], title="Heart Tank for the Cardiovascular Investigator"))}
</div></section>

<section class="path"><div class="wrap">
<header><h2>Training</h2>{more("/cv/", "Full CV and PDF")}</header>
<ol>
<li><span>2014 to 2020</span><strong>Medical school</strong>B.J. Medical College, Gujarat University, Ahmedabad</li>
<li><span>2021 to 2024</span><strong>Internal medicine residency</strong>New York Medical College at Landmark Medical Center</li>
<li><span>2024 to 2027</span><strong>Cardiovascular disease fellowship</strong>University of Tennessee Health Science Center, Nashville</li>
</ol></div></section>

<section class="reach"><div class="wrap"><h2>Contact</h2>
<div><h3>Patients</h3>{ADDRESS}{more("/patients/#visit", "How to arrange a visit")}</div>
<div><h3>Research, editorial and speaking</h3><p><a href="mailto:{EMAIL}">{EMAIL}</a></p>{more("/contact/", "Contact details and all profiles")}</div>
</div></section>
"""
page("/", "Neel N. Patel, MD | Cardiovascular Medicine",
     "Neel N. Patel, MD, is a physician in cardiovascular medicine. Conditions he cares for, heart tests and imaging, where he practices, training, research and contact.", home, cls="home")

# ---------- patient guides ----------
def bullets(*x): return "<ul>" + "".join(f"<li>{i}</li>" for i in x) + "</ul>"


def urgent(t): return f'<div class="wrap"><p class="urgent">{t}</p></div>'


def log(cols, n):
    return ('<div class="logbox"><table class="log"><thead><tr>' + "".join(f"<th scope='col'>{c}</th>" for c in cols) + "</tr></thead><tbody>"
            + ("<tr>" + "<td></td>" * len(cols) + "</tr>") * n + '</tbody></table></div><p class="noprint"><button type="button" class="print" hidden>Print this page</button></p>')


AHA_BP = ("Understanding blood pressure readings, American Heart Association", "https://www.heart.org/en/health-topics/high-blood-pressure/understanding-blood-pressure-readings")
AHA_HOME = ("Monitoring your blood pressure at home, American Heart Association", "https://www.heart.org/en/health-topics/high-blood-pressure/understanding-blood-pressure-readings/monitoring-your-blood-pressure-at-home")
AHA_911 = ("Heart attack and stroke symptoms, American Heart Association", "https://www.heart.org/en/about-us/heart-attack-and-stroke-symptoms")
AHA_EF = ("Ejection fraction, American Heart Association", "https://www.heart.org/en/health-topics/heart-failure/diagnosing-heart-failure/ejection-fraction-heart-failure-measurement")
BHF_ECHO = ("How to read an echocardiogram report, British Heart Foundation", "https://www.bhf.org.uk/informationsupport/heart-matters-magazine/medical/ask-the-experts/how-to-read-an-echocardiogram-report")
AHA_HF = ("Managing heart failure symptoms, American Heart Association", "https://www.heart.org/en/health-topics/heart-failure/warning-signs-of-heart-failure/managing-heart-failure-symptoms")
ML_HF = ("Heart failure: home monitoring, MedlinePlus", "https://medlineplus.gov/ency/patientinstructions/000113.htm")
ML_ST = ("Stress tests, MedlinePlus", "https://medlineplus.gov/lab-tests/stress-tests/")
ASNC = ("Cardiac PET stress test patient instructions, American Society of Nuclear Cardiology", "https://www.asnc.org/wp-content/uploads/2024/07/Cardiac-PET-Launch-Kit_Cardiac-PET-Stress-Test-Patient-Instructions.pdf")
NHLBI_AF = ("Atrial fibrillation, National Heart, Lung, and Blood Institute", "https://www.nhlbi.nih.gov/health/atrial-fibrillation")
AHA_AF = ("FAQ about AFib, American Heart Association", "https://www.heart.org/en/-/media/Files/Health-Topics/Atrial-Fibrillation/FAQ-About-AFib.pdf")
BT = ("Patient page on blood thinners, National Library of Medicine", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8208521")

DISCLAIMER = ("<strong>For information only. This is not medical advice.</strong> It does not diagnose or treat any condition, and reading it does not make you a patient of Dr. Patel. "
              "Always follow the advice of your own care team. In an emergency, call 911.")

GUIDES = [
    ("warning-signs", "Heart attack and stroke: when to call 911", "The signs to know, and what to do in the first minutes.",
     "<strong>If you think it might be a heart attack or stroke, call 911 now.</strong> Do not drive yourself, and do not wait to see if it passes.", [
        ("Signs of a heart attack", bullets("Pressure, squeezing, fullness or pain in the center of the chest that lasts more than a few minutes, or goes away and comes back", "Pain or discomfort in one or both arms, the back, neck, jaw or stomach", "Shortness of breath, with or without chest discomfort", "A cold sweat, nausea or lightheadedness")
         + "<p>Not everyone has severe chest pain. Shortness of breath, nausea or unusual tiredness may be the main sign, so take new symptoms seriously.</p>"),
        ("Signs of a stroke", bullets("<strong>Face:</strong> one side droops or feels numb. Ask the person to smile.", "<strong>Arms:</strong> one arm is weak or drifts down when both are raised", "<strong>Speech:</strong> words are slurred, or the person cannot repeat a simple sentence", "<strong>Time:</strong> call 911, even if the signs go away, and note when they began")),
        ("If someone collapses", "<p>If a person does not respond and is not breathing normally, their heart may have stopped. Call 911, start CPR by pushing hard and fast in the center of the chest, and send someone for an AED. The 911 operator can talk you through it.</p>"),
        ("While you wait for the ambulance", bullets("Unlock the front door", "Gather your medicine list and tell the crew about blood thinners and allergies", "Take aspirin only if the 911 operator or a clinician tells you to. It can be harmful in some strokes."))],
     [AHA_911]),
    ("echo-report", "Understanding your echo report", "What the common words and numbers mean, and what to ask about them.", "", [
        ("Start with this", "<p>An echo report is written for clinicians, and many results come with long lists of measurements. One number rarely tells the whole story. The person who ordered the test can explain what it means for you.</p>"),
        ("Ejection fraction (EF)", "<p>This is the share of blood the main pumping chamber pushes out with each beat. No heart pushes out 100 percent.</p>" + bullets("<strong>About 50 to 70 percent:</strong> usually normal", "<strong>41 to 49 percent:</strong> a little lower than normal", "<strong>40 percent or lower:</strong> the heart is pumping less than it should, and treatment can often help")
         + "<p>Small changes between tests can come from the measurement itself. You can also have heart failure with a normal EF.</p>"),
        ("Valve words", bullets("<strong>Regurgitation</strong> means a valve leaks. Trace or mild leaks are common and usually not a cause for concern.", "<strong>Stenosis</strong> means a valve is narrowed", "<strong>Mild, moderate, severe</strong> describe how much. Moderate and severe findings need a follow-up plan.")),
        ("Other common phrases", bullets("<strong>Left ventricular hypertrophy:</strong> the main pumping chamber has thicker walls, often from high blood pressure", "<strong>Diastolic dysfunction:</strong> the heart is stiffer when it relaxes and fills", "<strong>Wall motion abnormality:</strong> one area moves less than the rest, sometimes from a past heart attack", "<strong>Technically difficult study:</strong> the pictures were hard to get. It does not mean something is wrong with your heart.")),
        ("Questions to ask", bullets("Is anything on this report new, or changed since my last one?", "Does it explain my symptoms?", "Do I need treatment, another test or a repeat echo? When?"))],
     [AHA_EF, BHF_ECHO]),
    ("stress-test", "Getting ready for a stress test", "How to prepare for a treadmill, nuclear or PET stress test.", "", [
        ("Follow your lab's sheet first", "<p>Labs differ on food, caffeine and medicines. If your instructions say something different from this page, follow your instructions. Call if anything is unclear, because the wrong preparation can mean a repeat visit.</p>"),
        ("Before the test", bullets("<strong>Caffeine:</strong> many labs ask you to avoid it for 12 to 24 hours before a nuclear or PET test. That includes coffee, tea, soda, energy drinks, chocolate, decaf, and some headache medicines.", "<strong>Food:</strong> you will usually be asked not to eat for a few hours", "<strong>Smoking:</strong> do not smoke or use nicotine for at least a few hours", "<strong>Clothes:</strong> wear a loose top and walking shoes")),
        ("Ask about your medicines", "<p>Do not stop any medicine on your own. Ask ahead of time about:</p>" + bullets("Heart and blood pressure medicines, including beta blockers and nitrates", "Diabetes medicines and insulin, since you may not be eating", "Asthma or lung medicines, including theophylline. Bring your inhaler.", "Dipyridamole")),
        ("Tell the team before you start", bullets("If you are or could be pregnant, or are breastfeeding", "If you have asthma or COPD", "If you have had chest pain at rest, or new symptoms since the test was ordered", "If you cannot walk on a treadmill. A medicine can be used instead.")),
        ("During and after", "<p>The team watches your heart tracing and blood pressure the whole time. The medicine used in place of exercise can cause flushing, shortness of breath, chest discomfort or nausea, which usually pass quickly. Tell the team right away about any symptom. You can usually eat, drink and return to normal activity afterward.</p><p>A normal result is reassuring, but it does not rule out all heart disease. If symptoms return, call.</p>")],
     [ML_ST, ASNC]),
    ("home-blood-pressure", "Checking your blood pressure at home", "How to get a reading you can trust, what the numbers mean, and a log to print.",
     "<strong>Higher than 180 on top or 120 on the bottom?</strong> If you also have chest pain, shortness of breath, back pain, numbness, weakness, a change in vision or trouble speaking, call 911. If you feel well, wait five minutes and check again. If it is still that high, contact your care team right away.<br><br><strong>Pregnant, or gave birth in the past six weeks?</strong> The limits are lower. At 160/110 or higher, call your maternity team immediately, even if you feel well. At 140/90 or higher, call them the same day. At either level, call 911 if you also have a severe headache, a change in vision, belly or chest pain, marked swelling or shortness of breath.", [
        ("Choose the right cuff", bullets("Use an automatic monitor with a cuff for the upper arm. Wrist and finger monitors are less reliable.", "Measure around your upper arm and buy the cuff size that fits. The wrong size gives a wrong reading.", "Look for a tested model at " + ext("https://www.validatebp.org/", "validatebp.org"), "Bring it to a visit about once a year to compare it with the office monitor")),
        ("Take the reading", "<ol><li>For 30 minutes before, avoid caffeine, smoking and exercise. Use the bathroom.</li><li>Sit with your back supported, feet flat and legs uncrossed. Rest quietly for five minutes.</li><li>Put the cuff on bare skin, with your arm resting on a table at heart level.</li><li>Do not talk or use your phone.</li><li>Take two readings, one minute apart, and write both down.</li></ol><p>Check at the same times each day. Your care team can tell you how often.</p>"),
        ("What the numbers mean", '<div class="logbox"><table><thead><tr><th scope="col">Category</th><th scope="col">Top number</th><th scope="col">Bottom number</th></tr></thead><tbody><tr><td>Normal</td><td>Below 120</td><td>and below 80</td></tr><tr><td>Elevated</td><td>120 to 129</td><td>and below 80</td></tr><tr><td>High, stage 1</td><td>130 to 139</td><td>or 80 to 89</td></tr><tr><td>High, stage 2</td><td>140 or higher</td><td>or 90 or higher</td></tr></tbody></table></div><p>One high reading is not a diagnosis. The pattern over days matters most. These numbers are for adults who are not pregnant.</p>'
         "<p>Do not stop or change a medicine because of a home reading. Call if your numbers stay above your goal, or if you feel dizzy or faint with low numbers.</p>"),
        ("Your log", log(["Date", "Morning 1", "Morning 2", "Evening 1", "Evening 2"], 7))],
     [AHA_BP, AHA_HOME, ("Blood pressure categories in pregnancy, American Heart Association", "https://www.heart.org/-/media/GRFW-Files/Know-Your-Risk/Maternal-Health/Pregnancy_Blood_Pressure_Categories.pdf?sc_lang=en")]),
    ("heart-failure", "Living with heart failure day to day", "Daily weights, what to watch for, and when to call.",
     "<strong>Call 911</strong> for severe trouble breathing, chest pain, fainting, pink foamy spit, or new confusion.", [
        ("Weigh yourself every morning", "<p>Weight can rise from extra fluid before you feel any different. Use the same scale each morning, after using the bathroom, before eating, in similar clothes. Write it down.</p>"),
        ("Call your care team the same day if", bullets("You gain more than 2 to 3 pounds in a day, or more than 5 pounds in a week. Your team may give you a different number.", "Your feet, ankles, legs or belly swell more", "You are more short of breath, or need more pillows to sleep", "You are much more tired, or have a cough that will not go away", "You feel dizzy, or your heartbeat is very fast, very slow or irregular", "You are vomiting, have diarrhea, or cannot eat or drink. Some medicines may need to be adjusted.")),
        ("Every day", bullets("Take your medicines, even when you feel well. Do not stop one without asking.", "Limit salt. Most of it comes from packaged and restaurant food, so check labels.", "Limit fluids only if your team tells you to, and to the amount they give you", "Stay active in the way your team recommends. Ask about cardiac rehab.")),
        ("Ask before you take", bullets("Ibuprofen, naproxen and similar pain relievers. They can make the body hold fluid.", "Cold medicines with a decongestant", "Salt substitutes, which often contain potassium", "Herbal products and supplements")),
        ("Your log", log(["Date", "Weight", "Blood pressure", "Swelling or breathing", "Notes"], 7))],
     [AHA_HF, ML_HF, ("Avoiding medicines that make heart failure worse, Kaiser Permanente", "https://healthy.kaiserpermanente.org/health-wellness/health-encyclopedia/he.heart-failure-avoiding-medicines-that-make-symptoms-worse.zp4024")]),
    ("atrial-fibrillation", "Atrial fibrillation and preventing stroke", "What AFib is, why stroke matters, and living with a blood thinner.",
     "<strong>Call 911</strong> for face drooping, arm weakness, trouble speaking, chest pain, fainting, a serious fall or a blow to the head while on a blood thinner, or bleeding that will not stop.", [
        ("What it is", "<p>In atrial fibrillation, or AFib, the upper chambers of the heart quiver instead of beating in rhythm. Some people feel fluttering, a racing heart, tiredness or lightheadedness. Others feel nothing.</p>"),
        ("Why stroke matters", "<p>Blood can pool in the heart and form a clot, which can travel to the brain. AFib can raise the risk of stroke up to five times. Your own risk depends on your age and health, including high blood pressure, diabetes, heart failure and past stroke. AFib that comes and goes can still cause a stroke.</p>"),
        ("If you take a blood thinner", bullets("Take it exactly as prescribed. Missing doses leaves you unprotected.", "Do not stop it, even for a procedure, unless the clinician who manages it tells you how", "Refill it before you run out", "Tell every doctor, dentist and pharmacist that you take it", "Ask before taking aspirin, ibuprofen, naproxen or supplements")),
        ("Call your care team for", bullets("Black or bloody stools, or red or brown urine. If you also feel weak or faint, call 911.", "Nosebleeds or bleeding gums that keep coming back", "Large bruises you cannot explain", "A heartbeat that stays fast, or symptoms that are getting worse")),
        ("What else helps", bullets("Control blood pressure", "Ask about a sleep apnea test if you snore or wake up tired", "Cut back on alcohol", "Stay active and work toward a healthy weight")),
        ("Questions to ask", bullets("What is my risk of stroke, and do I need a blood thinner?", "Is the goal to control my heart rate, or my rhythm?", "Would a procedure such as an ablation help me?"))],
     [NHLBI_AF, AHA_AF, BT]),
]

for slug, t, sub, alert, parts, srcs in GUIDES:
    body = head(t, sub) + (urgent(alert) if alert else "") + f'<div class="wrap"><p class="disclaimer">{DISCLAIMER}</p></div>' + "".join(sec(re.sub("[^a-z]+", "-", h.lower()).strip("-"), h, b) for h, b in parts) + \
        sec("sources", "Sources", '<ul class="plain">' + "".join(f"<li>{ext(u, n)}</li>" for n, u in srcs) + "</ul>") + \
        sec("more", "More guides", '<ul class="plain">' + "".join(f'<li><a href="/patients/{g[0]}/">{g[1]}</a></li>' for g in GUIDES if g[0] != slug) + '</ul>' + more("/patients/", "Patient care"))
    page(f"/patients/{slug}/", f"{t} | Neel N. Patel, MD", sub + " A plain-language guide for patients.", body,
         [{"@context": "https://schema.org", "@type": "MedicalWebPage", "name": t, "description": sub, "url": f"{SITE}/patients/{slug}/", "dateModified": UPDATED,
           "audience": {"@type": "PeopleAudience", "audienceType": "Patient"}, "publisher": {"@id": SITE + "/#neel-patel"}}])

# ---------- patients ----------
patients = head("Patient care", "Conditions Dr. Patel cares for, what heart tests involve, and how to see him.") + \
    '<div class="wrap"><p class="urgent"><strong>Chest pain, trouble breathing, fainting, or sudden weakness on one side?</strong> Call 911 now. Do not use this website or email for an emergency.</p></div>' + \
    sec("about", "About Dr. Patel", f"""<div class="beside"><div>
<p>Dr. Patel is a physician in cardiovascular medicine and is board certified in internal medicine. He sees patients in the hospital, in the cardiac intensive care unit and in the cardiology clinic.</p>
{f"<p>{TRAINING_NOTE}</p>" if TRAINING_NOTE else ""}
<p>He speaks English, Gujarati and Hindi.</p>
<p>He received the Guardian Angel Award at Ascension Saint Thomas in 2026. The program lets patients and their loved ones honor a caregiver who made a difference.</p></div>{fig("whitecoat", "", "Dr. Patel in a white coat", sizes="(max-width:48rem) 92vw, 26vw")}</div>""") + \
    sec("guides", "Guides for patients", '<ul class="guides">' + "".join(f'<li><a href="/patients/{g[0]}/"><strong>{g[1]}</strong><span>{g[2]}</span></a></li>' for g in GUIDES) + f'</ul><p class="disclaimer">{DISCLAIMER}</p>') + \
    sec("conditions", "Conditions", "".join(f'<h3 id="{i}">{t}</h3><p>{d}</p>' for i, t, d in CONDITIONS)) + \
    sec("tests", "Heart tests", '<div class="tests">' + "".join(f'<details id="{re.sub("[^a-z]+", "-", t.lower().split(" (")[0]).strip("-")}"><summary>{t}</summary><p>{d}</p></details>' for t, d in TESTS)
        + "</div><p>These are general descriptions. Follow the instructions your own care team gives you, since they may differ.</p>" + row(fig(*CATH), fig("procedure", "", "Dr. Patel and a colleague in sterile gowns during a catheter procedure"), fig("apron", "", "Dr. Patel in a mask, cap and orange lead apron"))) + \
    sec("visit", "Seeing Dr. Patel", f"""
<p>He practices at:</p>
{ADDRESS}
<p><a href="https://www.google.com/maps/search/?api=1&amp;query={HOSPITAL.replace(' ', '+')}+{STREET.replace(' ', '+')}+{CITY}" rel="noopener">Open in Google Maps</a></p>
<p>Appointments, test results, refills and medical questions go through the hospital or your clinic, by phone or patient portal. Please do not email health information. Email is not private enough for it, and messages may not be read in time.</p>
<h3>What to bring</h3>
<ul><li>A list of your medicines and doses, or the bottles themselves</li><li>Results of past heart tests, and the names of doctors who treated you</li><li>Home blood pressure readings, if you keep them</li><li>Your questions, written down with the most important first</li></ul>""") + \
    sec("learn", "Trusted places to read more", '<ul class="plain">' + "".join(f"<li>{ext(u, t)}<br>{d}</li>" for t, u, d in [
        ("CardioSmart", "https://www.cardiosmart.org/", "Patient guides from the American College of Cardiology"),
        ("American Heart Association", "https://www.heart.org/", "Heart conditions, warning signs and healthy living"),
        ("MedlinePlus", "https://medlineplus.gov/", "Tests and medicines, from the National Library of Medicine")]) + "</ul>")
page("/patients/", "Patient Care | Neel N. Patel, MD, Cardiovascular Medicine",
     f"Heart conditions Dr. Neel Patel cares for, what heart tests involve, and how to see him at {HOSPITAL} in {CITY}. English, Gujarati, Hindi.", patients)

# ---------- research ----------
EDITORIALS = [
    ("Moving the Goalposts to Improve Postdischarge Outcome for Patients With Cardiogenic Shock and Acute MI", "Metkus TS. <i>JACC: Heart Failure</i> 2024; 12(12): 2098-2100", "10.1016/j.jchf.2024.09.007", "39243243"),
    ("Myocardial Infarction and Multivessel Disease: Complete Revascularization at the Right Time", "Stankovic G. <i>Journal of the Society for Cardiovascular Angiography &amp; Interventions</i> 2025; 4(1): 102512", "10.1016/j.jscai.2024.102512", "40061411"),
    ("Revascularization for CLI - What do we have to stand on?", "Caputo RP. <i>Cardiovascular Revascularization Medicine</i> 2025; 75: 116-117", "10.1016/j.carrev.2025.04.011", "40087129"),
    ("The Impact of COVID-19 Pandemic on Acute Myocardial Infarction Outcomes: A Call for Preparedness for a New Pandemic", "Park JH. <i>Korean Circulation Journal</i> 2024; 54(11): 724-725", "10.4070/kcj.2024.0224", "39175340"),
    ("Type 2 Myocardial Infarction: Another Hidden Cause of Mortality During the COVID-19 Pandemic", "Cho EJ, Byeon K, Jeong YH. <i>Korean Circulation Journal</i> 2023; 53(12): 840-842", "10.4070/kcj.2023.0287", "37880873"),
    ("The HFpEF Electrical Pathway Less Traveled?", "Arunthamakun J, Patel PJ, Ravichandran AK. <i>The American Journal of Cardiology</i> 2023; 207: 497-498", "10.1016/j.amjcard.2023.09.004", "37725853"),
]
research = head("Research", "Dr. Patel uses national hospital, mortality and spending data to find out who does well after heart disease and heart procedures, who does not, and why. He also studies what it takes for artificial intelligence to be safe in cardiology.") + \
    f"""<section class="band"><div class="wrap mapgrid"><div>
<h2>{npub} papers by topic and year</h2>
<p>This map borrows the bull's-eye plot that cardiologists use to read heart scans. Each wedge is a topic. The rings run from 2018 to 2021 at the center out to 2026 at the edge, and stronger color means more papers.</p>
<p class="readout" aria-live="polite">Choose a segment to see those papers.</p>
<p><a href="/publications/">See the full list</a></p>
</div>{polar_map()}</div></section>""" + \
    f'<section class="wrap split"><h2>Selected studies</h2><div class="studies">{"".join(study(*s) for s in STUDIES)}</div></section>' + \
    sec("themes", "Areas of work", f"""
<h3>Outcomes after heart procedures and heart attack</h3>
<p>Valve replacement and repair, coronary stenting and bypass, readmissions, frailty, and cardiogenic shock. Many of these studies use the National Inpatient Sample and the Nationwide Readmissions Database.</p>
<h3>Differences in care and survival</h3>
<p>How county-level social vulnerability, sex, race and region relate to deaths from cardiac arrest and heart attack.</p>
<h3>Artificial intelligence in cardiology</h3>
<p>Bias, external validation and monitoring of clinical AI. He has also submitted public comments to the FDA on medical device policy, listed below.</p>
<h3>Global Burden of Disease Study</h3>
<p>Dr. Patel is a Senior Collaborator with the study, led by the Institute for Health Metrics and Evaluation at the University of Washington, and a co-author on <a href="/publications/?topic=global">{ngbd} of its GBD 2023 papers</a>, including the reports on heart failure and LDL cholesterol.</p>""") + \
    sec("now", "Current studies", rows([
        ("Since March 2026", "Pericarditis after robotic minimally invasive coronary bypass", "Principal investigator. Single-center study, University of Tennessee Health Science Center."),
        ("Since February 2026", "Coronary Microvascular Disease Registry", "Sub-investigator. MedStar Cardiovascular Research Network."),
        ("Since September 2026", "Nurse and cardiology fellow communication on the teaching service", "Project lead. Quality improvement project at Ascension Saint Thomas Hospital West, with Timir K. Paul, MD."),
    ])) + \
    sec("innovation", "RAD-SAFE", "<p>RAD-SAFE is a proposal for a low-cost, real-time radiation safety bundle for the cardiac catheterization lab. It won the American College of Cardiology's Heart Tank competition for interventional cardiology in December 2025. Dr. Patel then presented it as a finalist in the Heart Tank Tournament of Champions at ACC.26 in New Orleans.</p><p>"
        + ext("https://youtu.be/YvjEfLMvYo0", "Watch the Heart Tank session") + "</p>" + row(fig(*STAGE))) + \
    sec("editorials", "Use by others", '<p>Medical societies and other researchers have cited this work, and journals have published editorials about it. <a href="/recognition/">Recognition and impact</a></p>') + \
    sec("policy", "Public comments to the FDA", rows([
        ("November 2026", ext("https://www.regulations.gov/comment/FDA-2012-N-1021-0112", "Proposed device guidances for fiscal year 2027"), "Center for Devices and Radiological Health. Docket FDA-2012-N-1021."),
        ("October 2026", ext("https://www.regulations.gov/comment/FDA-2026-N-7874-0406", "Regulation of generative AI-enabled medical devices"), "Center for Devices and Radiological Health. Docket FDA-2026-N-7874."),
    ])) + \
    sec("collab", "Working together", '<p>Dr. Patel welcomes collaboration on outcomes research, cardiac imaging, clinical AI evaluation and systematic reviews. <a href="/contact/">Get in touch</a>.</p>')
page("/research/", "Research | Neel N. Patel, MD",
     "Cardiovascular outcomes research, health disparities, AI in cardiology and Global Burden of Disease work by Neel N. Patel, MD, with plain-language summaries.", research)

# ---------- publications ----------
years = sorted({p["year"] for p in PUBS}, reverse=True)
groups = "".join(f'<section class="yr"><h2>{y}</h2><ol class="pubs">{"".join(pub_li(p) for p in PUBS if p["year"] == y)}</ol></section>' for y in years)
npm = sum(bool(p.get("pmid")) for p in PUBS)
absh = "".join(f"<h3>{y}</h3><ul class='refs small'>" + "".join(
    f'<li>{e(a["text"])}.{" " + ext(a["url"], "View abstract") if a["url"] else ""}</li>' for a in ABS if a["year"] == y) + "</ul>"
    for y in sorted({a["year"] for a in ABS}, reverse=True))
pubsb = head("Publications", f"{npub} journal articles, {npm} of them indexed in PubMed. {npub - ngbd} are clinical and cardiovascular papers, and {ngbd} come from the Global Burden of Disease Study.") + f"""
<div class="wrap">
<form class="filters" role="search" hidden>
<label class="grow">Search<input type="search" id="q" placeholder="Title, author or journal" autocomplete="off"></label>
<label>Topic<select id="topic"><option value="">All topics</option>{"".join(f'<option value="{k}">{e(n)}</option>' for k, n, _ in TOPICS)}</select></label>
<label>Year<select id="year"><option value="">All years</option>{"".join(f'<option value="{y}">{y}</option>' for y in years)}<option value="early">2018 to 2021</option></select></label>
<label class="check"><input type="checkbox" id="lead"> First or sole author</label>
<button type="reset">Clear</button>
</form>
<p class="count" aria-live="polite"><span id="count">{npub} papers</span></p>
{groups}
<p id="none" hidden>No papers match. Clear the filters or try a different word.</p>
<aside class="note"><h2>About this list</h2>
<p>Every paper was checked against PubMed, the publisher or a journal index in December 2026. Other researchers also publish as N Patel, so his name is shown in bold where he is the author meant. Global Burden of Disease papers list their authors as a collaborator group.</p>
<p>Download the list: <a href="/publications/neel-patel-publications.bib" download>BibTeX</a> or <a href="/publications/neel-patel-publications.ris" download>RIS for EndNote and Zotero</a></p>
<p>One preprint is not counted above: {ext("https://doi.org/10.1101/2023.08.01.23293526", "Trends in cardiac arrest mortality in the US, 1999-2020")}, medRxiv 2023.</p></aside>
<details class="abs" id="abstracts"><summary>{len(ABS)} published conference abstracts</summary>{absh}</details>
</div>"""
ld_pubs = [{"@context": "https://schema.org", "@type": "ItemList", "name": "Publications of Neel N. Patel, MD", "numberOfItems": npub,
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {k: v for k, v in {
                "@type": "ScholarlyArticle", "headline": p["title"], "datePublished": str(p["year"]),
                "isPartOf": {"@type": "Periodical", "name": p["journal"]}, "url": pub_url(p)}.items() if v}} for i, p in enumerate(PUBS)]}]
page("/publications/", "Publications | Neel N. Patel, MD",
     f"Searchable list of {npub} journal articles and {len(ABS)} conference abstracts by Neel N. Patel, MD (Neel Navinkumar Patel), with DOI and PubMed links.", pubsb, ld_pubs)

bib, ris = [], []
for i, p in enumerate(PUBS):
    a = p["authors"]
    if isinstance(a, list):
        names = [re.sub(r"^(.*) (\S+)$", r"\1, \2", x.lstrip("*")) for x in a]
        ba = " and ".join(names)
    elif p["topic"] == "global":
        names, ba = [a + ","], "{" + a + "}"
    else:
        names = [re.sub(r"^(.*) (\S+)$", r"\1, \2", x) for x in a.replace(", et al.", "").split(", ")]
        ba = " and ".join(names) + " and others"
    f = [("author", ba), ("title", "{" + p["title"] + "}"), ("journal", p["journal"]), ("year", str(p["year"])), ("volume", p.get("volume")),
         ("number", p.get("issue")), ("pages", (p.get("pages") or "").replace("-", "--")), ("doi", p.get("doi")), ("pmid", p.get("pmid"))]
    bib.append(f"@article{{patel{p['year']}_{i+1},\n" + ",\n".join(
        "  %s = {%s}" % (k, v.replace("&", "\\&") if k in ("title", "journal", "author") else v) for k, v in f if v) + "\n}")
    r = ["TY  - JOUR"] + [f"AU  - {x}" for x in names] + [f"TI  - {p['title']}", f"JO  - {p['journal']}", f"PY  - {p['year']}"]
    for tag, k in (("VL", "volume"), ("IS", "issue"), ("DO", "doi"), ("AN", "pmid")):
        if p.get(k):
            r.append(f"{tag}  - {p[k]}")
    if p.get("pages"):
        s = p["pages"].split("-")
        r.append(f"SP  - {s[0]}")
        if len(s) > 1:
            r.append(f"EP  - {s[1]}")
    ris.append("\n".join(r + ["ER  - "]))
(ROOT / "publications/neel-patel-publications.bib").write_text("\n\n".join(bib) + "\n")
(ROOT / "publications/neel-patel-publications.ris").write_text("\n\n".join(ris) + "\n")

# ---------- CV ----------
def print_list():
    """Full reference list, shown only in the printed CV and its PDF."""
    def li(p):
        link = f" doi:{e(p['doi'])}." if p.get("doi") else ""
        return f'<li>{authors_html(p)}. {e(p["title"])}{"" if p["title"].endswith("?") else "."} <i>{e(p["journal"])}</i>. {e(cite(p))}.{link}</li>'
    out = '<section class="wrap printonly reflist"><h2>Journal articles</h2>'
    for name, test in (("Clinical and cardiovascular", lambda p: p["topic"] != "global"), ("Global Burden of Disease Study", lambda p: p["topic"] == "global")):
        out += f"<h3>{name}</h3><ol>" + "".join(li(p) for p in PUBS if test(p)) + "</ol>"
    out += "<h2>Published conference abstracts</h2><ol>" + "".join(f'<li>{e(a["text"])}.</li>' for a in ABS) + "</ol></section>"
    return out


cv = head("Neel Navinkumar Patel, MD", "Curriculum vitae. Physician in cardiovascular medicine.") + \
    '<div class="wrap noprint"><p><a class="btn" href="/cv/Neel-N-Patel-MD-CV.pdf" download>Download CV (PDF)</a></p></div>' + \
    '<div class="wrap printonly"><p>' + EMAIL + '<br>NPI 1679140479<br>ORCID 0000-0003-0738-998X</p></div>' + \
    sec("training", "Education and training", rows([
        ("2024 to 2027", "Fellowship, Cardiovascular Disease", "University of Tennessee Health Science Center, Nashville, and Ascension Saint Thomas Hospital. ACGME accredited, July 2024 to June 2027. Program director: Timir K. Paul, MD, PhD, MPH."),
        ("2021 to 2024", "Residency, Internal Medicine", "New York Medical College at Landmark Medical Center, Woonsocket, Rhode Island. ACGME accredited. Included an elective in cardiac electrophysiology at Rhode Island Hospital, Brown University."),
        ("2014 to 2020", "Medical degree (MBBS)", "B.J. Medical College and Civil Hospital, Gujarat University, Ahmedabad, India."),
    ]) + row(fig("residency", "Completing internal medicine residency, 2024.", "Dr. Patel holding his framed residency certificate, with a woman beside him"),
             fig("diploma", "Residency certificate, New York Medical College at Landmark Medical Center.", "Framed New York Medical College residency certificate for Neel Navinkumar Patel, M.D."))) + \
    sec("certs", "Certification", rows([
        ("December 2026", "Nuclear cardiology, examination passed", "Certification Board of Nuclear Cardiology (testamur)."),
        ("September 2026", "Adult echocardiography, examination passed", "National Board of Echocardiography, ASCeXAM (testamur)."),
        ("July 2026", "Radionuclide authorized user training course", ""),
        ("June 2026", "Advanced and basic cardiac life support", ""),
        ("October 2024", "Board certified, internal medicine", "American Board of Internal Medicine. " + ext("https://www.abim.org/verify-physician/", "Verify with ABIM") + "."),
        ("October 2020", "ECFMG certified", "Educational Commission for Foreign Medical Graduates. USMLE Steps 1, 2 CK and 3 completed."),
    ]) + row(fig("abim-certificate", "American Board of Internal Medicine, 2024. Number removed.", "American Board of Internal Medicine certificate for Neel N Patel"),
             fig("nbe-certificate", "National Board of Echocardiography, 2026. Number removed.", "National Board of Echocardiography certificate for Neel Patel"))) + \
    sec("clinical", "Clinical experience", """<p>Evaluates and manages patients on inpatient cardiology services, in the cardiac intensive care unit and in outpatient cardiology clinics. Training and experience in:</p>
<ul><li>Transthoracic and transesophageal echocardiography</li><li>Exercise stress testing and nuclear perfusion imaging, SPECT and PET</li><li>Coronary CT angiography</li><li>Vascular ultrasound</li><li>Left and right heart catheterization and coronary angiography</li><li>Pericardiocentesis</li></ul>
<p>Clinical interests: multimodality imaging, preventive cardiology and lipids, hypertrophic cardiomyopathy, cardiac amyloidosis, cardio-oncology.</p>
<p>Teaches and supervises medical students and internal medicine residents.</p>""") + \
    sec("editorial", "Editorial roles", rows([
        ("2027 to 2029", "Associate Editor, <i>European Heart Journal Open</i>", "European Society of Cardiology, Oxford University Press."),
        ("Since 2026", "Section Editor, <i>Journal of Precision Health</i>", "Editorial board member since April 2025."),
        ("Since 2025", "Editorial Board Member, <i>Cardiovascular Diagnosis and Therapy</i>", ext("https://cdt.amegroups.org/post/view/reviewer-of-the-month-2025", "Reviewer of the Month") + ", April 2025."),
        ("Since 2026", "Early Career Editorial Board Member, <i>Heart Surgery Forum</i>", ""),
        ("2025", "Guest Editor, <i>Cureus</i>", ext("https://www.cureus.com/collections/125", "Digital Frontiers in Cardiovascular Care: AI, Big Data, and Beyond") + "."),
        ("Also", "Editorial Board Member", "<i>AI Med</i>, <i>Archives of Clinical Case Reports</i>, <i>Current Trends in Cardiology</i>, <i>Journal of Clinical Cardiology and Case Reports</i>, <i>OpenSource: Cardiology</i>."),
    ])) + \
    sec("review", "Peer review and judging", rows([
        ("2026 to 2027", "Abstract reviewer, American College of Physicians", "Internal Medicine Meeting 2027."),
        ("2026", "Abstract and case reviewer, American College of Cardiology", "ACC.27 with the World Congress of Cardiology."),
        ("2025", "Judge, World Conference of Medical Student Research", "<i>International Journal of Medical Students</i>."),
        ("Since 2021", "Journal peer reviewer", "<i>PLOS ONE</i>, <i>Annals of Medicine</i>, <i>BMC Cardiovascular Disorders</i>, <i>BMC Pulmonary Medicine</i>, <i>BMC Anesthesiology</i>, <i>Cardiovascular Diagnosis and Therapy</i>, <i>Cureus</i>, <i>Current Hypertension Reviews</i>, <i>European Cardiology Review</i>, <i>European Journal of Medical Research</i>, <i>Frontiers in Cardiovascular Medicine</i>, <i>Frontiers in Surgery</i>, <i>Journal of Cardiothoracic Surgery</i>, <i>Journal of Clinical Ultrasound</i>, <i>World Journal of Cardiology</i> and others."),
    ])) + \
    sec("honors", "Honors", rows([
        ("2026", "Champion, ACC Tennessee Chapter Jeopardy", "Team member. The team represents Tennessee at the national competition at ACC.27."),
        ("2026", "Guardian Angel Award, Ascension Saint Thomas", "Patients and their loved ones use this award to honor a caregiver."),
        ("2026", "Finalist, ACC Heart Tank Tournament of Champions", "ACC.26, New Orleans."),
        ("2025", "Winner, ACC Heart Tank for the Cardiovascular Investigator", ext("https://www.acc.org/Education-and-Meetings/Meetings/Meeting-Items/2025/07/01/Webinar-Heart-Tank-Interventional-Cardiology", "Interventional cardiology competition") + ", for RAD-SAFE. Unanimous choice of the judges."),
        ("Fellowship", "University of Tennessee travel award", "To represent the university at the ACC annual meeting."),
        ("2024", "Second place, poster competition", "ACC Tennessee Chapter annual meeting."),
        ("2023", "Third place, MIT Grand Hack", "Early cancer detection track, with ClipCancer."),
        ("Residency", "First and second prizes, poster competition", "ACC West Virginia Chapter, as a co-author."),
        ("Residency", "Program Director's Recognition Award", "For complete follow-up in a heart failure quality improvement project."),
        ("2016", "Dr. P.C. Shah Gold Medal", "Highest score in anatomy among medical schools affiliated with Gujarat University."),
        ("2014", "Ranked 4th of more than 50,000 applicants", "Gujarat State medical school merit list."),
    ]) + row(fig("angel-certificate", "Guardian Angel certificate, March 2026. Donor's name removed.", "Ascension Saint Thomas Guardian Angel certificate for Dr. Neel Patel"), fig(*JEOP))) + \
    sec("leadership", "Leadership and service", rows([
        ("2026 to 2027", "Fellow, Michael R. Jaff Fellows Leadership Institute", "Society for Vascular Medicine, Cohort IV."),
        ("Since 2026", "Research Committee, World Youth Heart Federation", ""),
        ("Since 2025", "Fellow representative, Clinical Informatics Council", "Ascension Saint Thomas Hospital."),
        ("2025 to 2026", "Delegate, Tennessee Medical Association House of Delegates", "Elected. Member of the Resident and Fellow Section Governing Council."),
        ("Since 2024", "Senior Collaborator, Global Burden of Disease Study", "Institute for Health Metrics and Evaluation, University of Washington."),
        ("2024 to 2027", "Hospital and fellowship committees", "Cardiac Imaging Council, Interventional Council, fellowship wellness committee, and Program Evaluation Committee (2025)."),
        ("2026", "Mentor, ACC Cardiology Applicant Mentorship program", ""),
        ("2026", "Social Media Ambassador, American College of Cardiology", "ACC.26 and the Innovation Section."),
        ("2025", "Mentor, MIT Grand Hack", "MIT Hacking Medicine."),
        ("2025", "Tennessee advocacy day at the state capitol", "Fellow representative, ACC and American Heart Association."),
        ("Since 2025", "Medical advisor, TherAlign Health", "Unpaid."),
        ("2022 to 2024", "Residency committees", "Quality and Patient Safety Council, Diversity and Inclusion Committee, research committee, and leader of the heart failure quality improvement project."),
    ]) + row(fig("capitol", "Tennessee advocacy day at the state capitol, 2025.", "Dr. Patel with colleagues in front of the Tennessee state seal"),
             fig("grandhack", "Mentor at the MIT Grand Hack, 2025.", "Dr. Patel in front of an MIT Hacking Medicine backdrop"))) + \
    sec("societies", "Memberships", "<p>American College of Cardiology, American College of Physicians, American Heart Association, American Medical Association, American Society of Echocardiography, American Society of Nuclear Cardiology, American Society for Preventive Cardiology, European Society of Cardiology, Heart Failure Society of America, Heart Rhythm Society, Society for Cardiovascular Angiography and Interventions, Society of Cardiovascular Computed Tomography, Tennessee Medical Association.</p>") + \
    sec("pubs", "Publications", f'<p>{npub} journal articles and {len(ABS)} published conference abstracts, cited more than 3,200 times (Google Scholar, December 2026). The complete list is at <a href="/publications/">{SITE.replace("https://", "")}/publications</a>.</p>') + \
    sec("lang", "Languages", "<p>English, Gujarati, Hindi.</p>") + print_list()
page("/cv/", "CV | Neel N. Patel, MD, Cardiovascular Medicine",
     "Training, board certification, editorial roles, honors and service of Neel N. Patel, MD. Download the CV as a PDF.", cv, cls="cv")

# ---------- media ----------
media = head("Talks and media", "Interviews, podcasts, panels and presentations.") + \
    sec("news", "News", rows([
        ("December 2026", "Passed the nuclear cardiology board examination", "Certification Board of Nuclear Cardiology."),
        ("November 2026", "Six abstracts at the AHA Scientific Sessions", "National analyses of atrial fibrillation, acute coronary syndrome, pulmonary embolism and cardiovascular-kidney-metabolic syndrome, published in <i>Circulation</i>."),
        ("October 2026", "Joined the Society for Vascular Medicine's Jaff Fellows Leadership Institute", "Cohort IV, through June 2027."),
    ])) + \
    sec("watch", "Watch and listen", rows([
        ("December 2025", ext("https://youtu.be/YvjEfLMvYo0", "ACC Heart Tank: interventional cardiology"), "Dr. Patel presents RAD-SAFE, a radiation safety bundle for the cath lab. Video, American College of Cardiology."),
        ("September 2025", ext("https://www.cardionerds.com/426-case-report-a-ruptured-saccular-aortic-aneurysm-into-the-right-ventricle-university-of-tennessee-nashville/", "CardioNerds episode 426"), "A ruptured aortic aneurysm into the right ventricle, with Drs. Victoria Odeleye, Jay Ramsay and Andrew Zurick. Also on " + ext("https://open.spotify.com/episode/7hGQTGB5iag3BHfwMJ2AVt", "Spotify") + "."),
        ("March 2025", ext("https://youtu.be/cJWLCds-bfU", "Reading the ECG with AI: interview with Dr. Antonius Büscher"), "Dr. Patel interviews the investigator for the ACC's FITs On The Go series at ACC.25 in Chicago. Video."),
    ])) + \
    '<section class="wrap gallery" id="photographs"><h2>Photographs</h2>' + row(fig(*STAGE), fig(*FINAL)) + \
    row(fig(*TCT), fig("panel", "Heart Tank Tournament of Champions, Engage Stage. ACC.26, New Orleans.", "Heart Tank participants and hosts on stage at ACC.26")) + \
    row(fig("interview", "Interviewing Dr. Antonius Büscher for FITs On The Go. ACC.25, Chicago.", "A laptop screen showing Dr. Patel interviewing a guest, with a camera operator behind it"),
        fig("acc75", "At an American College of Cardiology annual meeting.", "Dr. Patel in front of the ACC 75th anniversary sign"),
        fig("grandhack", "Mentor at the MIT Grand Hack, 2025.", "Dr. Patel in front of an MIT Hacking Medicine backdrop")) + "</section>" + \
    sec("press", "In the press", rows([
        ("October 2026", ext("https://meditechtoday.com/ai-in-healthcare-expert-tips-for-patient-data-communication/", "AI in healthcare: expert tips for patient data communication"), "Meditech Today. Dr. Patel is one of the experts quoted."),
        ("September 2024", ext("https://www.medpagetoday.com/cardiology/prevention/111886", "Recent developments of interest in cardiovascular medicine"), "MedPage Today news roundup."),
        ("March 2023", ext("https://www.thecardiologyadvisor.com/news/poor-clinical-outcomes-reported-in-patients-with-covid-19-and-myocarditis/", "Poor clinical outcomes reported in patients with COVID-19 and myocarditis"), "The Cardiology Advisor."),
    ])) + \
    sec("talks", "Talks and panels", rows([
        ("August 2026", "2026 guideline on cardiovascular-kidney-metabolic syndrome", "Guideline review, University of Tennessee Health Science Center, Nashville."),
        ("March 2026", "RAD-SAFE: real-time, low-cost radiation safety for the cath lab", "Heart Tank Tournament of Champions, ACC.26, New Orleans."),
        ("February 2026", "Transcatheter repair for tricuspid regurgitation", "Journal club, University of Tennessee Health Science Center, Nashville."),
        ("August 2025", "Cardiac imaging panel", "Faculty panelist, Ascension Saint Thomas Comprehensive Cardiovascular Update, Nashville."),
        ("May 2025", "AI at the bedside: transforming patient care through technology", "Expert panel, Ascension Saint Thomas annual research symposium, Nashville."),
        ("April 2025", "2025 guideline on acute coronary syndromes", "Guideline review, cardiology fellowship conference."),
        ("October 2024", "2024 guideline on hypertrophic cardiomyopathy", "Guideline review, Ascension Saint Thomas Hospital, Nashville."),
        ("May 2024", "Endocarditis after transcatheter aortic valve replacement", "Co-author, oral abstract. SCAI Scientific Sessions, Long Beach."),
        ("March 2023", "Frailty and the Watchman device", "Co-author, oral abstract. ACC.23 with the World Congress of Cardiology, New Orleans."),
        ("September 2022", "Frailty in surgical aortic valve replacement", "Presenter, oral abstract. TCT 2022, Boston."),
    ])) + \
    sec("speaking", "Speaking and interviews", '<p>For talks, panels or comment on cardiac imaging, outcomes research or AI in cardiology, <a href="/contact/">contact Dr. Patel</a>. A <a href="/about/">biography and portrait</a> are ready to use.</p>')
page("/media/", "Talks and Media | Neel N. Patel, MD",
     "Videos, podcasts, press and talks featuring Neel N. Patel, MD: ACC Heart Tank, CardioNerds, FITs On The Go and more.", media)

# ---------- recognition ----------
# Who used the work, which paper, and how. Check how the paper is used before adding a line; keep to papers with no shared authors.
AHA26, J4CS = "10.1161/CIR.0000000000001412", "10.1186/s40560-025-00791-1"
USES = [
    ("National statistics", "American Heart Association", doi(AHA26), "2026 Heart Disease and Stroke Statistics", "<i>Circulation</i> 2026",
     "The Association's yearly reference on heart disease in the United States cites two of his studies: one on social vulnerability and cardiac arrest deaths, one on infant deaths from congenital heart disease.", ["38686873", "39219403"]),
    ("Expert consensus", "Japanese Circulation Society and Japanese Society of Intensive Care Medicine", doi(J4CS), "Expert consensus statement on the evaluation, treatment and transfer of cardiogenic shock", "<i>Journal of Intensive Care</i> 2025",
     "The panel lists his study of hospital stent volume among the evidence for two rated statements: choosing the hospital at first medical contact, and round-the-clock catheterization at advanced shock centers.", ["39243243"]),
    ("Community CPR", "University of Alabama at Birmingham", doi("10.1161/JAHA.125.043469"), "Identifying high-risk cardiac arrest neighborhoods", "<i>Journal of the American Heart Association</i> 2025",
     "This study, funded by the National Heart, Lung, and Blood Institute, cites his findings in support of using the Social Vulnerability Index to find neighborhoods where CPR training is needed most.", ["38686873"]),
    ("National health system", "CVD-COVID-UK/COVID-IMPACT Consortium, United Kingdom", doi("10.1002/ejhf.3306"), "Specialized care for acute heart failure throughout the COVID-19 pandemic", "<i>European Journal of Heart Failure</i> 2024",
     "The paper cites his work as one of the few nationwide analyses of how the pandemic affected heart failure care.", ["37087079"]),
    ("Artificial intelligence", "University of Arkansas for Medical Sciences and others", doi("10.14797/mdcvj.1917"), "Artificial intelligence in coronary artery disease", "<i>Methodist DeBakey Cardiovascular Journal</i> 2026",
     f"This review cites his sole-author paper on bias and validation in cardiac AI, published earlier the same year. A {ext(doi('10.3390/medsci14070734'), 'review of AI in cardiothoracic surgery')} in <i>Medical Sciences</i> cites it as well.", ["42264287"]),
]


def use(kind, who, url, title, where, how, ids):
    his = "; ".join(ext(pub_url(BY[i]), e(BY[i]["title"])) for i in ids)
    return (f'<article class="use"><p class="kind">{kind}</p><div><h3>{ext(url, title)}</h3><p class="by">{who}. {where}</p><p>{how}</p>'
            f'<p class="src">His {"studies" if len(ids) > 1 else "paper"}: {his}</p></div></article>')


recog = head("Recognition and impact", "How other researchers and medical societies have used Dr. Patel's work, and the roles and awards he has been given. Each entry links to its source where one is public.") + \
    f"""<div class="wrap"><dl class="facts">
<div><dt>Citations</dt><dd>{ext(PURL["Google Scholar"], "More than 3,200")}, across clinical papers and Global Burden of Disease reports</dd></div>
<div><dt>Journal articles</dt><dd><a href="/publications/">{npub}</a>, of which {npub - ngbd} are clinical and cardiovascular</dd></div>
<div><dt>Journal editorials</dt><dd><a href="#discussed">{len(EDITORIALS)} written</a> about papers he co-authored</dd></div>
<div><dt>Peer review</dt><dd><a href="/cv/#review">At least 15 journals</a>, since 2021</dd></div>
</dl></div>""" + \
    sec("used", "Where the work has been used", '<div class="uses">' + "".join(use(*u) for u in USES) + "</div>") + \
    sec("discussed", "Discussed in journal editorials", "<p>Editorials that journals published about papers Dr. Patel co-authored.</p><ul class='refs'>" + "".join(
        f'<li>{ext(doi(d), e(t))}<p>{c}</p><p class="on">On: {ext(pub_url(BY[on]), e(BY[on]["title"]))}</p></li>' for t, c, d, on in EDITORIALS) + "</ul>") + \
    sec("global", "Global Burden of Disease Study", f"""<p>Dr. Patel is a Senior Collaborator and a co-author, with an international group of researchers, on {ngbd} papers from the study's 2023 round. The study measures illness and death in 204 countries and territories.</p>
<p>The papers he co-authored include the reports on {ext(pub_url(BY["41092928"]), "causes of death")} and {ext(pub_url(BY["41092926"]), "diseases, injuries and risk factors")} in <i>The Lancet</i>, {ext(pub_url(BY["42814432"]), "heart failure")} in <i>JAMA Cardiology</i> and {ext(pub_url(BY["42525403"]), "LDL cholesterol")} in <i>JAMA</i>. <a href="/publications/?topic=global">See all {ngbd}</a></p>""") + \
    sec("judging", "Editorial and judging roles", rows([
        ("2027 to 2029", "Associate Editor, <i>European Heart Journal Open</i>", "European Society of Cardiology, Oxford University Press. The term begins in January 2027."),
        ("Since 2026", "Section Editor, <i>Journal of Precision Health</i>", "Editorial board member since April 2025."),
        ("Since 2025", "Editorial Board Member, <i>Cardiovascular Diagnosis and Therapy</i>", "Named " + ext("https://cdt.amegroups.org/post/view/reviewer-of-the-month-2025", "Reviewer of the Month") + ", April 2025."),
        ("2026", "Abstract and case reviewer, American College of Cardiology", "ACC.27 with the World Congress of Cardiology."),
        ("2026 to 2027", "Abstract reviewer, American College of Physicians", "Internal Medicine Meeting 2027."),
        ("Since 2021", "Peer reviewer for at least 15 journals", '<a href="/cv/#review">See the list</a>'),
    ])) + \
    sec("awards", "Awards and competitions", rows([
        ("2025", "Winner, ACC Heart Tank for the Cardiovascular Investigator", ext("https://www.acc.org/Education-and-Meetings/Meetings/Meeting-Items/2025/07/01/Webinar-Heart-Tank-Interventional-Cardiology", "Interventional cardiology competition") + " of the American College of Cardiology, for <a href='/research/#innovation'>RAD-SAFE</a>. " + ext("https://youtu.be/YvjEfLMvYo0", "Watch the session") + "."),
        ("2026", "Finalist, ACC Heart Tank Tournament of Champions", "ACC.26, New Orleans."),
        ("2026", "Guardian Angel Award, Ascension Saint Thomas", "Patients and their loved ones use this award to honor a caregiver."),
        ("2026", "Champion, ACC Tennessee Chapter Jeopardy", "Team member. The team represents Tennessee at ACC.27."),
        ("2016", "Dr. P.C. Shah Gold Medal", "Highest score in anatomy among medical schools affiliated with Gujarat University."),
    ]) + row(fig(*STAGE), fig(*ANGEL)) + more("/cv/#honors", "All honors and service")) + \
    sec("service", "Policy and professional service", rows([
        ("2026", "Public comments to the FDA on AI and device policy", ext("https://www.regulations.gov/comment/FDA-2026-N-7874-0406", "Generative AI-enabled devices") + " and " + ext("https://www.regulations.gov/comment/FDA-2012-N-1021-0112", "device guidance priorities for 2027") + "."),
        ("2025 to 2026", "Delegate, Tennessee Medical Association House of Delegates", "Elected by the Resident and Fellow Section."),
        ("2026 to 2027", "Michael R. Jaff Fellows Leadership Institute", "Selected for Cohort IV, Society for Vascular Medicine."),
        ("Since 2025", "Clinical Informatics Council", "Ascension Saint Thomas Hospital."),
    ])) + \
    sec("method", "About this page", f"<p>Citing papers were found through Europe PMC in December 2026. Papers written with any author of the cited study are not listed under “Where the work has been used.” To report an error, <a href=\"/contact/\">write to Dr. Patel</a>.</p>")
page("/recognition/", "Recognition and Impact | Neel N. Patel, MD",
     "How the research of Neel N. Patel, MD, has been used by the American Heart Association and others, with editorial roles, peer review, awards and sources.", recog)

# ---------- biography ----------
BIO = [
    "Neel N. Patel, MD, is a physician in cardiovascular medicine and a clinical researcher in Nashville, Tennessee. He is board certified in internal medicine and has passed the board examinations in adult echocardiography and nuclear cardiology. He cares for patients in the hospital, the cardiac intensive care unit and the clinic.",
    f"His research uses national data to find out who does well after heart attack, cardiac arrest and heart procedures, and why. He is an author of {npub} journal articles. The American Heart Association's 2026 Heart Disease and Stroke Statistics and a Japanese expert consensus on cardiogenic shock have cited his studies. His sole-author review in The American Journal of Cardiology examines bias and validation of artificial intelligence in cardiology.",
    "He serves as an editor and peer reviewer for cardiology journals. In 2025 he won the American College of Cardiology's Heart Tank competition for interventional cardiology with RAD-SAFE, a proposal to lower radiation exposure in the cath lab.",
    "He earned his medical degree at B.J. Medical College, Gujarat University, and trained in internal medicine at New York Medical College at Landmark Medical Center and in cardiovascular disease at the University of Tennessee Health Science Center (2024 to 2027). He speaks English, Gujarati and Hindi.",
]


def copy(t): return f'<p><button type="button" data-copy="{e(t)}" hidden>Copy</button></p>'


about = head("Biography", "With a portrait, for programs, introductions and news stories.") + \
    sec("bio", "About Dr. Patel", "".join(f"<p>{e(p)}</p>" for p in BIO) + copy("\n\n".join(BIO))) + \
    sec("focus", "What he works on", """<h3>Heart imaging</h3><p>Echocardiography, nuclear imaging, cardiac CT and vascular ultrasound. <a href="/patients/#tests">What the tests involve</a></p>
<h3>Outcomes and fair access to care</h3><p>Who survives heart attack and cardiac arrest, and how place, sex, race and social vulnerability relate to the odds. <a href="/research/">Research</a></p>
<h3>Safe artificial intelligence</h3><p>How to test AI tools before and after they reach patients. """ + ext(pub_url(BY["42264287"]), "Read the review") + "</p>") + \
    sec("portrait", "Portrait", '<p><img src="/assets/portrait.jpg" width="240" height="336" alt="Portrait of Dr. Neel Patel in a navy suit and blue tie" loading="lazy"></p><p><a href="/assets/portrait.jpg" download="Neel-N-Patel-MD.jpg">Download the portrait</a></p>') + \
    sec("name", "Name", "<p>Please write his name as Neel N. Patel, MD. Several physicians and researchers are named Neel Patel, and the middle initial helps readers find the right one. <a href=\"/contact/#profiles\">Profiles that belong to him</a></p>")
page("/about/", "Biography | Neel N. Patel, MD",
     "Biography and portrait of Neel N. Patel, MD, physician in cardiovascular medicine and clinical researcher in Nashville, Tennessee.", about)

# ---------- contact ----------
MAIL = EMAIL
contact = head("Contact", "For research, editorial, speaking and professional inquiries.") + \
    sec("email", "Email", f'<p class="mail"><a href="mailto:{MAIL}">{MAIL}</a> <button type="button" data-copy="{MAIL}" hidden>Copy</button></p>'
        '<p>If you are a patient, please contact the hospital or your clinic instead. <a href="/patients/#visit">How to reach the care team</a></p>') + \
    sec("post", "Mail", f"<address>Neel N. Patel, MD<br>Department of Cardiovascular Medicine<br>{AFFILIATION}<br>{HOSPITAL}<br>{STREET}<br>{CITY}, {STATE} {ZIP}</address>") + \
    sec("profiles", "Profiles and records", "<p>Several physicians and researchers are named Neel Patel. These records belong to the Dr. Patel on this site.</p><ul class='plain two'>"
        + "".join(f"<li>{ext(u, n)}<br>{e(d)}</li>" for n, u, d in PROFILES) + "</ul><p>He publishes as Neel N. Patel, Neel Navinkumar Patel, Patel NN and Patel N.</p>")
page("/contact/", "Contact | Neel N. Patel, MD",
     "Email, mailing address, ORCID, Google Scholar, NPI and other profiles for Neel N. Patel, MD.", contact)

page("/404.html", "Page not found | Neel N. Patel, MD", "This page does not exist.", head("Page not found", "The address may have changed.")
     + '<div class="wrap"><p>Try the <a href="/">home page</a>, the <a href="/publications/">publication list</a> or <a href="/contact/">contact details</a>.</p></div>')

paths = ["/"] + [h for h, _ in NAV] + ["/about/"] + [f"/patients/{g[0]}/" for g in GUIDES]
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{UPDATED}</lastmod></url>\n" for p in paths) + "</urlset>\n")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
(ROOT / ".nojekyll").write_text("")
(ROOT / "CNAME").write_text(SITE.split("//")[1] + "\n")
print("built", len(paths) + 1, "pages;", npub, "papers;", len(ABS), "abstracts")
