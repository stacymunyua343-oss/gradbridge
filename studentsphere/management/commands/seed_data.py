"""Create reusable sample interests, certifications, and Kenyan graduate opportunities."""

from datetime import timedelta
from urllib.parse import quote_plus

from django.core.management.base import BaseCommand
from django.utils import timezone

from studentsphere.models import Article, Certification, Event, Interest, Job, ShortCourse


INTERESTS = (
    (
        "Coding",
        "coding",
        "Software engineering, cloud development, APIs, web & mobile systems.",
    ),
    (
        "Finance",
        "finance",
        "Accounting, corporate finance, investment analysis, auditing, and FinTech.",
    ),
    (
        "Design",
        "design",
        "UI/UX product design, brand systems, visual storytelling, and user research.",
    ),
    (
        "Engineering",
        "engineering",
        "Civil, electrical, mechanical, industrial, and systems engineering pathways.",
    ),
    (
        "Healthcare",
        "healthcare",
        "Clinical practice, public health, health informatics, and biomedical research.",
    ),
    (
        "Marketing",
        "marketing",
        "Digital strategy, SEO/SEM, brand management, analytics, and growth campaigns.",
    ),
    (
        "Data Science",
        "data-science",
        "Data analytics, machine learning, business intelligence, and statistical modeling.",
    ),
    (
        "Law",
        "law",
        "Legal practice, research, advocacy, compliance, and access to justice.",
    ),
    (
        "Legal Tech",
        "legal-tech",
        "Technology-enabled legal services, legal operations, privacy, and digital justice.",
    ),
    (
        "Policy",
        "policy",
        "Public policy, governance, regulatory analysis, and evidence-based decision making.",
    ),
    (
        "Artificial Intelligence",
        "artificial-intelligence",
        "Responsible AI, machine learning, automation, and applied data products.",
    ),
    (
        "Software Engineering",
        "software-engineering",
        "Building reliable software products, services, and developer platforms.",
    ),
)

