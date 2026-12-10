"""In-memory CV parsing and heuristic ATS compatibility analysis."""

from __future__ import annotations

import io
import re
import unicodedata
from zipfile import BadZipFile
from typing import Any

from docx import Document
from docx.oxml.ns import qn
from docx.opc.exceptions import PackageNotFoundError
from pypdf import PdfReader
from pypdf.errors import PdfReadError


MAX_FILE_SIZE = 5 * 1024 * 1024

CATEGORY_WEIGHTS = {
    "parsability": 15,
    "contact_details": 10,
    "section_structure": 20,
    "content_quality": 20,
    "keyword_match": 20,
    "formatting_and_length": 10,
    "spelling_and_consistency": 5,
}

SECTION_SYNONYMS = {
    "summary": ("summary", "professional summary", "profile", "professional profile", "objective"),
    "experience": ("experience", "work experience", "professional experience", "employment history", "internships"),
    "education": ("education", "academic background", "qualifications"),
    "skills": ("skills", "technical skills", "core skills", "key skills", "competencies"),
    "projects": ("projects", "academic projects", "selected projects"),
    "certifications": ("certifications", "certificates", "licenses"),
    "volunteering": ("volunteering", "volunteer experience", "community involvement"),
    "referees": ("referees", "references"),
}

CREATIVE_HEADINGS = ("my journey", "what i know", "who i am", "my toolbox", "my story")

ACTION_VERBS = (
    "achieved", "analyzed", "built", "collaborated", "created", "delivered", "designed",
    "developed", "directed", "implemented", "improved", "increased", "launched", "led",
    "managed", "mentored", "organized", "oversaw", "planned", "produced", "reduced",
    "researched", "resolved", "streamlined", "supported", "tested", "wrote", "administered",
    "assisted", "coordinated", "conducted", "documented", "evaluated", "facilitated",
    "generated", "maintained", "negotiated", "presented", "programmed", "reviewed",
    "supervised", "transformed", "trained", "served", "contributed", "secured",
    "analyze", "build", "collaborate", "create", "deliver", "design", "develop", "direct",
    "implement", "improve", "increase", "launch", "lead", "manage", "mentor", "organize",
    "oversee", "plan", "produce", "reduce", "research", "resolve", "streamline", "support",
    "write", "administer", "assist", "coordinate", "conduct", "document", "evaluate",
    "facilitate", "generate", "maintain", "negotiate", "present", "program", "review",
    "supervise", "transform", "train", "contribute", "secure",
)

PAST_TENSE_VERBS = (
    "achieved", "analyzed", "built", "created", "delivered", "designed", "developed",
    "directed", "implemented", "improved", "increased", "launched", "led", "managed",
    "mentored", "organized", "oversaw", "planned", "produced", "reduced", "researched",
    "resolved", "streamlined", "tested", "wrote", "administered", "assisted",
    "coordinated", "conducted", "documented", "evaluated", "facilitated", "generated",
    "maintained", "negotiated", "presented", "programmed", "reviewed", "supervised",
    "transformed", "trained", "served", "contributed", "secured",
)

PRESENT_TENSE_VERBS = (
    "collaborate", "deliver", "design", "develop", "direct", "implement", "improve",
    "increase", "launch", "lead", "manage", "mentor", "organize", "plan", "produce",
    "research", "resolve", "streamline", "support", "test", "administer", "assist",
    "coordinate", "conduct", "document", "evaluate", "facilitate", "generate",
    "maintain", "negotiate", "present", "program", "review", "supervise", "train",
)

WEAK_PHRASES = (
    "responsible for",
    "duties included",
    "worked on",
    "helped with",
    "tasked with",
)

UNPROFESSIONAL_EMAIL_TERMS = (
    "sexy", "hotstuff", "babe", "cutie", "party", "beer", "xxx", "drunk", "420",
)

STOPWORDS = frozenset(
    """
    a an and are as at be been being by for from had has have he her hers him his i
    in into is it its me my mine of on or our ours she that the their theirs them
    they this to was we were what when where which who will with you your yours
    about above after again against all am any because before below between both
    but can did do does doing down during each few further here how if more most
    no nor not off once only other out over own same so some such than then there
    these those through under until up very while why
    """.split()
)

