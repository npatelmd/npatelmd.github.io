#!/usr/bin/env python3
"""Builds the site into plain HTML. Run: python3 build.py
Edit data/publications.json and data/abstracts.json for papers; edit this file for everything else.
"""
import html, json, math, pathlib, re
from collections import Counter

SITE = "https://npatelmd.github.io"   # change to https://neelpatel.health once DNS points here
UPDATED = "2026-12-22"
UPDATED_TEXT = "December 22, 2026"
ROOT = pathlib.Path(__file__).parent
PUBS = json.loads((ROOT / "data/publications.json").read_text())
ABS = json.loads((ROOT / "data/abstracts.json").read_text())
e = html.escape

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

NAV = [("/patients/", "Patients"), ("/research/", "Research"), ("/publications/", "Publications"),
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
    "jobTitle": "Cardiovascular Disease Fellow", "url": SITE + "/", "image": SITE + "/assets/neel-patel.jpg",
    "email": "mailto:npate114@uthsc.edu",
    "affiliation": [
        {"@type": "CollegeOrUniversity", "name": "University of Tennessee Health Science Center"},
        {"@type": "Hospital", "name": "Ascension Saint Thomas Hospital West",
         "address": {"@type": "PostalAddress", "streetAddress": "4220 Harding Pike", "addressLocality": "Nashville",
                     "addressRegion": "TN", "postalCode": "37205", "addressCountry": "US"}}],
    "alumniOf": [
        {"@type": "CollegeOrUniversity", "name": "B.J. Medical College, Gujarat University"},
        {"@type": "Organization", "name": "New York Medical College / Landmark Medical Center, Internal Medicine Residency"}],
    "knowsLanguage": ["en", "gu", "hi"],
    "knowsAbout": ["Cardiology", "Echocardiography", "Nuclear cardiology", "Cardiac CT",
                   "Cardiovascular outcomes research", "Artificial intelligence in medicine"],
    "identifier": [{"@type": "PropertyValue", "propertyID": "NPI", "value": "1679140479"},
                   {"@type": "PropertyValue", "propertyID": "ORCID", "value": "0000-0003-0738-998X"}],
    "sameAs": [u for n, u, _ in PROFILES if n != "PubMed"],
}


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
<meta property="og:image:alt" content="Neel N. Patel, MD, cardiology fellow and outcomes researcher, Nashville">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@NPatelMD">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="/assets/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/icon-180.png">
<link rel="preload" href="/assets/fonts/mona-sans-latin-wdth-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css">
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
<p>Neel N. Patel, MD<br>Department of Cardiovascular Medicine, University of Tennessee Health Science Center, Nashville</p>
<p>This site gives general information. It is not medical advice, and it does not speak for the University of Tennessee or Ascension Saint Thomas.</p>
<p>Last updated {UPDATED_TEXT}</p>
</div></footer>
<script src="/assets/site.js" defer></script>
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
    return f'<div class="wrap pagehead"><h1>{title}</h1><p class="lede">{lede}</p></div>'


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