CERTIFICATIONS = {
    "coding": [
        {
            "name": "AWS Certified Cloud Practitioner",
            "slug": "aws-cloud-practitioner",
            "provider": "Amazon Web Services (AWS)",
            "level": Certification.BEGINNER,
            "duration": "4–6 weeks",
            "cost_estimate": "$100 (student discounts available)",
            "description": "Validates foundational cloud fluency, AWS core services, security, and architecture basics valued by software teams.",
            "url": "https://aws.amazon.com/certification/certified-cloud-practitioner/",
            "keywords": "aws, cloud, python, devops, linux, rest api, backend, software",
            "recommended_for_courses": "computer science, software engineering, information technology, informatics, computing",
        },
        {
            "name": "Meta Front-End & React Developer Certificate",
            "slug": "meta-frontend-react-developer",
            "provider": "Meta / Coursera",
            "level": Certification.INTERMEDIATE,
            "duration": "3–5 months",
            "cost_estimate": "Financial aid available",
            "description": "Hands-on training in React, modern JavaScript, responsive HTML/CSS, accessibility, and portfolio-ready web applications.",
            "url": "https://www.coursera.org/professional-certificates/meta-front-end-developer",
            "keywords": "react, javascript, html, css, frontend, git, ui, web development",
            "recommended_for_courses": "computer science, software engineering, information technology, web, computing",
        },
        {
            "name": "AWS Certified Solutions Architect – Associate",
            "slug": "aws-solutions-architect-associate",
            "provider": "Amazon Web Services (AWS)",
            "level": Certification.ADVANCED,
            "duration": "8–12 weeks",
            "cost_estimate": "$150",
            "description": "Demonstrates ability to design resilient, scalable, cost-optimized cloud systems for production workloads.",
            "url": "https://aws.amazon.com/certification/certified-solutions-architect-associate/",
            "keywords": "aws, architecture, cloud, microservices, security, django, scalability, distributed systems",
            "recommended_for_courses": "computer science, software engineering, telecommunications, information technology",
        },
    ],
    "finance": [
        {
            "name": "CPA (Kenya) Foundation Level – KASNEB",
            "slug": "cpa-kenya-foundation",
            "provider": "KASNEB",
            "level": Certification.BEGINNER,
            "duration": "6 months",
            "cost_estimate": "KES 15,000–25,000",
            "description": "Kenya's premier accountancy credential covering financial accounting, business law, economics, and quantitative analysis.",
            "url": "https://kasneb.or.ke/",
            "keywords": "accounting, cpa, kasneb, financial reporting, excel, audit, taxation, bookkeeping",
            "recommended_for_courses": "finance, accounting, commerce, bcom, economics, business administration, actuarial",
        },
        {
            "name": "ACCA Diploma in Accounting & Business",
            "slug": "acca-accounting-business",
            "provider": "ACCA Global",
            "level": Certification.INTERMEDIATE,
            "duration": "6–12 months",
            "cost_estimate": "Global student tier",
            "description": "Globally recognized finance and management accounting qualification opening doors to multinational firms and Big 4 roles.",
            "url": "https://www.accaglobal.com/",
            "keywords": "acca, ifrs, financial modeling, budgeting, audit, corporate finance, risk",
            "recommended_for_courses": "finance, accounting, commerce, bcom, economics, business",
        },
        {
            "name": "CFA Program – Level I Candidate",
            "slug": "cfa-level-1",
            "provider": "CFA Institute",
            "level": Certification.ADVANCED,
            "duration": "6–9 months",
            "cost_estimate": "Access scholarships available",
            "description": "Gold-standard investment management credential covering equity valuation, fixed income, portfolio management, and ethics.",
            "url": "https://www.cfainstitute.org/",
            "keywords": "cfa, valuation, investment, portfolio, equity, financial modeling, corporate finance, bloomberg",
            "recommended_for_courses": "finance, economics, actuarial, financial engineering, commerce, mathematics",
        },
    ],
    "design": [
        {
            "name": "Google UX Design Professional Certificate",
            "slug": "google-ux-design-certificate",
            "provider": "Google / Coursera",
            "level": Certification.BEGINNER,
            "duration": "3–6 months",
            "cost_estimate": "Financial aid available",
            "description": "End-to-end UX foundations: user research, wireframing, Figma prototyping, usability testing, and portfolio case studies.",
            "url": "https://grow.google/certificates/ux-design/",
            "keywords": "ux, ui, figma, wireframing, prototyping, user research, usability, accessibility",
            "recommended_for_courses": "design, graphic design, media, communication, computer science, architecture, arts",
        },
        {
            "name": "Figma UI Systems & Product Design Credential",
            "slug": "figma-ui-systems-design",
            "provider": "Interaction Design Foundation (IxDF)",
            "level": Certification.INTERMEDIATE,
            "duration": "6–8 weeks",
            "cost_estimate": "Student discount",
            "description": "Builds mastery in scalable design systems, component libraries, responsive layouts, and developer handoff.",
            "url": "https://www.interaction-design.org/",
            "keywords": "design systems, figma, ui design, interaction design, responsive design, typography",
            "recommended_for_courses": "design, multimedia, computer science, software engineering, architecture",
        },
        {
            "name": "NN/g UX Certification",
            "slug": "nng-ux-certification",
            "provider": "Nielsen Norman Group",
            "level": Certification.ADVANCED,
            "duration": "8–12 weeks",
            "cost_estimate": "Premium / Employer-sponsored",
            "description": "Research-backed credential demonstrating mastery in UX strategy, information architecture, and usability leadership.",
            "url": "https://www.nngroup.com/ux-certification/",
            "keywords": "ux strategy, information architecture, heuristics, user testing, product design",
            "recommended_for_courses": "design, human computer interaction, psychology, communication, product",
        },
    ],
    "engineering": [
        {
            "name": "Autodesk Certified Associate in AutoCAD",
            "slug": "autodesk-autocad-associate",
            "provider": "Autodesk",
            "level": Certification.BEGINNER,
            "duration": "4–8 weeks",
            "cost_estimate": "Academic pricing",
            "description": "Proves core 2D/3D drafting, technical drawing, and CAD modeling proficiency required across civil, mechanical, and electrical roles.",
            "url": "https://www.autodesk.com/certification/",
            "keywords": "autocad, cad, drafting, engineering design, blueprint, civil, mechanical, electrical",
            "recommended_for_courses": "civil engineering, mechanical engineering, electrical engineering, mechatronics, architecture",
        },
        {
            "name": "CAPM – Certified Associate in Project Management",
            "slug": "pmi-capm-engineering",
            "provider": "Project Management Institute (PMI)",
            "level": Certification.INTERMEDIATE,
            "duration": "6–10 weeks",
            "cost_estimate": "PMI student rate",
            "description": "Equips engineering students with structured project scheduling, budgeting, risk control, and stakeholder communication.",
            "url": "https://www.pmi.org/certifications/certified-associate-capm",
            "keywords": "project management, capm, pmi, scheduling, risk management, agile, operations",
            "recommended_for_courses": "engineering, construction, industrial, geospatial, manufacturing, telecommunications",
        },
        {
            "name": "EBK Graduate Engineer Readiness & Six Sigma Green Belt",
            "slug": "six-sigma-green-belt-engineering",
            "provider": "ASQ / Engineers Board Readiness",
            "level": Certification.ADVANCED,
            "duration": "8–12 weeks",
            "cost_estimate": "Moderate",
            "description": "Combines quality engineering, process optimization (DMAIC), and technical leadership for manufacturing and infrastructure teams.",
            "url": "https://asq.org/cert/six-sigma-green-belt",
            "keywords": "six sigma, quality assurance, lean, manufacturing, process optimization, reliability, engineering",
            "recommended_for_courses": "mechanical engineering, industrial engineering, civil engineering, electrical engineering, chemical",
        },
    ],
    "healthcare": [
        {
            "name": "Good Clinical Practice (GCP) & Research Ethics",
            "slug": "gcp-clinical-research-ethics",
            "provider": "NIDA / Global Health Network",
            "level": Certification.BEGINNER,
            "duration": "2–3 weeks",
            "cost_estimate": "Free",
            "description": "Essential international standard for ethical clinical trials, patient safety, and public health research studies.",
            "url": "https://globalhealthtrainingcentre.tghn.org/",
            "keywords": "clinical research, gcp, ethics, public health, epidemiology, patient safety, healthcare",
            "recommended_for_courses": "medicine, nursing, pharmacy, public health, biomedical, nutrition, clinical",
        },
        {
            "name": "Health Informatics & Digital Health Systems",
            "slug": "health-informatics-digital-health",
            "provider": "Johns Hopkins / Coursera",
            "level": Certification.INTERMEDIATE,
            "duration": "2–4 months",
            "cost_estimate": "Financial aid available",
            "description": "Bridges clinical care and health data systems including EHR/DHIS2 workflows, interoperability, and healthcare analytics.",
            "url": "https://www.coursera.org/specializations/health-informatics",
            "keywords": "health informatics, ehr, dhis2, public health, healthcare data, telemedicine, hl7",
            "recommended_for_courses": "health informatics, public health, nursing, medicine, biomedical, biotechnology",
        },
        {
            "name": "Certified Public Health & Monitoring Evaluation (M&E)",
            "slug": "public-health-monitoring-evaluation",
            "provider": "AMREF / Global Health eLearning",
            "level": Certification.ADVANCED,
            "duration": "8–12 weeks",
            "cost_estimate": "Scholarship options",
            "description": "Prepares graduates for NGO, Ministry of Health, and international health programme design, impact evaluation, and biostatistics.",
            "url": "https://amref.org/",
            "keywords": "monitoring and evaluation, biostatistics, epidemiology, public health, ngo, health policy",
            "recommended_for_courses": "public health, community health, medicine, nursing, epidemiology, nutrition",
        },
    ],
    "marketing": [
        {
            "name": "Google Digital Marketing & E-Commerce Certificate",
            "slug": "google-digital-marketing-ecommerce",
            "provider": "Google / Coursera",
            "level": Certification.BEGINNER,
            "duration": "3–5 months",
            "cost_estimate": "Financial aid available",
            "description": "Practical mastery of SEO, SEM, social media strategy, email marketing, analytics, and e-commerce conversion.",
            "url": "https://grow.google/certificates/digital-marketing-ecommerce/",
            "keywords": "seo, sem, digital marketing, google analytics, social media, content strategy, ecommerce",
            "recommended_for_courses": "marketing, communication, journalism, public relations, business, commerce, media",
        },
        {
            "name": "HubSpot Inbound Marketing & CRM Certification",
            "slug": "hubspot-inbound-marketing",
            "provider": "HubSpot Academy",
            "level": Certification.INTERMEDIATE,
            "duration": "2–4 weeks",
            "cost_estimate": "Free",
            "description": "Teaches full-funnel lead generation, campaign automation, customer journey mapping, and CRM analytics.",
            "url": "https://academy.hubspot.com/",
            "keywords": "inbound marketing, hubspot, crm, copywriting, lead generation, campaign analytics, branding",
            "recommended_for_courses": "marketing, business, commerce, communication, public relations, economics",
        },
        {
            "name": "Meta Certified Digital Marketing Associate",
            "slug": "meta-digital-marketing-associate",
            "provider": "Meta Blueprint",
            "level": Certification.ADVANCED,
            "duration": "4–6 weeks",
            "cost_estimate": "$99",
            "description": "Validates paid media strategy, audience segmentation, A/B experimentation, and ROI reporting across Meta platforms.",
            "url": "https://www.facebook.com/business/learn/certification",
            "keywords": "paid media, performance marketing, analytics, brand strategy, social media ads, roi",
            "recommended_for_courses": "marketing, media, communication, business administration, commerce",
        },
    ],
    "data-science": [
        {
            "name": "Google Data Analytics Professional Certificate",
            "slug": "google-data-analytics",
            "provider": "Google / Coursera",
            "level": Certification.BEGINNER,
            "duration": "3–6 months",
            "cost_estimate": "Financial aid available",
            "description": "Hands-on foundation in SQL, spreadsheets, R/Python data cleaning, Tableau dashboards, and stakeholder storytelling.",
            "url": "https://grow.google/certificates/data-analytics/",
            "keywords": "sql, python, data analysis, tableau, excel, statistics, data visualization, dashboards",
            "recommended_for_courses": "data science, statistics, mathematics, economics, computer science, actuarial, informatics",
        },
        {
            "name": "Microsoft Certified: Power BI Data Analyst Associate",
            "slug": "microsoft-power-bi-data-analyst",
            "provider": "Microsoft",
            "level": Certification.INTERMEDIATE,
            "duration": "6–8 weeks",
            "cost_estimate": "Student discount available",
            "description": "Industry-standard business intelligence credential covering DAX, data modeling, Power Query, and executive reporting.",
            "url": "https://learn.microsoft.com/en-us/credentials/certifications/data-analyst-associate/",
            "keywords": "power bi, sql, dax, business intelligence, data modeling, analytics, reporting",
            "recommended_for_courses": "data science, statistics, finance, economics, computer science, business, actuarial",
        },
        {
            "name": "AWS Certified Machine Learning – Specialty / Associate",
            "slug": "aws-machine-learning-engineer",
            "provider": "Amazon Web Services (AWS)",
            "level": Certification.ADVANCED,
            "duration": "8–12 weeks",
            "cost_estimate": "$150",
            "description": "Proves end-to-end applied ML skills: feature engineering, model evaluation, deployment, and MLOps in production.",
            "url": "https://aws.amazon.com/certification/",
            "keywords": "machine learning, python, scikit-learn, tensorflow, mlops, nlp, deep learning, statistics",
            "recommended_for_courses": "data science, artificial intelligence, computer science, mathematics, statistics, actuarial",
        },
    ],
    "law": [
        {
            "name": "Certified Information Privacy Professional / Europe",
            "slug": "cipp-e",
            "provider": "International Association of Privacy Professionals",
            "level": Certification.INTERMEDIATE,
            "duration": "8–12 weeks",
            "cost_estimate": "Exam fee varies",
            "description": "Builds practical knowledge of privacy law, data protection requirements, and responsible information governance.",
            "url": "https://iapp.org/certify/cippe/",
            "keywords": "privacy, gdpr, data protection, compliance, law, governance",
            "recommended_for_courses": "law, legal studies, policy, information technology",
        },
    ],
    "artificial-intelligence": [
        {
            "name": "Google AI Essentials",
            "slug": "google-ai-essentials",
            "provider": "Google / Coursera",
            "level": Certification.BEGINNER,
            "duration": "4–6 hours",
            "cost_estimate": "Subscription / financial aid available",
            "description": "Develop foundational generative AI fluency, prompt skills, and responsible use practices.",
            "url": "https://grow.google/ai-essentials/",
            "keywords": "artificial intelligence, generative ai, prompt engineering, responsible ai, productivity",
            "recommended_for_courses": "artificial intelligence, computer science, business, policy, data science",
        },
    ],
    "software-engineering": [
        {
            "name": "GitHub Foundations",
            "slug": "github-foundations",
            "provider": "GitHub",
            "level": Certification.BEGINNER,
            "duration": "2–4 weeks",
            "cost_estimate": "Exam fee varies",
            "description": "Validates foundational understanding of GitHub collaboration, repositories, and modern development workflows.",
            "url": "https://examregistration.github.com/certification/GHF",
            "keywords": "github, git, software engineering, collaboration, version control, development",
            "recommended_for_courses": "software engineering, computer science, information technology, programming",
        },
    ],
}

