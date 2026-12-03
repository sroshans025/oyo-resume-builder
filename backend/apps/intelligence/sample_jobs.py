"""Sample job descriptions so interview practice and job matching can be tried without pasting one.

The companies are fictional. Each text uses the usual Responsibilities / Requirements headings so the
requirement parser reads it the way it would a real posting."""

SAMPLE_JOBS = [
    {
        "slug": "backend-engineer",
        "title": "Backend Engineer",
        "company": "Northwind Payments",
        "field": "Technology",
        "text": "Backend Engineer\nNorthwind Payments\n\nWe build the payment APIs used by thousands of merchants and need a backend engineer to help us scale them.\n\nResponsibilities\n- Build and maintain REST APIs and background jobs in Python and Django\n- Design PostgreSQL schemas and write efficient queries\n- Review code and improve test coverage, monitoring and reliability\n- Work with product and frontend colleagues to ship features every sprint\n\nRequirements\n- 3+ years of professional experience with Python and Django\n- Strong knowledge of PostgreSQL, REST APIs and Git\n- Experience writing automated tests and using CI/CD\n- Clear written and verbal communication\n\nNice to have\n- Experience with Docker, AWS or Redis\n- Familiarity with payment or financial systems",
    },
    {
        "slug": "frontend-engineer",
        "title": "Frontend Engineer",
        "company": "Brightside Health",
        "field": "Technology",
        "text": "Frontend Engineer\nBrightside Health\n\nJoin the team building the patient portal used every day by clinics across the country.\n\nResponsibilities\n- Build accessible, responsive interfaces in React and TypeScript\n- Turn designs into reusable components and maintain our design system\n- Improve page performance and write unit and end-to-end tests\n- Collaborate with designers and backend engineers\n\nRequirements\n- 3+ years of experience with React, TypeScript, HTML and CSS\n- Understanding of web accessibility (WCAG) and performance\n- Experience with testing tools such as Jest or Playwright\n- Good communication and a collaborative attitude\n\nNice to have\n- Experience with Next.js or GraphQL\n- Experience with a design system",
    },
    {
        "slug": "data-analyst",
        "title": "Data Analyst",
        "company": "Harbour Retail Group",
        "field": "Data",
        "text": "Data Analyst\nHarbour Retail Group\n\nHelp our retail teams make better decisions with trusted data, clear dashboards and honest analysis.\n\nResponsibilities\n- Write SQL to extract and analyse sales, customer and stock data\n- Build dashboards in Tableau or Power BI and keep them accurate\n- Investigate changes in key metrics and present findings to managers\n- Document definitions and improve data quality\n\nRequirements\n- 2+ years of experience in an analyst role\n- Strong SQL and Excel skills\n- Experience with Tableau or Power BI\n- Ability to explain results to non-technical colleagues\n\nNice to have\n- Python or R for analysis\n- Knowledge of A/B testing and statistics",
    },
    {
        "slug": "data-scientist",
        "title": "Data Scientist",
        "company": "Meridian Insurance",
        "field": "Data",
        "text": "Data Scientist\nMeridian Insurance\n\nUse machine learning to improve pricing and claims decisions for millions of customers.\n\nResponsibilities\n- Develop, validate and deploy machine learning models in Python\n- Design experiments and measure business impact\n- Work with engineers to put models into production and monitor them\n- Explain model behaviour and limitations to stakeholders\n\nRequirements\n- MSc or equivalent experience in a quantitative field\n- Strong Python, pandas, scikit-learn and SQL\n- Solid understanding of statistics and model evaluation\n- Experience communicating results to business teams\n\nNice to have\n- Experience with MLOps, Spark or cloud platforms\n- Experience in insurance or financial services",
    },
    {
        "slug": "product-manager",
        "title": "Product Manager",
        "company": "Lumen Software",
        "field": "Product",
        "text": "Product Manager\nLumen Software\n\nOwn the roadmap for our scheduling product and work closely with design and engineering.\n\nResponsibilities\n- Define product strategy and prioritise the backlog using customer evidence\n- Write clear requirements and work with engineers through delivery\n- Track adoption and retention metrics and run experiments\n- Talk to customers every week and share what you learn\n\nRequirements\n- 3+ years of product management experience in software\n- Experience using data and user research to make decisions\n- Excellent stakeholder communication and prioritisation\n- Familiarity with agile delivery\n\nNice to have\n- Experience in B2B SaaS\n- Technical background or SQL skills",
    },
    {
        "slug": "ux-designer",
        "title": "UX Designer",
        "company": "Fieldstone Bank",
        "field": "Design",
        "text": "UX Designer\nFieldstone Bank\n\nDesign clear, accessible digital banking experiences for a diverse set of customers.\n\nResponsibilities\n- Run user research and usability testing and share the findings\n- Create flows, wireframes and prototypes in Figma\n- Work with engineers to deliver and review designs\n- Contribute to our design system and accessibility standards\n\nRequirements\n- 2+ years of experience in UX or product design\n- A portfolio showing research-led process\n- Proficiency in Figma\n- Knowledge of accessibility (WCAG)\n\nNice to have\n- Experience in regulated industries\n- Basic knowledge of HTML and CSS",
    },
    {
        "slug": "digital-marketing",
        "title": "Digital Marketing Manager",
        "company": "Greenleaf Foods",
        "field": "Marketing",
        "text": "Digital Marketing Manager\nGreenleaf Foods\n\nLead paid, email and social campaigns that grow online orders for a fast-growing food brand.\n\nResponsibilities\n- Plan and run paid search, social and email campaigns within budget\n- Analyse campaign performance and report on return on investment\n- Manage SEO and content with our writers and agency partners\n- Test new channels and improve conversion\n\nRequirements\n- 3+ years of digital marketing experience\n- Hands-on experience with Google Ads, Meta Ads and Google Analytics\n- Strong analytical and copywriting skills\n- Experience managing budgets\n\nNice to have\n- Experience with Klaviyo or HubSpot\n- Experience in e-commerce",
    },
    {
        "slug": "sales-executive",
        "title": "Account Executive",
        "company": "Cobalt Cloud",
        "field": "Sales",
        "text": "Account Executive\nCobalt Cloud\n\nSell our cloud security platform to mid-sized companies and build long-term customer relationships.\n\nResponsibilities\n- Manage the sales cycle from prospecting to close\n- Run discovery calls and product demonstrations\n- Maintain accurate pipeline forecasts in Salesforce\n- Work with customer success to support renewals and expansion\n\nRequirements\n- 2+ years of B2B sales experience, ideally in software\n- Track record of meeting or exceeding quota\n- Excellent communication and negotiation skills\n- Experience with Salesforce or a similar CRM\n\nNice to have\n- Knowledge of cybersecurity or cloud markets",
    },
    {
        "slug": "financial-analyst",
        "title": "Financial Analyst",
        "company": "Atlas Manufacturing",
        "field": "Finance",
        "text": "Financial Analyst\nAtlas Manufacturing\n\nSupport the finance leadership team with budgeting, forecasting and performance reporting.\n\nResponsibilities\n- Prepare monthly management reports and variance analysis\n- Build and maintain budgets and rolling forecasts\n- Model scenarios and support investment decisions\n- Improve reporting processes and controls\n\nRequirements\n- Degree in finance, accounting or economics; progress towards CIMA, ACCA or CFA is a plus\n- 2+ years of experience in financial analysis or FP&A\n- Advanced Excel and financial modelling\n- Strong attention to detail and communication\n\nNice to have\n- Experience with SAP or Power BI\n- Manufacturing industry experience",
    },
    {
        "slug": "project-manager",
        "title": "Project Manager",
        "company": "Skyline Construction",
        "field": "Operations",
        "text": "Project Manager\nSkyline Construction\n\nDeliver commercial building projects on time, on budget and safely.\n\nResponsibilities\n- Plan projects, schedules, budgets and resources\n- Manage risks, suppliers and subcontractors\n- Report progress to clients and senior managers\n- Ensure health and safety compliance\n\nRequirements\n- 4+ years of project management experience\n- Knowledge of PRINCE2 or PMP methods\n- Experience managing budgets and stakeholders\n- Strong leadership and negotiation skills\n\nNice to have\n- Experience with MS Project or Primavera",
    },
    {
        "slug": "hr-generalist",
        "title": "HR Generalist",
        "company": "Orchard Education Trust",
        "field": "Human Resources",
        "text": "HR Generalist\nOrchard Education Trust\n\nBe the day-to-day HR partner for school leaders, covering recruitment, relations and development.\n\nResponsibilities\n- Run fair and structured recruitment from advert to onboarding\n- Advise managers on employee relations and policy\n- Maintain HR records and reporting accurately\n- Support learning and development and wellbeing initiatives\n\nRequirements\n- 2+ years of HR experience; CIPD qualification preferred\n- Knowledge of employment law\n- Excellent discretion and communication skills\n- Experience with an HRIS\n\nNice to have\n- Experience in the education or public sector",
    },
    {
        "slug": "customer-support",
        "title": "Customer Support Specialist",
        "company": "Pebble Apps",
        "field": "Support",
        "text": "Customer Support Specialist\nPebble Apps\n\nHelp customers get the most from our mobile apps and turn their feedback into improvements.\n\nResponsibilities\n- Respond to customer enquiries by email, chat and phone\n- Troubleshoot issues and escalate bugs with clear reproduction steps\n- Maintain the help centre and share trends with product teams\n- Meet response-time and satisfaction targets\n\nRequirements\n- 1+ years of customer-facing experience\n- Excellent written communication and empathy\n- Comfortable learning software quickly\n- Experience with Zendesk or Intercom\n\nNice to have\n- Second language\n- Basic SQL or API knowledge",
    },
    {
        "slug": "registered-nurse",
        "title": "Registered Nurse",
        "company": "St. Anne's Community Hospital",
        "field": "Healthcare",
        "text": "Registered Nurse\nSt. Anne's Community Hospital\n\nProvide safe, compassionate care to patients on our busy medical ward.\n\nResponsibilities\n- Assess, plan and deliver patient care in line with clinical guidelines\n- Administer medication and monitor patients' condition\n- Communicate clearly with patients, families and the multidisciplinary team\n- Maintain accurate records and uphold safeguarding standards\n\nRequirements\n- Current nursing registration (NMC or equivalent)\n- Experience in an acute or medical ward\n- Strong clinical judgement and communication\n- Ability to work shifts and under pressure\n\nNice to have\n- Mentoring experience\n- Basic life support certification",
    },
    {
        "slug": "devops-engineer",
        "title": "DevOps Engineer",
        "company": "Quartz Logistics",
        "field": "Technology",
        "text": "DevOps Engineer\nQuartz Logistics\n\nOwn the cloud infrastructure and deployment pipelines behind our logistics platform.\n\nResponsibilities\n- Build and maintain CI/CD pipelines and infrastructure as code\n- Manage Kubernetes and Docker workloads on AWS\n- Improve monitoring, alerting and incident response\n- Work with developers to improve reliability and security\n\nRequirements\n- 3+ years of DevOps or SRE experience\n- Strong knowledge of AWS, Docker, Kubernetes and Terraform\n- Experience with Linux, Git and CI/CD tooling\n- Scripting skills in Python or Bash\n\nNice to have\n- Experience with Prometheus and Grafana\n- Security or compliance experience",
    },
    {
        "slug": "graduate-software",
        "title": "Graduate Software Engineer",
        "company": "Evergreen Technologies",
        "field": "Technology",
        "text": "Graduate Software Engineer\nEvergreen Technologies\n\nA two-year graduate programme for new engineers, with mentoring and rotations across product teams.\n\nResponsibilities\n- Write and test code in a supported team environment\n- Learn our engineering practices through code review and pairing\n- Rotate across product teams during the programme\n- Contribute ideas in sprint planning and retrospectives\n\nRequirements\n- Degree in computer science or a related subject\n- Projects or internships using Python, Java or JavaScript\n- Understanding of data structures, Git and SQL\n- Curiosity and strong teamwork\n\nNice to have\n- Open-source or hackathon experience",
    },
]

SAMPLE_BY_SLUG = {j["slug"]: j for j in SAMPLE_JOBS}
