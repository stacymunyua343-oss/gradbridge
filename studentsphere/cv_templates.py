"""ATS-friendly sample CV data and in-memory DOCX generation."""

from __future__ import annotations

from copy import deepcopy
from io import BytesIO
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt


CV_TEMPLATES: list[dict[str, Any]] = [
    {
        "slug": "chronological-classic",
        "title": "Chronological (Classic)",
        "category": "Experience-focused",
        "description": "A traditional reverse-chronological CV for graduates with internships, placements, or other work experience.",
        "name": "[Your Name]",
        "contact": [
            "you@example.com | +1 555 010 1234",
            "City, Country | linkedin.com/in/yourname",
        ],
        "sections": [
            {
                "heading": "Professional Summary",
                "paragraphs": [
                    "Recent Business Administration graduate with internship experience in operations and customer research. Skilled in Excel, report writing, and cross-functional communication. Seeking an entry-level analyst role.",
                ],
            },
            {
                "heading": "Experience",
                "entries": [
                    {
                        "title": "Operations Intern",
                        "organization": "Example Company, City, Country",
                        "dates": "Jan 2024 - Mar 2025",
                        "bullets": [
                            "Analyzed weekly service data and prepared reports used by a 6-person operations team.",
                            "Improved spreadsheet tracking, reducing routine update time by 20%.",
                            "Coordinated customer feedback summaries with three internal departments.",
                        ],
                    },
                    {
                        "title": "Student Ambassador",
                        "organization": "Example University, City, Country",
                        "dates": "Sep 2022 - Dec 2023",
                        "bullets": [
                            "Led campus tours and answered questions for prospective students and families.",
                            "Supported five student recruitment events with a team of 12 volunteers.",
                        ],
                    },
                ],
            },
            {
                "heading": "Education",
                "entries": [
                    {
                        "title": "Bachelor of Business Administration",
                        "organization": "Example University, City, Country",
                        "dates": "Sep 2021 - May 2025",
                        "bullets": ["Relevant coursework: Business Analytics, Accounting, and Operations Management."],
                    },
                ],
            },
            {
                "heading": "Skills",
                "bullets": [
                    "Data analysis: Excel, pivot tables, basic SQL",
                    "Communication: report writing, presentations, customer research",
                    "Languages: English (fluent), French (intermediate)",
                ],
            },
            {
                "heading": "Projects",
                "entries": [
                    {
                        "title": "Retail Performance Analysis",
                        "organization": "Final-year project",
                        "dates": "Jan 2025 - Apr 2025",
                        "bullets": [
                            "Analyzed a sample dataset of 2,000 transactions and presented three recommendations.",
                        ],
                    },
                ],
            },
            {
                "heading": "Certifications",
                "bullets": ["Microsoft Excel Associate, 2024"],
            },
        ],
    },
    {
        "slug": "graduate-entry-level",
        "title": "Graduate / Entry-Level",
        "category": "Education-first",
        "description": "An education-first layout emphasizing academic projects, transferable skills, and volunteering for new graduates.",
        "name": "[Your Name]",
        "contact": [
            "you@example.com | +1 555 010 1234",
            "City, Country | linkedin.com/in/yourname",
        ],
        "sections": [
            {
                "heading": "Education",
                "entries": [
                    {
                        "title": "Bachelor of Computer Science",
                        "organization": "Example University, City, Country",
                        "dates": "Sep 2021 - May 2025",
                        "bullets": [
                            "Graduated with honors; relevant coursework in software engineering, databases, and statistics.",
                        ],
                    },
                ],
            },
            {
                "heading": "Professional Summary",
                "paragraphs": [
                    "Computer Science graduate with hands-on experience building accessible web applications and analyzing data. Interested in a junior software developer role focused on reliable, user-centered products.",
                ],
            },
            {
                "heading": "Projects",
                "entries": [
                    {
                        "title": "Campus Resource Finder",
                        "organization": "Team capstone project",
                        "dates": "Sep 2024 - Apr 2025",
                        "bullets": [
                            "Developed a searchable web app with a 4-person team using Python, Django, and SQLite.",
                            "Tested 25 user workflows and resolved 12 usability issues before the final presentation.",
                        ],
                    },
                    {
                        "title": "Student Results Dashboard",
                        "organization": "Data analysis coursework",
                        "dates": "Jan 2024 - May 2024",
                        "bullets": [
                            "Created visual summaries of anonymized course data using Excel and Python.",
                        ],
                    },
                ],
            },
            {
                "heading": "Skills",
                "bullets": [
                    "Programming: Python, JavaScript, SQL",
                    "Tools: Git, Django, Excel, Visual Studio Code",
                    "Professional: problem solving, teamwork, technical writing",
                ],
            },
            {
                "heading": "Volunteering",
                "entries": [
                    {
                        "title": "Digital Skills Volunteer",
                        "organization": "Community Learning Centre, City, Country",
                        "dates": "Jun 2023 - Aug 2024",
                        "bullets": [
                            "Supported weekly computer-literacy sessions for groups of up to 10 adult learners.",
                        ],
                    },
                ],
            },
            {
                "heading": "Experience",
                "entries": [
                    {
                        "title": "IT Support Assistant",
                        "organization": "Example University, City, Country",
                        "dates": "Sep 2023 - May 2024",
                        "bullets": [
                            "Resolved common account and software questions and documented repeat solutions.",
                        ],
                    },
                ],
            },
        ],
    },
    {
        "slug": "skills-based-hybrid",
        "title": "Skills-Based Hybrid",
        "category": "Skills-first",
        "description": "A hybrid layout that leads with relevant skills and evidence, followed by a concise work history and education.",
        "name": "[Your Name]",
        "contact": [
            "you@example.com | +1 555 010 1234",
            "City, Country | linkedin.com/in/yourname",
        ],
        "sections": [
            {
                "heading": "Professional Summary",
                "paragraphs": [
                    "Recent Communications graduate with experience in digital content, event coordination, and audience research. Combines clear writing with practical data skills and collaborative project delivery.",
                ],
            },
            {
                "heading": "Skills",
                "entries": [
                    {
                        "title": "Digital Content and Communication",
                        "organization": "",
                        "dates": "",
                        "bullets": [
                            "Wrote and edited web and social content for student and community audiences.",
                            "Presented project findings to groups of up to 30 people.",
                        ],
                    },
                    {
                        "title": "Research and Analysis",
                        "organization": "",
                        "dates": "",
                        "bullets": [
                            "Collected survey responses and summarized themes using Excel.",
                            "Applied basic SEO and engagement metrics to improve content planning.",
                        ],
                    },
                    {
                        "title": "Project Coordination",
                        "organization": "",
                        "dates": "",
                        "bullets": [
                            "Scheduled tasks, tracked deadlines, and coordinated contributions across project teams.",
                        ],
                    },
                ],
            },
            {
                "heading": "Selected Achievements",
                "bullets": [
                    "Increased newsletter click-through rate by 18% during a 10-week student campaign.",
                    "Coordinated a campus event attended by 120 students and community members.",
                ],
            },
            {
                "heading": "Experience",
                "entries": [
                    {
                        "title": "Communications Assistant (Part-Time)",
                        "organization": "Example Nonprofit, City, Country",
                        "dates": "Oct 2024 - May 2025",
                        "bullets": [
                            "Prepared event updates and scheduled social posts across two channels.",
                            "Collected participant feedback and shared a concise report with the coordinator.",
                        ],
                    },
                    {
                        "title": "Events Volunteer",
                        "organization": "Example University, City, Country",
                        "dates": "Feb 2023 - Jun 2024",
                        "bullets": [
                            "Supported registration and guest communications for four university events.",
                        ],
                    },
                ],
            },
            {
                "heading": "Education",
                "entries": [
                    {
                        "title": "Bachelor of Arts in Communications",
                        "organization": "Example University, City, Country",
                        "dates": "Sep 2021 - May 2025",
                        "bullets": [
                            "Relevant coursework: Digital Media, Public Relations, and Research Methods.",
                        ],
                    },
                ],
            },
            {
                "heading": "Certifications",
                "bullets": ["Google Analytics Certification, 2024"],
            },
        ],
    },
]