LOCATIONS = (
    "Nairobi, Kenya",
    "Mombasa, Kenya",
    "Kisumu, Kenya",
)

EVENT_TOPICS = (
    "graduate skills workshop",
    "career planning clinic",
    "industry networking forum",
)

JOB_TYPES = (
    Job.GRADUATE_PROGRAMME,
    Job.INTERNSHIP,
    Job.FULL_TIME,
)

JOB_DESCRIPTIONS = {
    "coding": (
        "Join an agile Kenyan engineering team building scalable web APIs and student-facing products. "
        "Required skills: Python, Django, JavaScript, React, REST API, SQL, Git, cloud fundamentals (AWS), "
        "automated testing, and collaborative problem solving."
    ),
    "finance": (
        "Support financial reporting, budgeting, reconciliation, and investment analysis for East African clients. "
        "Required skills: Accounting, Excel financial modeling, IFRS, audit support, CPA or ACCA foundation, "
        "risk assessment, and clear stakeholder communication."
    ),
    "design": (
        "Design intuitive, accessible web and mobile experiences alongside product managers and engineers. "
        "Required skills: UI/UX design, Figma, wireframing, prototyping, user research, usability testing, "
        "design systems, and responsive layout design."
    ),
    "engineering": (
        "Contribute to infrastructure planning, CAD drafting, site supervision, and quality assurance deliverables. "
        "Required skills: AutoCAD, engineering design, project management, scheduling, safety compliance, "
        "process optimization, and technical documentation."
    ),
    "healthcare": (
        "Work with multidisciplinary clinical and public health teams to improve community health outcomes and data quality. "
        "Required skills: Public health, clinical research ethics (GCP), health informatics, DHIS2, "
        "monitoring and evaluation, data reporting, and patient-centered communication."
    ),
    "marketing": (
        "Plan and execute multi-channel digital campaigns, brand storytelling, and performance analytics for growing brands. "
        "Required skills: Digital marketing, SEO, Google Analytics, social media strategy, copywriting, "
        "HubSpot CRM, campaign reporting, and audience research."
    ),
    "data-science": (
        "Transform business datasets into actionable insights, predictive models, and interactive executive dashboards. "
        "Required skills: Python, SQL, data analysis, Power BI, Tableau, statistics, machine learning, "
        "data visualization, and clear analytical storytelling."
    ),
    "law": (
        "Support legal research, document review, client communication, and case preparation. "
        "Required skills: legal writing, research, contract analysis, ethics, and attention to detail."
    ),
    "legal-tech": (
        "Help modernize legal services with workflow tools, privacy-aware data practices, and legal operations. "
        "Required skills: legal research, product thinking, data protection, automation, and communication."
    ),
    "policy": (
        "Research public programmes and prepare concise policy briefs for community and government partners. "
        "Required skills: policy analysis, research, writing, data interpretation, and stakeholder engagement."
    ),
    "artificial-intelligence": (
        "Support responsible AI projects through data preparation, evaluation, and clear communication. "
        "Required skills: Python, statistics, machine learning fundamentals, ethics, and analytical thinking."
    ),
    "software-engineering": (
        "Build and test web services with a collaborative product team. "
        "Required skills: software engineering, Python, JavaScript, Git, APIs, testing, and teamwork."
    ),
}

