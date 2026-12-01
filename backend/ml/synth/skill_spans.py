"""M3 synthetic data: sentences with character spans for every skill mention.

Skills come from the lexicon (canonical names and aliases) and from TRAIN_TOOLS — real
tool names deliberately absent from the lexicon, so the tagger learns *contexts* that
signal a skill. ml.models.m3_skill_tagger.training_rows() drops any TRAIN_TOOLS entry
that appears in the hand-written test set, so test-time tools are always unseen."""

from __future__ import annotations

from apps.intelligence.lexicon import RAW

from . import common as C

TRAIN_TOOLS = [
    "Bitbucket",
    "TeamCity",
    "Bamboo",
    "Octopus Deploy",
    "Splunk",
    "New Relic",
    "Sentry",
    "Kibana",
    "Logstash",
    "Fluentd",
    "Consul",
    "Nomad",
    "Vagrant",
    "Packer",
    "Pulumi",
    "Argo CD",
    "Istio",
    "Linkerd",
    "Envoy",
    "Traefik",
    "HAProxy",
    "Varnish",
    "Memcached",
    "CouchDB",
    "Neo4j",
    "InfluxDB",
    "TimescaleDB",
    "MariaDB",
    "CockroachDB",
    "Presto",
    "Trino",
    "Flink",
    "Beam",
    "NiFi",
    "Kinesis",
    "Pub/Sub",
    "Dataflow",
    "Glue",
    "Athena",
    "EMR",
    "SageMaker",
    "Vertex AI",
    "CatBoost",
    "spaCy",
    "NLTK",
    "Gensim",
    "Plotly",
    "Bokeh",
    "Streamlit",
    "Dash",
    "Ember",
    "Backbone",
    "Alpine.js",
    "Lit",
    "Gatsby",
    "Nuxt",
    "Astro",
    "Ionic",
    "Xamarin",
    "Cordova",
    "Mocha",
    "Chai",
    "Jasmine",
    "Karma",
    "Puppeteer",
    "Appium",
    "TestRail",
    "Gatling",
    "Locust",
    "SonarQube",
    "Veracode",
    "Burp Suite",
    "Wireshark",
    "Nmap",
    "Metasploit",
    "Okta",
    "Auth0",
    "Keycloak",
    "Pipedrive",
    "Zoho",
    "Freshdesk",
    "ServiceNow",
    "Workday",
    "BambooHR",
    "Greenhouse",
    "Lever",
    "NetSuite",
    "Dynamics 365",
    "Tally",
    "FreeAgent",
    "Marketo",
    "Pardot",
    "Hootsuite",
    "Buffer",
    "Semrush",
    "Ahrefs",
    "Moz",
    "Hotjar",
    "Amplitude",
    "Heap",
    "Segment",
    "Braze",
    "Iterable",
    "InDesign",
    "Lightroom",
    "Sketch",
    "InVision",
    "Miro",
    "Lucidchart",
    "Balsamiq",
    "Axure",
    "Blender",
    "Maya",
    "Cinema 4D",
    "Houdini",
    "Unreal Engine",
    "Godot",
    "DaVinci Resolve",
    "Final Cut Pro",
    "Audition",
    "Pro Tools",
    "Ableton Live",
    "Moodle",
    "Blackboard",
    "Canvas LMS",
    "Seesaw",
    "EMIS",
    "Cerner",
    "Meditech",
    "Athenahealth",
    "Fusion 360",
    "CATIA",
    "Inventor",
    "SketchUp",
    "Rhino",
    "Grasshopper",
    "Civil 3D",
    "ETABS",
    "SAP2000",
    "Primavera",
    "Smartsheet",
    "Monday.com",
    "ClickUp",
    "Basecamp",
    "Airtable",
    "Coda",
    "Loom",
    "Retool",
    "Bubble",
    "Glide",
    "Make",
    "n8n",
    "Postmark",
    "SendGrid",
    "Plaid",
    "Adyen",
    "Braintree",
    "Square Online",
    "WooCommerce",
    "Magento",
    "BigCommerce",
    "Wix",
    "Squarespace",
]
COMPANIES = [
    "Amazon",
    "Google",
    "Microsoft",
    "Apple",
    "Netflix",
    "Spotify",
    "Uber",
    "Airbnb",
    "Deloitte",
    "KPMG",
    "Accenture",
    "IBM",
    "Oracle Corporation",
    "Tesla",
    "Shopify Inc.",
]
TITLES = [
    "Software Engineer",
    "Data Analyst",
    "Product Manager",
    "Nurse",
    "Teacher",
    "Account Executive",
    "Designer",
    "Accountant",
]
SKILL_TEMPLATES = [
    "Experience with {a} and {b}",
    "Built tools in {a}",
    "Hands-on experience using {a}",
    "Proficiency in {a}",
    "Familiarity with {a} or {b} is a plus",
    "Designed workflows in {a} and {b}",
    "Migrated from {a} to {b}",
    "Automated reports with {a}",
    "Deployed services on {a} using {b}",
    "Strong {a} skills",
    "Knowledge of {a}, {b} and {c}",
    "Created dashboards in {a}",
    "Managed records in {a}",
    "Wrote tests in {a}",
    "Configured {a} for the team",
    "Tools: {a}, {b}, {c}",
    "{a} certified",
    "Used {a} daily",
    "Trained colleagues on {a}",
    "Integrated {a} with {b}",
    "Moved our stack to {a}",
    "Shipped features with {a} and {b}",
    "Analysed data in {a}",
    "Ran campaigns in {a}",
]
NEGATIVES = [
    "Worked at {co} as a {title}",
    "Joined {co} in 2021",
    "Promoted to {title} after a year",
    "Partnered with {co} on a pilot",
    "We go live next quarter",
    "Excel at managing stakeholder expectations",
    "Organised express deliveries for clients",
    "Led the spring hiring drive",
    "Strong communication skills",
    "Managed a team of {n}",
    "Graduated in {y}",
    "Helped organise team events",
    "Our {title} team doubled in size",
    "Presented quarterly results to the board",
    "Reduced costs by {n}% across the region",
    "Responsible for the office move",
    "Hired {n} people in {y}",
]


