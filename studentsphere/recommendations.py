"""Unified career-bridge recommendation and matching engine.

Connects Student profile details, Academic Tracker (GPA, course units, pursued
and recommended professional certifications), CV Reviewer signals, and filtered
Jobs, Events, and Articles.
"""

from __future__ import annotations

import re
from typing import Any

from django.utils import timezone

from .models import Article, Certification, Event, Interest, Job, Student, StudentCertification


INTEREST_KEYWORDS = {
    "coding": (
        "computer science", "software", "programming", "python", "django", "javascript",
        "react", "developer", "web", "backend", "frontend", "cloud", "aws", "git",
        "information technology", "informatics", "api", "sql", "linux",
    ),
    "finance": (
        "finance", "accounting", "commerce", "bcom", "economics", "audit", "cpa",
        "acca", "cfa", "kasneb", "budgeting", "investment", "banking", "tax",
        "actuarial", "financial", "ifrs", "excel",
    ),
    "design": (
        "design", "ui", "ux", "figma", "wireframe", "prototype", "graphic",
        "branding", "typography", "user research", "multimedia", "creative",
        "accessibility", "product design",
    ),
    "engineering": (
        "engineering", "civil", "mechanical", "electrical", "mechatronics",
        "autocad", "cad", "structural", "manufacturing", "project management",
        "capm", "six sigma", "quality", "industrial", "telecommunications",
    ),
    "healthcare": (
        "medicine", "nursing", "pharmacy", "public health", "clinical", "biomedical",
        "healthcare", "epidemiology", "nutrition", "health informatics", "dhis2",
        "gcp", "hospital", "biotechnology", "community health",
    ),
    "marketing": (
        "marketing", "seo", "sem", "social media", "brand", "copywriting",
        "hubspot", "crm", "public relations", "communication", "journalism",
        "digital marketing", "advertising", "ecommerce", "growth",
    ),
    "data-science": (
        "data science", "data analysis", "analytics", "machine learning", "statistics",
        "power bi", "tableau", "pandas", "numpy", "mathematics", "artificial intelligence",
        "sql", "business intelligence", "modeling", "nlp", "research",
    ),
    "law": (
        "law", "legal", "contract", "legal research", "advocacy", "compliance",
        "litigation", "ethics", "privacy", "justice",
    ),
    "legal-tech": (
        "law", "legal", "legal tech", "legal technology", "legal operations", "automation",
        "privacy", "legal research", "digital justice", "artificial intelligence",
    ),
    "policy": (
        "law", "legal", "policy", "governance", "regulatory", "public policy", "policy analysis",
        "public administration", "research", "social policy",
    ),
    "artificial-intelligence": (
        "artificial intelligence", "machine learning", "ai", "python", "automation",
        "data science", "responsible ai", "statistics",
    ),
    "software-engineering": (
        "software engineering", "software development", "programming", "python",
        "javascript", "testing", "git", "api", "computer science",
    ),
}


def infer_interests_from_text(text: str) -> list[Interest]:
    """Match free-form text (course name or CV content) against known Interest records."""
    normalized = (text or "").lower()
    if not normalized.strip():
        return []

    scored: list[tuple[int, Interest]] = []
    all_interests = list(Interest.objects.all())
    for interest in all_interests:
        hits = 0
        if interest.name.lower() in normalized or interest.slug.replace("-", " ") in normalized:
            hits += 2
        for kw in INTEREST_KEYWORDS.get(interest.slug, ()):
            if re.search(rf"\b{re.escape(kw)}\b", normalized):
                hits += 1
        if hits > 0:
            scored.append((hits, interest))

    scored.sort(key=lambda pair: (-pair[0], pair[1].name))
    return [interest for _, interest in scored[:3]]


def extract_cv_skill_signals(cv_text: str) -> dict[str, Any]:
    """Detect career interest slugs and key skill terms from CV text in memory."""
    normalized = (cv_text or "").lower()
    matched_interests = infer_interests_from_text(normalized)

    detected_skills: list[str] = []
    seen = set()
    for interest in matched_interests:
        for kw in INTEREST_KEYWORDS.get(interest.slug, ()):
            if kw not in seen and re.search(rf"\b{re.escape(kw)}\b", normalized):
                seen.add(kw)
                detected_skills.append(kw)

    for cert in Certification.objects.all():
        for kw in cert.keyword_list():
            if kw not in seen and re.search(rf"\b{re.escape(kw)}\b", normalized):
                seen.add(kw)
                detected_skills.append(kw)

    return {
        "interests": matched_interests,
        "interest_slugs": [item.slug for item in matched_interests],
        "skills": detected_skills[:20],
    }