SHORT_COURSES = (
    {
        "title": "Contract Law: From Trust to Promise to Contract",
        "provider": "Yale University / Coursera",
        "description": "Explore contract formation, interpretation, and practical legal reasoning.",
        "url": "https://www.coursera.org/learn/contracts-1",
        "tags": ("law", "legal-tech", "policy"),
    },
    {
        "title": "AI For Everyone",
        "provider": "DeepLearning.AI / Coursera",
        "description": "Build a practical understanding of AI capabilities, project workflows, and responsible adoption.",
        "url": "https://www.coursera.org/learn/ai-for-everyone",
        "tags": ("artificial-intelligence", "software-engineering", "data-science"),
    },
    {
        "title": "CS50's Introduction to Computer Science",
        "provider": "Harvard University",
        "description": "A rigorous introduction to programming, algorithms, and software development.",
        "url": "https://cs50.harvard.edu/x/",
        "tags": ("software-engineering", "coding", "artificial-intelligence"),
    },
    {
        "title": "Google Data Analytics Professional Certificate",
        "provider": "Google / Coursera",
        "description": "Learn practical data cleaning, analysis, visualization, and stakeholder communication.",
        "url": "https://grow.google/certificates/data-analytics/",
        "tags": ("data-science", "finance", "healthcare", "policy"),
    },
    {
        "title": "Introduction to Public Health",
        "provider": "University of Michigan / Coursera",
        "description": "Learn core public health concepts, population health, and evidence-informed practice.",
        "url": "https://www.coursera.org/learn/introduction-public-health",
        "tags": ("healthcare", "policy"),
    },
)