# ---------- home ----------
home = f"""
<section class="hero"><div class="wrap">
<div class="who">
<h1>Neel N. Patel, MD</h1>
<p class="lede">Cardiology fellow at the University of Tennessee Health Science Center in Nashville. He cares for patients at Ascension Saint Thomas Hospital West, with a focus on cardiac imaging, and studies how people with heart disease fare across the United States.</p>
<p class="acts"><a class="btn" href="/patients/">Information for patients</a><a class="btn alt" href="/cv/">Training and CV</a></p>
</div>
<picture><source srcset="/assets/neel-patel.webp" type="image/webp"><img src="/assets/neel-patel.jpg" width="375" height="525" alt="Portrait of Dr. Neel Patel in a navy suit and blue tie"></picture>
</div></section>

<section class="wrap facts" aria-label="At a glance"><dl>
<div><dt>Board certification</dt><dd>Internal medicine, American Board of Internal Medicine</dd></div>
<div><dt>Imaging board exams passed</dt><dd>Adult echocardiography (NBE) and nuclear cardiology (CBNC), 2026</dd></div>
<div><dt>Editorial role</dt><dd>Associate Editor, <i>European Heart Journal Open</i>, 2027 to 2029</dd></div>
<div><dt>Published work</dt><dd><a href="/publications/">{npub} journal articles</a>, cited more than 3,000 times on {ext(PROFILES[0][1], "Google Scholar")}</dd></div>
</dl></section>

<section class="band"><div class="wrap mapgrid">
<div>
<h2>{npub} papers on one map</h2>
<p>Cardiologists read heart scans on a bull's-eye plot. This one shows Dr. Patel's published work. Each wedge is a topic. The rings run from 2018 to 2021 at the center out to 2026 at the edge, and stronger color means more papers.</p>
<p class="readout" aria-live="polite">Choose a segment to see those papers.</p>
<p><a href="/publications/">See the full list</a></p>
</div>
{polar_map()}
</div></section>

<section class="wrap split"><h2>Selected studies</h2><div class="studies">
{"".join(study(*s) for s in STUDIES[:4])}
<p><a href="/research/">More about his research</a></p>
</div></section>

{sec("recent", "Recent", rows([
    ("January 2027", "Begins as Associate Editor, <i>European Heart Journal Open</i>", "Three-year term with the European Society of Cardiology journal."),
    ("December 2026", "Passed the nuclear cardiology board examination", "Certification Board of Nuclear Cardiology."),
    ("November 2026", "Six abstracts at the AHA Scientific Sessions", "National analyses of atrial fibrillation, acute coronary syndrome, pulmonary embolism and cardiovascular-kidney-metabolic syndrome, published in <i>Circulation</i>."),
    ("November 2026", "Public comment to the FDA on medical device guidance", ext("https://www.regulations.gov/comment/FDA-2012-N-1021-0112", "Read the comment on Regulations.gov")),
    ("October 2026", "Joined the Society for Vascular Medicine's Jaff Fellows Leadership Institute", "Cohort IV, through June 2027."),
]))}
"""
page("/", "Neel N. Patel, MD | Cardiology Fellow and Researcher, Nashville",
     "Neel N. Patel, MD, is a cardiology fellow at the University of Tennessee Health Science Center in Nashville: patient information, research, publications, CV and contact.", home)

# ---------- patients ----------
TESTS = [
    ("Echocardiogram", "An ultrasound of the heart. A probe is moved across your chest while you lie on your side. It shows how well the heart squeezes and how the valves open and close. It uses no radiation."),
    ("Transesophageal echocardiogram", "An ultrasound taken from inside the food pipe, which sits right behind the heart. It gives a closer view of the valves and is usually done with sedation. You will be asked not to eat or drink beforehand and will need someone to take you home."),
    ("Nuclear stress test (SPECT or PET)", "Pictures of blood flow to the heart muscle at rest and under stress, using a small amount of radioactive tracer. Stress comes from walking on a treadmill or from a medicine. You may be asked to avoid caffeine beforehand."),
    ("Coronary CT angiogram", "A CT scan that shows the arteries of the heart after contrast dye is given through a vein. Tell the team about any kidney disease, pregnancy or past reaction to contrast."),
    ("Vascular ultrasound", "An ultrasound of the arteries or veins in the neck, belly, arms or legs. It looks for narrowing, blockages and clots."),
    ("Heart catheterization", "A thin tube is passed through an artery or vein, usually from the wrist, groin or neck, to measure pressures in the heart or to look at the coronary arteries with contrast dye."),
]
patients = head("For patients", "Who Dr. Patel is, how to see him, and what common heart tests involve.") + \
    '<div class="wrap"><p class="urgent"><strong>Chest pain, trouble breathing, fainting, or sudden weakness on one side?</strong> Call 911 now. Do not use this website or email for an emergency.</p></div>' + \
    sec("about", "About your doctor", """
<p>Dr. Patel is board certified in internal medicine and is completing specialty training in heart and blood vessel disease. This training is called a fellowship. Fellows care for patients together with a supervising cardiologist, who is responsible for the plan of care.</p>
<p>He sees patients in the hospital and in the cardiology clinic. He has a particular interest in heart imaging, prevention and cholesterol, thickened heart muscle (hypertrophic cardiomyopathy), cardiac amyloidosis, and heart care for people with cancer.</p>
<p>He speaks English, Gujarati and Hindi.</p>
<p>In 2026 he received the Guardian Angel Award at Ascension Saint Thomas, for which patients choose the recipient.</p>""") + \
    sec("visit", "Seeing Dr. Patel", """
<p>He practices at:</p>
<address>Ascension Saint Thomas Hospital West<br>4220 Harding Pike<br>Nashville, TN 37205</address>
<p><a href="https://www.google.com/maps/search/?api=1&amp;query=Ascension+Saint+Thomas+Hospital+West+4220+Harding+Pike+Nashville" rel="noopener">Open in Google Maps</a></p>
<p>Appointments, test results, refills and medical questions go through the hospital or your clinic, by phone or patient portal. Please do not email health information. Email is not private enough for it, and messages may not be read in time.</p>
<h3>What to bring</h3>
<ul><li>A list of your medicines and doses, or the bottles themselves</li><li>Results of past heart tests, and the names of doctors who treated you</li><li>Home blood pressure readings, if you keep them</li><li>Your questions, written down with the most important first</li></ul>""") + \
    sec("tests", "Common heart tests", '<div class="tests">' + "".join(f"<details><summary>{t}</summary><p>{d}</p></details>" for t, d in TESTS)
        + "</div><p>These are general descriptions. Follow the instructions your own care team gives you, since they may differ.</p>") + \
    sec("learn", "Trusted places to read more", '<ul class="plain">' + "".join(f"<li>{ext(u, t)}<br>{d}</li>" for t, u, d in [
        ("CardioSmart", "https://www.cardiosmart.org/", "Patient guides from the American College of Cardiology"),
        ("American Heart Association", "https://www.heart.org/", "Heart conditions, warning signs and healthy living"),
        ("MedlinePlus", "https://medlineplus.gov/", "Tests and medicines, from the National Library of Medicine")]) + "</ul>")