def get_student_interest_profile(student: Student | None, session=None) -> dict[str, Any]:
    """Collect unified interests from saved preferences, Academic Tracker, and CV Reviewer."""
    saved: list[Interest] = []
    from_certs: list[Interest] = []
    from_course: list[Interest] = []
    from_cv: list[Interest] = []
    sources: dict[str, list[str]] = {}

    def register(interest: Interest, label: str) -> None:
        sources.setdefault(interest.slug, [])
        if label not in sources[interest.slug]:
            sources[interest.slug].append(label)

    if student is not None:
        saved = list(student.interests.all())
        for item in saved:
            register(item, "Saved interest")

        tracked_records = student.student_certifications.select_related("certification").prefetch_related(
            "certification__interests"
        )
        seen_cert_interest_ids = set()
        for record in tracked_records:
            for item in record.certification.interests.all():
                if item.pk not in seen_cert_interest_ids:
                    seen_cert_interest_ids.add(item.pk)
                    from_certs.append(item)
                register(item, "Academic Tracker certification")

        if student.course:
            for item in infer_interests_from_text(student.course):
                from_course.append(item)
                register(item, "Your course")

        for item in student.cv_detected_interests.all():
            from_cv.append(item)
            register(item, "CV review")

    if session is not None:
        session_cv_slugs = session.get("last_cv_interest_slugs") or []
        if session_cv_slugs:
            for item in Interest.objects.filter(slug__in=session_cv_slugs):
                if all(existing.pk != item.pk for existing in from_cv):
                    from_cv.append(item)
                register(item, "CV review")

    unified_map: dict[int, Interest] = {}
    for group in (saved, from_certs, from_course, from_cv):
        for item in group:
            unified_map.setdefault(item.pk, item)

    unified = list(unified_map.values())
    return {
        "saved": saved,
        "from_certs": from_certs,
        "from_course": from_course,
        "from_cv": from_cv,
        "unified": unified,
        "unified_slugs": [item.slug for item in unified],
        "sources": sources,
    }