class Command(BaseCommand):
    help = "Add sample interests, professional certifications, events, jobs, and articles for Kenyan graduates."

    def handle(self, *args, **options):
        now = timezone.now()
        created_counts = {
            "interests": 0,
            "certifications": 0,
            "events": 0,
            "jobs": 0,
            "articles": 0,
            "short_courses": 0,
        }

        for interest_name, slug, description in INTERESTS:
            interest, created = Interest.objects.get_or_create(
                slug=slug,
                defaults={"name": interest_name, "description": description},
            )
            if not created and not interest.description:
                interest.description = description
                interest.save(update_fields=["description"])
            created_counts["interests"] += int(created)

            interest_certs = []
            for cert_spec in CERTIFICATIONS.get(slug, []):
                cert, cert_created = Certification.objects.get_or_create(
                    slug=cert_spec["slug"],
                    defaults={
                        "name": cert_spec["name"],
                        "provider": cert_spec["provider"],
                        "level": cert_spec["level"],
                        "duration": cert_spec["duration"],
                        "cost_estimate": cert_spec["cost_estimate"],
                        "description": cert_spec["description"],
                        "url": cert_spec["url"],
                        "keywords": cert_spec["keywords"],
                        "recommended_for_courses": cert_spec["recommended_for_courses"],
                    },
                )
                cert.interests.add(interest)
                interest_certs.append(cert)
                created_counts["certifications"] += int(cert_created)

            for index, topic in enumerate(EVENT_TOPICS, start=1):
                title = f"{interest_name} {topic.title()} for Graduates {index}"
                event, created = Event.objects.get_or_create(
                    title=title,
                    defaults={
                        "description": (
                            f"A practical {interest_name.lower()} session for Kenyan "
                            "university graduates, featuring local employers, peer "
                            "discussion, and career advice."
                        ),
                        "date": now + timedelta(days=7 * index),
                        "location": LOCATIONS[index - 1],
                        "link": f"https://www.eventbrite.com/d/kenya/{slug}-events/",
                    },
                )
                event.interests.add(interest)
                created_counts["events"] += int(created)

                job_title = f"Graduate {interest_name} Opportunity {index}"
                job_desc = JOB_DESCRIPTIONS.get(slug, "")
                job, created = Job.objects.get_or_create(
                    title=job_title,
                    defaults={
                        "company": "Sample Kenya Employer",
                        "location": LOCATIONS[index - 1],
                        "job_type": JOB_TYPES[index - 1],
                        "description": job_desc,
                        "required_skills": (
                            job_desc.split("Required skills:", 1)[-1].strip()
                            if "Required skills:" in job_desc
                            else ""
                        ),
                        "deadline": (now + timedelta(days=30 + index)).date(),
                        "apply_link": (
                            "https://www.linkedin.com/jobs/search/?keywords="
                            + quote_plus(f"Graduate {interest_name}")
                        ),
                    },
                )
                if not created and not job.description and job_desc:
                    job.description = job_desc
                    job.save(update_fields=["description"])
                job.interests.add(interest)
                if interest_certs:
                    job.preferred_certifications.add(interest_certs[min(index - 1, len(interest_certs) - 1)])
                created_counts["jobs"] += int(created)

                article_title = f"{interest_name} Career Guide for Kenyan Graduates {index}"
                article, created = Article.objects.get_or_create(
                    title=article_title,
                    defaults={
                        "summary": (
                            f"A practical guide to entry-level {interest_name.lower()} "
                            "skills, recommended professional certifications, local career pathways, "
                            "and actionable steps for graduates starting work in Kenya."
                        ),
                        "url": (
                            "https://www.google.com/search?q="
                            + quote_plus(f"{interest_name} career guide Kenya")
                        ),
                        "source": (
                            "Example Kenya Research Centre"
                            if index == 3
                            else "GradBridge Career Desk"
                        ),
                        "kind": (
                            Article.RESEARCH_PAPER
                            if index == 3
                            else Article.ARTICLE
                        ),
                        "published": now - timedelta(days=14 * index),
                    },
                )
                article.interests.add(interest)
                created_counts["articles"] += int(created)

        for course_spec in SHORT_COURSES:
            course, created = ShortCourse.objects.get_or_create(
                title=course_spec["title"],
                defaults={
                    "provider": course_spec["provider"],
                    "description": course_spec["description"],
                    "url": course_spec["url"],
                },
            )
            course.tags.add(*Interest.objects.filter(slug__in=course_spec["tags"]))
            created_counts["short_courses"] += int(created)

        self.stdout.write(
            self.style.SUCCESS(
                "Sample data ready: "
                + ", ".join(f"{count} new {kind}" for kind, count in created_counts.items())
            )
        )