page("/patients/", "For Patients | Neel N. Patel, MD, Cardiology, Nashville",
     "How to see Dr. Neel Patel at Ascension Saint Thomas Hospital West in Nashville, what to bring, and what common heart tests involve. English, Gujarati, Hindi.", patients)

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
        + ext("https://youtu.be/YvjEfLMvYo0", "Watch the Heart Tank session") + "</p>") + \
    sec("editorials", "Editorials about this work", "<p>Editorials that journals published on papers Dr. Patel co-authored.</p><ul class='refs'>" + "".join(
        f'<li>{ext(doi(d), e(t))}<p>{c}</p><p class="on">On: {ext(pub_url(BY[on]), e(BY[on]["title"]))}</p></li>' for t, c, d, on in EDITORIALS) + "</ul>") + \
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
<p>Papers with a PubMed number were checked against PubMed in December 2026. Other researchers also publish as N Patel, so his name is shown in bold where he is the author meant. Global Burden of Disease papers list their authors as a collaborator group.</p>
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


cv = head("Neel Navinkumar Patel, MD", "Curriculum vitae. Cardiovascular Disease Fellow, University of Tennessee Health Science Center, Nashville.") + \
    '<div class="wrap noprint"><p><a class="btn" href="/cv/Neel-N-Patel-MD-CV.pdf" download>Download CV (PDF)</a></p></div>' + \
    '<div class="wrap printonly"><p>npate114@uthsc.edu<br>NPI 1679140479<br>ORCID 0000-0003-0738-998X</p></div>' + \
    sec("training", "Education and training", rows([
        ("2024 to 2027", "Fellowship, Cardiovascular Disease", "University of Tennessee Health Science Center, Nashville, and Ascension Saint Thomas Hospital. ACGME accredited, July 2024 to June 2027. Program director: Timir K. Paul, MD, PhD, MPH."),
        ("2021 to 2024", "Residency, Internal Medicine", "New York Medical College at Landmark Medical Center, Woonsocket, Rhode Island. ACGME accredited. Included an elective in cardiac electrophysiology at Rhode Island Hospital, Brown University."),
        ("2014 to 2020", "Medical degree (MBBS)", "B.J. Medical College and Civil Hospital, Gujarat University, Ahmedabad, India."),
    ])) + \
    sec("certs", "Certification", rows([
        ("December 2026", "Nuclear cardiology, examination passed", "Certification Board of Nuclear Cardiology (testamur)."),
        ("September 2026", "Adult echocardiography, examination passed", "National Board of Echocardiography, ASCeXAM (testamur)."),
        ("July 2026", "Radionuclide authorized user training course", ""),
        ("June 2026", "Advanced and basic cardiac life support", ""),
        ("October 2024", "Board certified, internal medicine", "American Board of Internal Medicine. " + ext("https://www.abim.org/verify-physician/", "Verify with ABIM") + "."),
        ("October 2020", "ECFMG certified", "Educational Commission for Foreign Medical Graduates. USMLE Steps 1, 2 CK and 3 completed."),
    ])) + \
    sec("clinical", "Clinical skills", """<p>Developed in residency and fellowship training:</p>
<ul><li>Transthoracic and transesophageal echocardiography</li><li>Nuclear stress testing, SPECT and PET</li><li>Coronary CT angiography</li><li>Vascular ultrasound</li><li>Left and right heart catheterization and coronary angiography</li><li>Pericardiocentesis</li></ul>
<p>Clinical interests: multimodality imaging, preventive cardiology and lipids, hypertrophic cardiomyopathy, cardiac amyloidosis, cardio-oncology.</p>""") + \
    sec("editorial", "Editorial roles", rows([
        ("2027 to 2029", "Associate Editor, <i>European Heart Journal Open</i>", "European Society of Cardiology, Oxford University Press."),
        ("Since 2025", "Section Editor, <i>Journal of Precision Health</i>", "Editorial board member from April 2025; Section Editor from December 2026."),
        ("Since 2025", "Editorial Board Member, <i>Cardiovascular Diagnosis and Therapy</i>", ext("https://cdt.amegroups.org/post/view/reviewer-of-the-month-2025", "Reviewer of the Month") + ", April 2025."),
        ("Since 2026", "Early Career Editorial Board Member, <i>Heart Surgery Forum</i>", ""),
        ("2025", "Guest Editor, <i>Cureus</i>", ext("https://www.cureus.com/collections/125", "Digital Frontiers in Cardiovascular Care: AI, Big Data, and Beyond") + "."),
        ("Other boards", "Editorial board and executive editor roles", "<i>AI Med</i>, <i>Archives of Clinical Case Reports</i>, <i>Current Trends in Cardiology</i>, <i>Journal of Clinical Cardiology and Case Reports</i>, <i>Opensource: Cardiology</i>."),
    ])) + \
    sec("review", "Peer review and judging", rows([
        ("2026 to 2027", "Abstract reviewer, American College of Physicians", "Internal Medicine Meeting 2027."),
        ("2026", "Abstract and case reviewer, American College of Cardiology", "ACC.27 with the World Congress of Cardiology."),
        ("2025", "Judge, World Conference of Medical Student Research", "<i>International Journal of Medical Students</i>."),
        ("Since 2021", "Journal peer reviewer", "<i>PLOS ONE</i>, <i>Annals of Medicine</i>, <i>BMC Cardiovascular Disorders</i>, <i>BMC Pulmonary Medicine</i>, <i>BMC Anesthesiology</i>, <i>Cardiovascular Diagnosis and Therapy</i>, <i>Cureus</i>, <i>Current Hypertension Reviews</i>, <i>European Cardiology Review</i>, <i>Frontiers in Cardiovascular Medicine</i>, <i>Frontiers in Surgery</i>, <i>Journal of Cardiothoracic Surgery</i>, <i>Journal of Clinical Ultrasound</i>, <i>World Journal of Cardiology</i> and others."),
    ])) + \
    sec("honors", "Honors", rows([
        ("2026", "Champion, ACC Tennessee Chapter Jeopardy", "Team member. The team represents Tennessee at the national competition at ACC.27."),
        ("2026", "Guardian Angel Award, Ascension Saint Thomas", "Recipient chosen by a patient."),
        ("2026", "Finalist, ACC Heart Tank Tournament of Champions", "ACC.26, New Orleans."),
        ("2025", "Winner, ACC Heart Tank for the Cardiovascular Investigator", ext("https://www.acc.org/Education-and-Meetings/Meetings/Meeting-Items/2025/07/01/Webinar-Heart-Tank-Interventional-Cardiology", "Interventional cardiology competition") + ", for RAD-SAFE."),
        ("2025", "University of Tennessee travel award", "To represent the university at the ACC annual meeting."),
        ("2024", "Second place, poster competition", "ACC Tennessee Chapter annual meeting."),
        ("2023", "Third place, MIT Grand Hack", "Early cancer detection track, with ClipCancer."),
        ("Residency", "First and second prizes, poster competition", "ACC West Virginia Chapter."),
        ("Residency", "Program Director's Recognition Award", "For complete follow-up in a heart failure quality improvement project."),
        ("2016", "Dr. P.C. Shah Gold Medal", "Highest score in anatomy among medical schools affiliated with Gujarat University."),
        ("2014", "Ranked 4th of more than 50,000 applicants", "Gujarat State medical school merit list."),
    ])) + \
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
    ])) + \
    sec("societies", "Memberships", "<p>American College of Cardiology, American College of Physicians, American Heart Association, American Medical Association, American Society of Echocardiography, American Society of Nuclear Cardiology, American Society for Preventive Cardiology, European Society of Cardiology, Heart Failure Society of America, Heart Rhythm Society, Society for Cardiovascular Angiography and Interventions, Society of Cardiovascular Computed Tomography, Tennessee Medical Association.</p>") + \
    sec("pubs", "Publications", f'<p>{npub} journal articles and {len(ABS)} published conference abstracts, cited more than 3,000 times (Google Scholar, December 2026). The complete list is at <a href="/publications/">{SITE.replace("https://", "")}/publications</a>.</p>') + \
    sec("lang", "Languages", "<p>English, Gujarati, Hindi.</p>") + print_list()