def get_cv_templates() -> list[dict[str, Any]]:
    """Return a copy of the sample template data for gallery rendering."""
    return deepcopy(CV_TEMPLATES)


def get_cv_template(slug: str) -> dict[str, Any] | None:
    """Return one template by slug, or ``None`` if it does not exist."""
    template = next((item for item in CV_TEMPLATES if item["slug"] == slug), None)
    return deepcopy(template) if template else None


def generate_docx(slug: str) -> BytesIO:
    """Generate an ATS-friendly DOCX document in memory for a template slug."""
    template = next((item for item in CV_TEMPLATES if item["slug"] == slug), None)
    if template is None:
        raise KeyError(f"Unknown CV template: {slug}")

    document = Document()
    for section in document.sections:
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.55)
        section.left_margin = Inches(0.7)
        section.right_margin = Inches(0.7)

    normal_style = document.styles["Normal"]
    normal_style.font.name = "Arial"
    normal_style.font.size = Pt(9.5)
    normal_style.paragraph_format.space_after = Pt(3)

    title_style = document.styles["Title"]
    title_style.font.name = "Arial"
    title_style.font.size = Pt(18)
    title_style.font.bold = True
    title_style.paragraph_format.space_after = Pt(2)

    heading_style = document.styles["Heading 1"]
    heading_style.font.name = "Arial"
    heading_style.font.size = Pt(11)
    heading_style.font.bold = True
    heading_style.paragraph_format.space_before = Pt(7)
    heading_style.paragraph_format.space_after = Pt(2)

    name = document.add_paragraph(style="Title")
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name.add_run(template["name"])
    for contact_line in template["contact"]:
        contact = document.add_paragraph(contact_line)
        contact.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for section_data in template["sections"]:
        document.add_heading(section_data["heading"], level=1)
        for paragraph_text in section_data.get("paragraphs", []):
            document.add_paragraph(paragraph_text)
        for entry in section_data.get("entries", []):
            entry_paragraph = document.add_paragraph()
            entry_paragraph.paragraph_format.keep_with_next = True
            title_run = entry_paragraph.add_run(entry["title"])
            title_run.bold = True
            details = [entry.get("organization", ""), entry.get("dates", "")]
            details = [detail for detail in details if detail]
            if details:
                entry_paragraph.add_run(" | " + " | ".join(details))
            for bullet in entry.get("bullets", []):
                document.add_paragraph(bullet, style="List Bullet")
        for bullet in section_data.get("bullets", []):
            document.add_paragraph(bullet, style="List Bullet")

    output = BytesIO()
    document.save(output)
    output.seek(0)
    return output