def _surface_forms() -> list[str]:
    forms = []
    for items in RAW.values():
        for item in items:
            forms.extend(p.strip() for p in item.split("|") if p.strip())
    return forms


def sentence(r, tools: list[str], forms: list[str]) -> dict:
    if r.random() < 0.25:
        text = r.choice(NEGATIVES).format(
            co=r.choice(COMPANIES), title=r.choice(TITLES), n=r.randint(2, 40), y=r.randint(2015, 2025)
        )
        return C.row(text, spans=[])
    template = r.choice(SKILL_TEMPLATES)
    slots = [s for s in ("a", "b", "c") if "{" + s + "}" in template]
    fills = {}
    for s in slots:
        fills[s] = r.choice(tools) if r.random() < 0.45 else r.choice(forms)
    text, spans, i = "", [], 0
    while i < len(template):
        if template[i] == "{":
            key = template[i + 1]
            start = len(text)
            text += fills[key]
            spans.append([start, len(text)])
            i += 3
        else:
            text += template[i]
            i += 1
    if r.random() < 0.3:
        b = r.choice(C.BULLETS)
        spans = [[s + len(b), e + len(b)] for s, e in spans]
        text = b + text
    return C.row(text, spans=spans)


def generate(n: int = 9000, seed: int = 61, exclude: set[str] | None = None) -> list[dict]:
    r = C.rng(seed)
    exclude = {e.lower() for e in (exclude or set())}
    tools = [t for t in TRAIN_TOOLS if t.lower() not in exclude]
    forms = _surface_forms()
    return [sentence(r, tools, forms) for _ in range(n)]