page("/cv/", "CV | Neel N. Patel, MD, Cardiovascular Disease Fellow",
     "Training, board certification, editorial roles, honors and service of Neel N. Patel, MD, cardiology fellow in Nashville. Download the CV as a PDF.", cv, cls="cv")

# ---------- media ----------
media = head("Talks and media", "Interviews, podcasts, panels and presentations.") + \
    sec("watch", "Watch and listen", rows([
        ("December 2025", ext("https://youtu.be/YvjEfLMvYo0", "ACC Heart Tank: interventional cardiology"), "Dr. Patel presents RAD-SAFE, a radiation safety bundle for the cath lab. Video, American College of Cardiology."),
        ("September 2025", ext("https://www.cardionerds.com/426-case-report-a-ruptured-saccular-aortic-aneurysm-into-the-right-ventricle-university-of-tennessee-nashville/", "CardioNerds episode 426"), "A ruptured aortic aneurysm into the right ventricle, with Drs. Victoria Odeleye, Jay Ramsay and Andrew Zurick. Also on " + ext("https://open.spotify.com/episode/7hGQTGB5iag3BHfwMJ2AVt", "Spotify") + "."),
        ("March 2025", ext("https://youtu.be/cJWLCds-bfU", "Reading the ECG with AI: interview with Dr. Antonius Büscher"), "Dr. Patel interviews the investigator for the ACC's FITs On The Go series at ACC.25 in Chicago. Video."),
    ])) + \
    sec("press", "In the press", rows([
        ("Interview", ext("https://meditechtoday.com/ai-in-healthcare-expert-tips-for-patient-data-communication/", "AI in healthcare: expert tips for patient data communication"), "Meditech Today."),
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
        ("September 2022", "Frailty in surgical aortic valve replacement", "Co-author, oral abstract. TCT 2022, Boston."),
    ])) + \
    sec("speaking", "Speaking and interviews", '<p>For talks, panels or comment on cardiac imaging, outcomes research or AI in cardiology, <a href="/contact/">contact Dr. Patel</a>. A portrait is <a href="/assets/neel-patel.jpg" download>available to download</a>.</p>')
