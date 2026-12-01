"""M4 corpus: skill lists drawn from role profiles.

Each profile is a list of *slots*; a slot holds interchangeable options (a team uses
one relational database, one frontend framework…). A document samples a profile and
fills most slots with one option. Interchangeable skills therefore rarely co-occur
but share neighbours — the second-order signal PPMI + SVD turns into similarity.

This is hand-authored domain knowledge (like lexicon.RELATED), compressed by the
model; it is replaced by real co-occurrence as opted-in data accumulates."""

from __future__ import annotations

from . import common as C

SHARED = [
    ["Git", "GitHub", "GitLab"],
    ["Agile", "Scrum", "Kanban"],
    ["Jira", "Confluence"],
    ["Communication", "Teamwork", "Problem solving"],
]
PROFILES = {
    "backend_py": [
        ["Python"],
        ["Django", "Flask", "FastAPI"],
        ["Django REST Framework", "REST APIs", "GraphQL"],
        ["PostgreSQL", "MySQL", "SQL Server", "SQLite"],
        ["Redis", "Caching"],
        ["Celery", "Message queues", "Kafka"],
        ["Docker"],
        ["AWS", "GCP", "Azure"],
        ["Pytest", "Unit testing", "TDD"],
        ["Linux", "Nginx"],
    ],
    "backend_js": [
        ["Node.js"],
        ["Express", "NestJS"],
        ["TypeScript", "JavaScript"],
        ["PostgreSQL", "MySQL", "MongoDB"],
        ["Redis"],
        ["REST APIs", "GraphQL"],
        ["Docker"],
        ["AWS", "GCP", "Azure"],
        ["Jest", "Unit testing"],
    ],
    "backend_jvm": [
        ["Java", "Kotlin", "Scala"],
        ["Spring"],
        ["PostgreSQL", "MySQL", "Oracle", "SQL Server"],
        ["Kafka", "Message queues"],
        ["Microservices", "Distributed systems"],
        ["JUnit", "Unit testing"],
        ["Docker", "Kubernetes"],
        ["AWS", "Azure", "GCP"],
    ],
    "backend_dotnet": [
        ["C#"],
        [".NET"],
        ["SQL Server", "PostgreSQL"],
        ["Azure", "AWS"],
        ["REST APIs"],
        ["Unit testing", "TDD"],
        ["Microservices"],
    ],
    "systems": [
        ["Go", "Rust", "C++", "C"],
        ["Linux"],
        ["Distributed systems", "Networking"],
        ["gRPC", "REST APIs"],
        ["Kubernetes", "Docker"],
        ["Performance optimization", "Algorithms"],
        ["Prometheus", "Observability"],
    ],
    "frontend": [
        ["React", "Vue", "Angular", "Svelte"],
        ["Next.js", "Redux"],
        ["TypeScript", "JavaScript"],
        ["HTML"],
        ["CSS", "Tailwind CSS", "Bootstrap"],
        ["Jest", "Cypress", "Playwright"],
        ["Responsive design", "Accessibility"],
        ["Figma"],
        ["Vercel", "Netlify"],
    ],
    "mobile": [
        ["Swift", "Kotlin", "Dart"],
        ["Flutter", "React Native"],
        ["Firebase"],
        ["REST APIs", "GraphQL"],
        ["UI design"],
        ["Unit testing", "Test automation"],
    ],
    "devops": [
        ["Docker"],
        ["Kubernetes"],
        ["Terraform", "Ansible", "Infrastructure as Code"],
        ["AWS", "Azure", "GCP"],
        ["Jenkins", "GitHub Actions", "GitLab CI", "CI/CD"],
        ["Prometheus", "Grafana", "Datadog", "Observability"],
        ["Linux", "Bash"],
        ["Python", "Go"],
        ["Nginx", "Networking"],
    ],
    "data_eng": [
        ["Python", "Scala"],
        ["Spark", "Databricks", "Hadoop"],
        ["Airflow", "dbt"],
        ["Kafka"],
        ["Snowflake", "BigQuery", "Redshift"],
        ["SQL"],
        ["ETL", "Data warehousing", "Data modeling"],
        ["AWS", "GCP", "Azure"],
    ],
    "analyst": [
        ["SQL"],
        ["Excel", "Google Sheets"],
        ["Tableau", "Power BI", "Looker"],
        ["Python", "R"],
        ["Pandas"],
        ["Data analysis", "Reporting", "KPIs"],
        ["Statistics", "A/B testing"],
        ["Data visualization"],
        ["BigQuery", "Snowflake", "Redshift"],
    ],
    "ds": [
        ["Python", "R"],
        ["Pandas", "NumPy"],
        ["scikit-learn"],
        ["Machine learning", "Statistics", "Regression", "Feature engineering"],
        ["Matplotlib", "Seaborn"],
        ["SQL"],
        ["A/B testing", "Forecasting", "Time series"],
        ["Data analysis"],
    ],
    "ml_eng": [
        ["Python"],
        ["PyTorch", "TensorFlow", "Keras"],
        ["Deep learning", "Machine learning"],
        ["Computer vision", "NLP"],
        ["MLOps"],
        ["Docker", "Kubernetes"],
        ["AWS", "GCP"],
        ["NumPy", "Pandas"],
        ["OpenCV", "Hugging Face"],
    ],
    "genai": [
        ["Python"],
        ["LLMs", "Generative AI"],
        ["Prompt engineering"],
        ["LangChain", "Hugging Face"],
        ["NLP"],
        ["FastAPI", "Flask"],
        ["Elasticsearch"],
    ],
    "nosql": [
        ["MongoDB", "DynamoDB", "Cassandra"],
        ["Redis", "Elasticsearch"],
        ["Node.js", "Python", "Java"],
        ["Distributed systems", "Caching"],
        ["AWS"],
    ],
    "qa": [
        ["Selenium", "Cypress", "Playwright"],
        ["Test automation"],
        ["Jest", "Pytest", "JUnit"],
        ["Unit testing", "TDD"],
        ["Postman", "REST APIs"],
        ["CI/CD", "Jenkins", "GitHub Actions"],
        ["JavaScript", "Python", "Java"],
    ],
    "design": [
        ["Figma"],
        ["UI design", "UX design"],
        ["Prototyping", "Wireframing"],
        ["User research"],
        ["Accessibility", "Responsive design"],
        ["HTML", "CSS"],
    ],
    "research_ux": [
        ["User research"],
        ["UX design"],
        ["Market research", "A/B testing"],
        ["Prototyping", "Wireframing"],
        ["Figma"],
        ["Data analysis", "Statistics"],
    ],
    "pm": [
        ["Product management", "Project management"],
        ["Roadmapping"],
        ["Stakeholder management"],
        ["Agile", "Scrum", "Kanban"],
        ["Jira", "Confluence"],
        ["User research", "Requirements gathering"],
        ["KPIs", "A/B testing"],
    ],
    "project": [
        ["Project management"],
        ["Stakeholder management"],
        ["Risk management", "Budgeting"],
        ["Agile", "Scrum", "Kanban"],
        ["Reporting"],
        ["Jira", "Confluence"],
    ],
    "marketing": [
        ["Digital marketing"],
        ["SEO", "Content marketing", "Social media marketing"],
        ["Google Analytics"],
        ["CRM"],
        ["A/B testing"],
        ["Market research"],
        ["Excel", "Google Sheets"],
    ],
    "sales": [
        ["Sales"],
        ["Negotiation"],
        ["CRM"],
        ["Customer success", "Customer support"],
        ["Stakeholder management"],
        ["KPIs", "Reporting"],
    ],
    "finance": [
        ["Accounting"],
        ["Budgeting", "Financial modeling"],
        ["Excel", "Google Sheets"],
        ["ERP"],
        ["Reporting", "KPIs"],
        ["Compliance", "Risk management"],
        ["Power BI", "Tableau"],
    ],
    "ops": [
        ["Operations", "Supply chain", "Procurement"],
        ["Six Sigma"],
        ["ERP"],
        ["Excel"],
        ["KPIs", "Reporting"],
        ["Project management"],
    ],
    "bi": [
        ["Power BI", "Tableau", "Looker"],
        ["SQL"],
        ["SQL Server", "PostgreSQL", "Oracle", "MySQL"],
        ["Data warehousing", "Data modeling"],
        ["Excel"],
        ["Reporting", "KPIs"],
    ],
    "php_web": [["PHP"], ["Laravel"], ["MySQL", "PostgreSQL"], ["JavaScript", "jQuery"], ["HTML", "CSS", "Bootstrap"]],
    "ruby_web": [["Ruby"], ["Ruby on Rails"], ["PostgreSQL", "MySQL"], ["Redis"], ["Heroku", "AWS"], ["JavaScript"]],
    "scientific": [
        ["Python", "MATLAB", "R"],
        ["NumPy", "Pandas"],
        ["Statistics", "Regression"],
        ["Matplotlib", "Data visualization"],
        ["C++", "C"],
    ],
    "serverless": [
        ["Serverless", "AWS Lambda"],
        ["AWS"],
        ["DynamoDB", "S3"],
        ["Node.js", "Python"],
        ["REST APIs", "API design"],
        ["Infrastructure as Code", "Terraform"],
    ],
}


def document(r) -> list[str]:
    profile = PROFILES[r.choice(sorted(PROFILES))]
    skills = []
    for slot in profile:
        if r.random() < 0.8:
            skills.append(r.choice(slot))
            if len(slot) > 2 and r.random() < 0.12:  # occasionally a second option from the same slot
                skills.append(r.choice(slot))
    for slot in SHARED:
        if r.random() < 0.25:
            skills.append(r.choice(slot))
    return sorted(set(skills))


def generate(n_docs: int = 30000, seed: int = 51) -> list[dict]:
    r = C.rng(seed)
    return [C.row(", ".join(doc), skills=doc) for doc in (document(r) for _ in range(n_docs))]