def get_recommended_certifications(
    student: Student | None,
    session=None,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Recommend professional certifications using interests, course, year, GPA, and CV signals."""
    profile = get_student_interest_profile(student, session=session)
    unified_ids = {item.pk for item in profile["unified"]}
    course_text = (student.course if student else "").lower()
    year = student.year_of_study if student else ""
    gpa_summary = student.calculate_gpa_summary() if student else {"gpa": None}
    gpa = gpa_summary.get("gpa")

    tracked_map: dict[int, StudentCertification] = {}
    if student is not None:
        for rec in student.student_certifications.select_related("certification"):
            tracked_map[rec.certification_id] = rec

    preferred_levels = {Certification.BEGINNER, Certification.INTERMEDIATE}
    if year in {Student.YEAR_1, Student.YEAR_2}:
        preferred_levels = {Certification.BEGINNER}
    elif year in {Student.YEAR_4, Student.YEAR_5_PLUS, Student.GRADUATE}:
        preferred_levels = {Certification.INTERMEDIATE, Certification.ADVANCED}
    if gpa is not None and gpa >= 3.5:
        preferred_levels.add(Certification.ADVANCED)

    recommendations: list[tuple[int, dict[str, Any]]] = []
    for cert in Certification.objects.prefetch_related("interests").all():
        score = 0
        reasons: list[str] = []

        cert_interests = list(cert.interests.all())
        matched_interest_names = [i.name for i in cert_interests if i.pk in unified_ids]
        if matched_interest_names:
            score += 40 * len(matched_interest_names)
            reasons.append(f"Aligns with your {', '.join(matched_interest_names)} track")

        if course_text:
            course_hits = [
                kw for kw in cert.course_keyword_list()
                if kw in course_text or any(part in course_text for part in kw.split() if len(part) > 3)
            ]
            if course_hits:
                score += 30
                reasons.append(f"Great fit for {student.course}")

        if cert.level in preferred_levels:
            score += 12
            if year:
                reasons.append(f"Well-paced for {year}")
            elif gpa is not None and gpa >= 3.5 and cert.level == Certification.ADVANCED:
                reasons.append(f"Strong stretch credential for your {gpa:.2f} GPA")

        tracked = tracked_map.get(cert.pk)
        if tracked is not None:
            # Keep tracked certs visible in their roadmap, slightly lower in "discover new" ranking
            score -= 5

        if not reasons:
            area_names = ", ".join(i.name for i in cert_interests) or "career readiness"
            reasons.append(f"High-demand starter credential in {area_names}")

        recommendations.append(
            (
                score,
                {
                    "certification": cert,
                    "score": score,
                    "reasons": reasons,
                    "tracked": tracked,
                    "interest_names": [i.name for i in cert_interests],
                },
            )
        )

    recommendations.sort(key=lambda pair: (-pair[0], pair[1]["certification"].name))
    return [entry for _, entry in recommendations[:limit]]


def get_matched_opportunities(
    student: Student | None,
    session=None,
    cv_text: str = "",
    job_limit: int = 6,
    event_limit: int = 4,
    article_limit: int = 4,
) -> dict[str, Any]:
    """Return personalized jobs, events, and articles with clear 'why it matches' badges."""
    profile = get_student_interest_profile(student, session=session)
    unified_interests = list(profile["unified"])
    unified_ids = {item.pk for item in unified_interests}

    cv_signals = extract_cv_skill_signals(cv_text) if cv_text else {"interests": [], "skills": []}
    for item in cv_signals["interests"]:
        unified_ids.add(item.pk)

    cv_keywords = set(cv_signals["skills"])
    if student and student.last_cv_keywords:
        cv_keywords.update(
            kw.strip().lower() for kw in student.last_cv_keywords.split(",") if kw.strip()
        )

    pursued_certs: list[Certification] = []
    pursued_cert_ids: set[int] = set()
    cert_keywords: set[str] = set()
    if student is not None:
        for rec in student.student_certifications.select_related("certification"):
            pursued_certs.append(rec.certification)
            pursued_cert_ids.add(rec.certification_id)
            cert_keywords.update(rec.certification.keyword_list())

    course_text = (student.course if student else "").lower()

    # Score & rank jobs
    scored_jobs = []
    for job in Job.objects.prefetch_related("interests", "preferred_certifications").all():
        score = 0
        reasons: list[str] = []
        job_interests = list(job.interests.all())
        matched_interest_names = [i.name for i in job_interests if i.pk in unified_ids]
        if matched_interest_names:
            score += 35 * len(matched_interest_names)
            reasons.append(f"Interest: {', '.join(matched_interest_names)}")

        matched_certs = [
            cert.name
            for cert in job.preferred_certifications.all()
            if cert.pk in pursued_cert_ids
        ]
        if matched_certs:
            score += 45
            reasons.append(f"Certification: {matched_certs[0]}")

        job_blob = f"{job.title} {job.description}".lower()
        cv_hits = [kw for kw in cv_keywords if kw and kw in job_blob]
        if cv_hits:
            score += min(30, 8 * len(cv_hits))
            reasons.append(f"CV skills: {', '.join(cv_hits[:3])}")

        cert_kw_hits = [kw for kw in cert_keywords if kw and kw in job_blob]
        if cert_kw_hits and not matched_certs:
            score += 18
            reasons.append(f"Academic tracker skill: {cert_kw_hits[0]}")

        if course_text and any(
            token in job_blob for token in re.findall(r"[a-z]{4,}", course_text)
        ):
            score += 15
            reasons.append(f"Course fit: {student.course}")

        if unified_ids and score == 0:
            continue
        scored_jobs.append((score, {"job": job, "score": score, "reasons": reasons[:3]}))

    scored_jobs.sort(key=lambda pair: (-pair[0], pair[1]["job"].title))
    matched_jobs = [item for _, item in scored_jobs[:job_limit]]

    # Events
    upcoming_events = Event.objects.filter(date__gte=timezone.now()).prefetch_related("interests")
    if unified_ids:
        filtered_events = upcoming_events.filter(interests__in=unified_ids).distinct()
    else:
        filtered_events = upcoming_events.distinct()
    matched_events = list(filtered_events[:event_limit])

    # Articles
    articles_qs = Article.objects.prefetch_related("interests")
    if unified_ids:
        filtered_articles = articles_qs.filter(interests__in=unified_ids).distinct()
    else:
        filtered_articles = articles_qs.distinct()
    matched_articles = list(filtered_articles[:article_limit])

    return {
        "jobs": matched_jobs,
        "events": matched_events,
        "articles": matched_articles,
        "unified_interests": unified_interests,
        "interest_sources": profile["sources"],
    }


def build_warm_cv_coaching(
    result: dict[str, Any],
    cv_text: str,
    student: Student | None = None,
    session=None,
) -> dict[str, Any]:
    """Build warm, encouraging, human feedback and link CV findings to Academic Tracker."""
    score = result["overall_score"]
    first_name = student.full_name.split()[0] if student and student.full_name else ""
    greeting_name = f", {first_name}" if first_name else ""

    if score >= 80:
        headline = f"You're looking really strong{greeting_name}!"
        summary = (
            "Your CV is clean, readable, and already highlights your story well. "
            "A couple of thoughtful tweaks below will help you stand out even more with hiring managers."
        )
        tone = "celebrate"
    elif score >= 60:
        headline = f"Great foundation{greeting_name} — you're well on your way!"
        summary = (
            "You already have solid building blocks in place. Focus on the top two or three "
            "gentle suggestions below, and you'll see an immediate lift in clarity and recruiter appeal."
        )
        tone = "encourage"
    else:
        headline = f"You've taken the most important step{greeting_name} — let's build this together."
        summary = (
            "Every standout CV goes through a few drafts. Start with the quick wins below "
            "one by one, or grab one of our friendly starter templates to save time."
        )
        tone = "support"

    normalized_cv = (cv_text or "").lower()
    highlighted_certs = []
    missing_tracked_certs = []
    academic_notes = []

    if student is not None:
        tracked_records = list(
            student.student_certifications.select_related("certification").all()
        )
        for rec in tracked_records:
            cert = rec.certification
            cert_terms = [cert.name.lower(), cert.provider.lower()] + cert.keyword_list()[:3]
            name_tokens = [tok for tok in re.findall(r"[a-z0-9]{3,}", cert.name.lower()) if tok not in {"certified", "certificate", "professional", "foundation", "level"}]
            present = (
                cert.name.lower() in normalized_cv
                or (len(name_tokens) >= 2 and sum(tok in normalized_cv for tok in name_tokens) >= 2)
            )
            entry = {
                "name": cert.name,
                "provider": cert.provider,
                "status": rec.get_status_display(),
                "progress": rec.progress_percent,
            }
            if present:
                highlighted_certs.append(entry)
            else:
                missing_tracked_certs.append(entry)

        if student.course:
            course_tokens = [tok for tok in re.findall(r"[a-z]{4,}", student.course.lower()) if tok not in {"bachelor", "science", "arts", "degree"}]
            if course_tokens and any(tok in normalized_cv for tok in course_tokens):
                academic_notes.append(
                    f"Nice work! Your degree ({student.course}) comes through clearly on your CV."
                )
            else:
                academic_notes.append(
                    f"Consider mentioning your programme ({student.course}) clearly under Education so recruiters see your academic focus right away."
                )

        gpa_summary = student.calculate_gpa_summary()
        gpa = gpa_summary.get("gpa")
        if gpa is not None:
            if gpa >= 3.4:
                if "gpa" in normalized_cv or f"{gpa:.1f}" in normalized_cv or "honours" in normalized_cv or "first class" in normalized_cv:
                    academic_notes.append(
                        f"Awesome — you're showcasing your strong {gpa:.2f} GPA ({gpa_summary['standing']})!"
                    )
                else:
                    academic_notes.append(
                        f"You have an impressive {gpa:.2f} GPA in your Academic Tracker ({gpa_summary['standing']}). Including it in your Education section can give graduate applications a real boost!"
                    )
            else:
                academic_notes.append(
                    "Tip: Instead of emphasizing GPA, spotlight your hands-on projects, certifications, and practical outcomes."
                )

    recommended_certs = get_recommended_certifications(student, session=session, limit=3)

    return {
        "headline": headline,
        "summary": summary,
        "tone": tone,
        "highlighted_certs": highlighted_certs,
        "missing_tracked_certs": missing_tracked_certs,
        "academic_notes": academic_notes,
        "recommended_certs": recommended_certs,
    }