page("/media/", "Talks and Media | Neel N. Patel, MD",
     "Videos, podcasts, press and talks featuring Neel N. Patel, MD: ACC Heart Tank, CardioNerds, FITs On The Go and more.", media)

# ---------- contact ----------
MAIL = "npate114@uthsc.edu"
contact = head("Contact", "For research, editorial, speaking and professional inquiries.") + \
    sec("email", "Email", f'<p class="mail"><a href="mailto:{MAIL}">{MAIL}</a> <button type="button" data-copy="{MAIL}" hidden>Copy</button></p>'
        '<p>If you are a patient, please contact the hospital or your clinic instead. <a href="/patients/#visit">How to reach the care team</a></p>') + \
    sec("post", "Mail", "<address>Neel N. Patel, MD<br>Department of Cardiovascular Medicine<br>University of Tennessee Health Science Center, Nashville<br>Ascension Saint Thomas Hospital West<br>4220 Harding Pike<br>Nashville, TN 37205</address>") + \
    sec("profiles", "Profiles and records", "<p>Several physicians and researchers are named Neel Patel. These records belong to the Dr. Patel on this site.</p><ul class='plain two'>"
        + "".join(f"<li>{ext(u, n)}<br>{e(d)}</li>" for n, u, d in PROFILES) + "</ul><p>He publishes as Neel N. Patel, Neel Navinkumar Patel, Patel NN and Patel N.</p>")
page("/contact/", "Contact | Neel N. Patel, MD",
     "Email, mailing address, ORCID, Google Scholar, NPI and other profiles for Neel N. Patel, MD, Nashville.", contact)

page("/404.html", "Page not found | Neel N. Patel, MD", "This page does not exist.", head("Page not found", "The address may have changed.")
     + '<div class="wrap"><p>Try the <a href="/">home page</a>, the <a href="/publications/">publication list</a> or <a href="/contact/">contact details</a>.</p></div>')

paths = ["/"] + [h for h, _ in NAV]
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{UPDATED}</lastmod></url>\n" for p in paths) + "</urlset>\n")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
(ROOT / ".nojekyll").write_text("")
print("built", len(paths) + 1, "pages;", npub, "papers;", len(ABS), "abstracts")