COMMON_LOCATIONS = (
    "united states", "united kingdom", "canada", "australia", "india", "ireland",
    "new zealand", "germany", "france", "singapore", "toronto", "vancouver",
    "london", "sydney", "melbourne", "new york", "san francisco", "seattle",
    "chicago", "boston", "berlin", "paris", "dublin",
)

DATE_FORMAT_PATTERNS = {
    "month_year": re.compile(
        r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
        r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
        r"dec(?:ember)?)\s+\d{4}\b",
        re.IGNORECASE,
    ),
    "numeric_month_year": re.compile(r"\b(?:0?[1-9]|1[0-2])[/.-]\d{4}\b"),
}

EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")
URL_PATTERN = re.compile(
    r"\b(?:(?:https?://|www\.)[^\s<>]+|"
    r"(?:[A-Z0-9-]+\.)+(?:com|org|net|io|dev|me|co)(?:/[^\s<>]*)?)",
    re.IGNORECASE,
)


def _read_upload(uploaded_file: Any) -> bytes:
    """Read an uploaded file from memory and enforce the 5 MB limit."""
    size = getattr(uploaded_file, "size", None)
    if isinstance(size, int) and size > MAX_FILE_SIZE:
        raise ValueError("The uploaded file is larger than the 5 MB limit.")

    try:
        uploaded_file.seek(0)
        content = uploaded_file.read(MAX_FILE_SIZE + 1)
        uploaded_file.seek(0)
    except (AttributeError, OSError, ValueError) as exc:
        raise ValueError("The uploaded file could not be read. Please upload it again.") from exc

    if not isinstance(content, bytes):
        raise ValueError("The uploaded file must be read as binary data.")
    if not content:
        raise ValueError("The uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE:
        raise ValueError("The uploaded file is larger than the 5 MB limit.")
    return content


def _has_images(part: Any) -> bool:
    """Return whether a DOCX document part refers to an image."""
    return any(rel.reltype.endswith("/image") for rel in part.rels.values())


def _extract_docx(content: bytes) -> tuple[str, dict[str, Any]]:
    """Extract DOCX paragraph, table, and header/footer text with layout metadata."""
    try:
        document = Document(io.BytesIO(content))
    except (BadZipFile, PackageNotFoundError, OSError, ValueError, KeyError) as exc:
        raise ValueError("This DOCX file is damaged or is not a valid Word document.") from exc

    text_parts: list[str] = []
    text_parts.extend(paragraph.text for paragraph in document.paragraphs if paragraph.text.strip())
    for table in document.tables:
        for row in table.rows:
            text_parts.append(" | ".join(cell.text for cell in row.cells if cell.text.strip()))

    has_header_footer_text = False
    has_images = _has_images(document.part) or bool(document.inline_shapes)
    for section in document.sections:
        for area in (section.header, section.footer):
            area_text = [paragraph.text for paragraph in area.paragraphs if paragraph.text.strip()]
            area_text.extend(
                cell.text
                for table in area.tables
                for row in table.rows
                for cell in row.cells
                if cell.text.strip()
            )
            if area_text:
                has_header_footer_text = True
                text_parts.extend(area_text)
            has_images = has_images or _has_images(area.part)

    has_columns = False
    for section in document.sections:
        for columns in section._sectPr.xpath("./w:cols"):
            count = columns.get(qn("w:num"))
            if count and count.isdigit() and int(count) > 1:
                has_columns = True

    metadata = {
        "format": "docx",
        "scanned": False,
        "tables": bool(document.tables),
        "columns": has_columns,
        "headers_footers": has_header_footer_text,
        "text_boxes": bool(document._element.xpath(".//w:txbxContent")),
        "images": has_images,
    }
    return "\n".join(text_parts), metadata


def _extract_pdf(content: bytes) -> tuple[str, dict[str, Any]]:
    """Extract selectable text from a PDF and identify image-only PDFs."""
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            try:
                unlocked = reader.decrypt("")
            except (PdfReadError, ValueError, NotImplementedError) as exc:
                raise ValueError(
                    "This PDF is password-protected. Please upload an unlocked copy."
                ) from exc
            if not unlocked:
                raise ValueError("This PDF is password-protected. Please upload an unlocked copy.")
        page_text = [page.extract_text() or "" for page in reader.pages]
    except ValueError:
        raise
    except (PdfReadError, EOFError, OSError, TypeError) as exc:
        raise ValueError("This PDF is damaged or could not be read.") from exc

    text = "\n".join(page_text)
    metadata = {
        "format": "pdf",
        "scanned": not any(page.strip() for page in page_text),
        "pages": len(page_text),
    }
    return text, metadata


def extract_text(uploaded_file: Any) -> str:
    """Extract text from a PDF or DOCX upload without saving it to disk.

    The resulting text is returned as a string. Parse metadata is also attached
    to the request-scoped uploaded file as ``ats_file_meta`` for ``analyze``.
    """
    filename = getattr(uploaded_file, "name", "")
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in {"pdf", "docx"}:
        raise ValueError("Unsupported file type. Please upload a PDF or DOCX file.")

    content = _read_upload(uploaded_file)
    if extension == "pdf":
        text, metadata = _extract_pdf(content)
    else:
        text, metadata = _extract_docx(content)

    uploaded_file.ats_file_meta = metadata
    return text


def _stem(token: str) -> str:
    """Apply a small, dependency-free suffix reduction for keyword matching."""
    for suffix in ("ingly", "edly", "ments", "ment", "ing", "ed", "ies", "es", "s"):
        if len(token) > len(suffix) + 3 and token.endswith(suffix):
            token = token[:-len(suffix)]
            if suffix in {"ingly", "ing", "ed"} and len(token) > 2 and token[-1] == token[-2]:
                token = token[:-1]
            if suffix == "ies":
                token += "y"
            break
    return token


def _keyword_tokens(text: str) -> list[str]:
    """Normalize text to lowercase, simply stemmed words."""
    return [_stem(token) for token in re.findall(r"[a-z0-9]+", text.lower())]


def _keywords(text: str) -> tuple[set[str], dict[str, str]]:
    """Build normalized single-word and adjacent two-word keywords."""
    raw_tokens = re.findall(r"[a-z0-9]+", text.lower())
    terms: dict[str, str] = {}
    filtered: list[tuple[str, str]] = []
    for raw in raw_tokens:
        if raw in STOPWORDS:
            filtered.append(("", raw))
            continue
        normalized = _stem(raw)
        terms.setdefault(normalized, raw)
        filtered.append((normalized, raw))

    for index in range(len(filtered) - 1):
        first, first_display = filtered[index]
        second, second_display = filtered[index + 1]
        if first and second:
            phrase = f"{first} {second}"
            terms.setdefault(phrase, f"{first_display} {second_display}")
    return set(terms), terms


def _candidate_keywords(text: str) -> set[str]:
    """Build the same normalized unigram and bigram set for a CV."""
    raw_tokens = re.findall(r"[a-z0-9]+", text.lower())
    normalized = ["" if token in STOPWORDS else _stem(token) for token in raw_tokens]
    candidates = {token for token in normalized if token}
    candidates.update(
        f"{normalized[index]} {normalized[index + 1]}"
        for index in range(len(normalized) - 1)
        if normalized[index] and normalized[index + 1]
    )
    return candidates


def _heading_lines(text: str) -> list[tuple[str, int, str]]:
    """Find standard and creative headings with their positions in the text."""
    found: list[tuple[str, int, str]] = []
    for position, line in enumerate(text.splitlines()):
        cleaned = re.sub(r"^[\s#>*•\-]+|[\s:：]+$", "", line).strip().lower()
        cleaned = re.sub(r"\s+", " ", cleaned)
        if not cleaned:
            continue
        for category, synonyms in SECTION_SYNONYMS.items():
            if cleaned in synonyms:
                found.append((category, position, line.strip()))
                break
        if cleaned in CREATIVE_HEADINGS:
            found.append(("creative", position, line.strip()))
    return found


def _date_formats(text: str) -> set[str]:
    """Return the date styles present in the CV."""
    return {
        style for style, pattern in DATE_FORMAT_PATTERNS.items()
        if pattern.search(text)
    }


def analyze(
    text: str,
    job_description: str = "",
    file_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Score ATS compatibility and return category scores, findings, and fixes.

    Each category is graded from 0 to 100 and multiplied by its fixed weight.
    Without a job description, keyword points mirror the weighted average of
    the other categories rather than treating missing input as a CV defect.
    """
    metadata = file_meta or {}
    scores = {category: 100.0 for category in CATEGORY_WEIGHTS}
    issues: list[dict[str, str]] = []
    strengths: list[str] = []

    def deduct(category: str, points: float, severity: str, message: str, suggestion: str) -> None:
        scores[category] = max(0.0, scores[category] - points)
        issues.append({
            "severity": severity,
            "category": category,
            "message": message,
            "suggestion": suggestion,
        })

    clean_text = text or ""
    words = re.findall(r"\b[\w'-]+\b", clean_text, flags=re.UNICODE)
    if len(words) < 50:
        deduct(
            "parsability", 45, "critical",
            "Very little text could be extracted from this CV.",
            "Use a text-based PDF or DOCX and make sure the CV contains selectable text.",
        )
    if metadata.get("scanned"):
        deduct(
            "parsability", 55, "critical",
            "This PDF appears to be scanned or image-only, so ATS software may not read it.",
            "Export a text-based PDF or DOCX instead of a scanned image.",
        )
    odd_characters = sum(
        char == "\ufffd" or (unicodedata.category(char) == "Cc" and char not in "\n\r\t")
        for char in clean_text
    )
    if clean_text and odd_characters / len(clean_text) > 0.02:
        deduct(
            "parsability", 30, "warning",
            "Some extracted characters appear garbled or unreadable.",
            "Re-export the source document and check that its fonts and text encoding are standard.",
        )

    for key, label in (
        ("tables", "tables"),
        ("columns", "multiple columns"),
        ("text_boxes", "text boxes"),
        ("headers_footers", "header or footer content"),
        ("images", "images"),
    ):
        if metadata.get(key):
            deduct(
                "parsability", 10, "warning",
                f"The DOCX contains {label}, which some ATS parsers may read inconsistently.",
                "Move important text into a single-column body using ordinary paragraphs and headings.",
            )
    if scores["parsability"] >= 75 and len(words) >= 50:
        strengths.append("The CV contains enough extractable text for an ATS to scan.")

    email_match = EMAIL_PATTERN.search(clean_text)
    phone_match = PHONE_PATTERN.search(clean_text)
    normalized_text = clean_text.lower()
    location_found = bool(
        re.search(r"\b(?:location|based in|address|city|country)\s*[:,-]", clean_text, re.IGNORECASE)
        or any(location in normalized_text for location in COMMON_LOCATIONS)
    )
    links = URL_PATTERN.findall(clean_text)
    professional_link = any(
        "linkedin.com" in link.lower()
        or "github.com" in link.lower()
        or "portfolio" in link.lower()
        for link in links
    )
    contact_points = sum((
        30 if email_match else 0,
        25 if phone_match else 0,
        20 if location_found else 0,
        25 if professional_link else 0,
    ))
    if email_match:
        local_part = email_match.group().split("@", 1)[0].lower()
        local_terms = [re.sub(r"\d+$", "", part) for part in re.split(r"[._-]+", local_part)]
        if any(term in UNPROFESSIONAL_EMAIL_TERMS for term in local_terms):
            contact_points -= 15
            issues.append({
                "severity": "warning",
                "category": "contact_details",
                "message": "The email address may appear informal to an employer.",
                "suggestion": "Use a simple email address based on your name.",
            })
    scores["contact_details"] = max(0.0, float(contact_points))
    for present, message, fix in (
        (email_match, "No email address was detected.", "Add a professional email address in the CV body."),
        (phone_match, "No phone number was detected.", "Add a phone number with its country code where appropriate."),
        (location_found, "No city or country was detected.", "Add your city and country near your contact details."),
        (professional_link, "No LinkedIn or portfolio link was detected.", "Add a LinkedIn profile or portfolio URL."),
    ):
        if not present:
            issues.append({
                "severity": "warning",
                "category": "contact_details",
                "message": message,
                "suggestion": fix,
            })
    if contact_points >= 75:
        strengths.append("Most key contact details are present.")

    headings = _heading_lines(clean_text)
    detected_sections = {category for category, _, _ in headings}
    required_sections = {"summary", "experience", "education", "skills"}
    present_required = detected_sections & required_sections
    scores["section_structure"] = 100.0 * len(present_required) / len(required_sections)
    for missing in sorted(required_sections - present_required):
        label = " ".join(missing.split("_")).title()
        deduct(
            "section_structure", 0, "warning",
            f"No standard {label} section heading was detected.",
            f"Add a clearly labeled {label} section if it is relevant to your background.",
        )
    if "creative" in detected_sections:
        deduct(
            "section_structure", 12, "warning",
            "A creative section heading may not be recognized by ATS software.",
            "Use a standard heading such as Summary, Skills, Experience, or Projects.",
        )

    positions: dict[str, int] = {}
    for category, position, _ in headings:
        if category != "creative":
            positions.setdefault(category, position)
    if "summary" in positions and any(
        positions["summary"] > positions[section]
        for section in ("experience", "education")
        if section in positions
    ):
        deduct(
            "section_structure", 10, "warning",
            "The summary/profile appears after experience or education.",
            "Place your summary near the start, followed by experience and education in a clear order.",
        )
    if present_required == required_sections and scores["section_structure"] >= 90:
        strengths.append("The CV uses the core standard section headings.")
    optional_sections = detected_sections & {"projects", "certifications", "volunteering"}
    if optional_sections:
        strengths.append("Additional relevant sections are included.")

    bullet_lines = [
        re.sub(r"^\s*(?:[-*•▪◦]|\d+[.)])\s+", "", line).strip()
        for line in clean_text.splitlines()
        if re.match(r"^\s*(?:[-*•▪◦]|\d+[.)])\s+", line)
    ]
    action_starts = sum(
        bool(re.match(r"^([A-Za-z]+)", line))
        and re.match(r"^([A-Za-z]+)", line).group(1).lower() in ACTION_VERBS
        for line in bullet_lines
    )
    if not bullet_lines:
        deduct(
            "content_quality", 25, "warning",
            "No clearly formatted achievement bullets were detected.",
            "Use concise bullets under each role or project to make accomplishments easy to scan.",
        )
    elif action_starts / len(bullet_lines) < 0.5:
        deduct(
            "content_quality", 20, "warning",
            "Many bullets do not start with a clear action verb.",
            "Begin accomplishment bullets with verbs such as developed, led, analyzed, or improved.",
        )
    else:
        strengths.append("Several experience or project bullets begin with action verbs.")

    if bullet_lines and not re.search(r"\b\d+(?:[,.]\d+)?\s*%?|\$\s*\d", clean_text):
        deduct(
            "content_quality", 12, "tip",
            "Few quantified achievements were detected.",
            "Add credible numbers, percentages, time savings, or other measurable outcomes.",
        )
    if re.search(r"\b(?:i|me|my|mine|we|our|ours|us)\b", EMAIL_PATTERN.sub("", URL_PATTERN.sub("", clean_text)), re.IGNORECASE):
        deduct(
            "content_quality", 10, "warning",
            "First-person pronouns were found.",
            "Use concise resume-style statements without I, me, my, or we.",
        )
    lower_text = clean_text.lower()
    for phrase in WEAK_PHRASES:
        if phrase in lower_text:
            deduct(
                "content_quality", 10, "warning",
                f'The weak phrase "{phrase}" appears in the CV.',
                "Replace passive descriptions with a specific action and result.",
            )
    tense_types = set()
    for line in bullet_lines:
        first_word_match = re.match(r"([A-Za-z]+)", line)
        if first_word_match:
            first_word = first_word_match.group(1).lower()
            if first_word in PAST_TENSE_VERBS:
                tense_types.add("past")
            elif first_word in PRESENT_TENSE_VERBS:
                tense_types.add("present")
    if len(tense_types) > 1:
        deduct(
            "content_quality", 10, "warning",
            "Bullets appear to mix past and present tense.",
            "Use past tense for previous roles and present tense consistently for a current role.",
        )

    job_description = job_description or ""
    if job_description.strip():
        job_terms, display_terms = _keywords(job_description)
        candidate_terms = _candidate_keywords(clean_text)
        matched_normalized = job_terms & candidate_terms
        missing_normalized = job_terms - matched_normalized
        keyword_score = (
            100.0 * len(matched_normalized) / len(job_terms) if job_terms else 0.0
        )
        matched_keywords = sorted(display_terms[key] for key in matched_normalized)
        missing_keywords = sorted(display_terms[key] for key in missing_normalized)
        scores["keyword_match"] = keyword_score
        if missing_keywords:
            issues.append({
                "severity": "warning",
                "category": "keyword_match",
                "message": f"{len(missing_keywords)} job-description keyword(s) were not found in the CV.",
                "suggestion": "Add relevant missing skills or phrases where they accurately reflect your experience.",
            })
        if keyword_score >= 60:
            strengths.append("The CV includes a good share of the job description's keywords.")
    else:
        matched_keywords = []
        missing_keywords = []
        keyword_score = None
        issues.append({
            "severity": "tip",
            "category": "keyword_match",
            "message": "No job description was provided, so keyword matching could not be measured.",
            "suggestion": "Paste the job description to see matched and missing keywords.",
        })

    word_count = len(words)
    entry_level = bool(re.search(r"\b(?:student|graduate|entry[- ]level|intern)\b", clean_text, re.IGNORECASE))
    minimum_words = 150 if entry_level else 300
    if word_count < minimum_words:
        deduct(
            "formatting_and_length", 20, "warning",
            f"The CV is short at about {word_count} words.",
            "Add relevant experience, projects, education details, or skills; graduate CVs can be shorter.",
        )
    elif word_count > 900:
        deduct(
            "formatting_and_length", 20, "warning",
            f"The CV is long at about {word_count} words.",
            "Aim for a concise one- or two-page CV, usually around 300-900 words.",
        )

    date_formats = _date_formats(clean_text)
    if len(date_formats) > 1:
        deduct(
            "formatting_and_length", 10, "warning",
            "More than one date format appears in the CV.",
            "Use one consistent date style, for example Jan 2024 - Mar 2025.",
        )
    special_count = sum(
        unicodedata.category(char) == "So" or (ord(char) > 127 and char not in "•–—’“”")
        for char in clean_text
    )
    if clean_text and (special_count > 5 or special_count / len(clean_text) > 0.02):
        deduct(
            "formatting_and_length", 10, "warning",
            "The CV contains many unusual symbols or special characters.",
            "Replace decorative symbols and emoji with plain text and simple round bullets.",
        )
    if word_count and minimum_words <= word_count <= 900:
        strengths.append("The CV length is within a practical range.")

    repeated_words = re.findall(r"\b([A-Za-z]{2,})\s+\1\b", clean_text, re.IGNORECASE)
    if repeated_words:
        deduct(
            "spelling_and_consistency", 30, "warning",
            "Repeated consecutive words were detected.",
            "Proofread the CV and remove duplicated words.",
        )
    heading_styles = {
        "uppercase" if line.isupper() else "titlecase" if line.istitle() else "other"
        for _, _, line in headings
    }
    if "uppercase" in heading_styles and "titlecase" in heading_styles:
        deduct(
            "spelling_and_consistency", 15, "tip",
            "Section heading capitalization is inconsistent.",
            "Choose one consistent heading style, such as Title Case or uppercase.",
        )
    if len(date_formats) > 1:
        scores["spelling_and_consistency"] = max(0.0, scores["spelling_and_consistency"] - 15)

    if keyword_score is None:
        other_weight_total = sum(
            weight for category, weight in CATEGORY_WEIGHTS.items()
            if category != "keyword_match"
        )
        weighted_other_scores = sum(
            CATEGORY_WEIGHTS[category] * scores[category]
            for category in CATEGORY_WEIGHTS
            if category != "keyword_match"
        )
        scores["keyword_match"] = weighted_other_scores / other_weight_total

    if not issues:
        strengths.append("No major ATS readability issues were detected by these basic checks.")
    severity_order = {"critical": 0, "warning": 1, "tip": 2}
    issues.sort(key=lambda finding: severity_order.get(finding["severity"], 3))
    # Each category's normalized score contributes only its declared share of the total.
    overall_score = round(sum(
        CATEGORY_WEIGHTS[category] * scores[category] / 100
        for category in CATEGORY_WEIGHTS
    ))
    categories = {
        category: {
            "score": round(scores[category]),
            "weight": weight,
            "points": round(weight * scores[category] / 100, 1),
        }
        for category, weight in CATEGORY_WEIGHTS.items()
    }
    fix_suggestions = list(dict.fromkeys(issue["suggestion"] for issue in issues))

    return {
        "overall_score": overall_score,
        "categories": categories,
        "strengths": strengths,
        "issues": issues,
        "fix_suggestions": fix_suggestions,
        "keywords": {
            "matched": matched_keywords,
            "missing": missing_keywords,
            "match_percentage": round(keyword_score) if keyword_score is not None else None,
        },
        "word_count": word_count,
    }
