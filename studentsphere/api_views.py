"""JSON API endpoints powering interactive React components in GradBridge."""

from __future__ import annotations

from functools import wraps
import json
import re
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_http_methods

from .models import Certification, CourseUnit, Interest, Student, StudentCertification
from .recommendations import (
    get_matched_opportunities,
    get_recommended_certifications,
    get_student_interest_profile,
)


def get_or_create_session_student(request) -> Student:
    """Return the session's Student profile, creating one if needed."""
    student_id = request.session.get("student_id")
    if student_id is not None:
        try:
            return Student.objects.prefetch_related("interests", "cv_detected_interests").get(pk=student_id)
        except (Student.DoesNotExist, TypeError, ValueError):
            pass

    student = Student.objects.create()
    request.session["student_id"] = student.pk
    return student


def get_session_student(request) -> Student | None:
    student_id = request.session.get("student_id")
    if student_id is None:
        return None
    try:
        return Student.objects.prefetch_related("interests", "cv_detected_interests").get(pk=student_id)
    except (Student.DoesNotExist, TypeError, ValueError):
        return None


def api_student_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        student = get_session_student(request)
        if student is None:
            return JsonResponse(
                {"ok": False, "error": "Sign in to access your student profile."},
                status=401,
            )
        if not student.onboarding_complete:
            return JsonResponse(
                {"ok": False, "error": "Complete your profile before using this feature."},
                status=403,
            )
        return view_func(request, *args, **kwargs)

    return wrapped


def _parse_json(request) -> dict:
    try:
        body = request.body.decode("utf-8") if request.body else "{}"
        return json.loads(body) if body.strip() else {}
    except (ValueError, UnicodeDecodeError):
        return {}


def serialize_student(student: Student | None) -> dict:
    if student is None:
        return {
            "id": None,
            "full_name": "",
            "course": "",
            "phone_number": "",
            "university": "",
            "onboarding_complete": False,
            "year_of_study": "",
            "student_email": "",
            "personal_email": "",
            "target_gpa": 3.5,
            "interest_ids": [],
            "interest_names": [],
            "profile_completion": 0,
            "last_cv_score": None,
            "gpa_summary": {
                "gpa": None,
                "total_credits": 0.0,
                "unit_count": 0,
                "standing": "Add your courses to calculate your GPA",
                "semesters": [],
            },
        }

    interests = list(student.interests.all())
    return {
        "id": student.pk,
        "full_name": student.full_name,
        "course": student.course,
        "phone_number": student.phone_number,
        "university": student.university,
        "onboarding_complete": student.onboarding_complete,
        "year_of_study": student.year_of_study,
        "student_email": student.student_email,
        "personal_email": student.personal_email,
        "target_gpa": float(student.target_gpa) if student.target_gpa is not None else 3.5,
        "interest_ids": [item.pk for item in interests],
        "interest_names": [item.name for item in interests],
        "profile_completion": student.profile_completion_percent(),
        "last_cv_score": student.last_cv_score,
        "gpa_summary": student.calculate_gpa_summary(),
    }


def serialize_academic_state(request, student: Student | None) -> dict:
    all_interests = [
        {"id": item.pk, "name": item.name, "slug": item.slug, "description": item.description}
        for item in Interest.objects.all()
    ]
    course_units = []
    tracked_certifications = []

    if student is not None:
        for unit in student.course_units.all():
            course_units.append(
                {
                    "id": unit.pk,
                    "code": unit.code,
                    "name": unit.name,
                    "semester": unit.semester,
                    "credits": float(unit.credits),
                    "grade": unit.grade,
                    "grade_point": unit.grade_point,
                }
            )
        for rec in student.student_certifications.select_related("certification").prefetch_related(
            "certification__interests"
        ):
            cert = rec.certification
            tracked_certifications.append(
                {
                    "id": rec.pk,
                    "certification_id": cert.pk,
                    "name": cert.name,
                    "provider": cert.provider,
                    "level": cert.level,
                    "duration": cert.duration,
                    "cost_estimate": cert.cost_estimate,
                    "url": cert.url,
                    "status": rec.status,
                    "status_label": rec.get_status_display(),
                    "progress_percent": rec.progress_percent,
                    "interests": [i.name for i in cert.interests.all()],
                }
            )

    recommended_entries = get_recommended_certifications(
        student,
        session=request.session,
        limit=12,
    )
    recommended = []
    for entry in recommended_entries:
        cert = entry["certification"]
        tracked = entry["tracked"]
        recommended.append(
            {
                "id": cert.pk,
                "name": cert.name,
                "slug": cert.slug,
                "provider": cert.provider,
                "level": cert.level,
                "duration": cert.duration,
                "cost_estimate": cert.cost_estimate,
                "description": cert.description,
                "url": cert.url,
                "reasons": entry["reasons"],
                "interests": entry["interest_names"],
                "tracked_status": tracked.status if tracked else None,
                "progress_percent": tracked.progress_percent if tracked else 0,
            }
        )

    matched = get_matched_opportunities(
        student,
        session=request.session,
        job_limit=4,
        event_limit=3,
        article_limit=3,
    )
    opportunities_preview = {
        "jobs": [
            {
                "id": item["job"].pk,
                "title": item["job"].title,
                "company": item["job"].company,
                "location": item["job"].location,
                "job_type": item["job"].get_job_type_display(),
                "reasons": item["reasons"],
                "apply_link": item["job"].apply_link,
            }
            for item in matched["jobs"]
        ],
        "events": [
            {
                "id": ev.pk,
                "title": ev.title,
                "location": ev.location,
                "date": ev.date.strftime("%d %b %Y"),
                "link": ev.link,
            }
            for ev in matched["events"]
        ],
        "articles": [
            {
                "id": art.pk,
                "title": art.title,
                "kind": art.get_kind_display(),
                "source": art.source,
                "url": art.url,
            }
            for art in matched["articles"]
        ],
    }

    profile_links = get_student_interest_profile(student, session=request.session)

    return {
        "student": serialize_student(student),
        "course_units": course_units,
        "tracked_certifications": tracked_certifications,
        "recommended_certifications": recommended,
        "all_interests": all_interests,
        "grade_choices": [
            {"value": code, "label": label, "points": CourseUnit.GRADE_POINTS[code]}
            for code, label in CourseUnit.GRADE_CHOICES
        ],
        "year_choices": [
            {"value": code, "label": label} for code, label in Student.YEAR_OF_STUDY_CHOICES
        ],
        "interest_sources": profile_links["sources"],
        "opportunities_preview": opportunities_preview,
    }


@require_http_methods(["GET", "POST"])
def api_student_profile(request):
    if request.method == "GET":
        student = get_session_student(request)
        return JsonResponse(
            {
                "student": serialize_student(student),
                "all_interests": [
                    {"id": item.pk, "name": item.name, "slug": item.slug}
                    for item in Interest.objects.all()
                ],
                "year_choices": [
                    {"value": code, "label": label}
                    for code, label in Student.YEAR_OF_STUDY_CHOICES
                ],
            }
        )

    payload = _parse_json(request)
    errors = {}
    student = get_session_student(request)

    student_email = (payload.get("student_email") or "").strip()
    personal_email = (payload.get("personal_email") or "").strip()
    phone_number = (
        (payload.get("phone_number") or "").strip()
        if "phone_number" in payload
        else None
    )
    university = (
        (payload.get("university") or "").strip()
        if "university" in payload
        else None
    )

    if student_email:
        try:
            validate_email(student_email)
        except ValidationError:
            errors["student_email"] = "Please enter a valid student email address."

    if personal_email:
        try:
            validate_email(personal_email)
        except ValidationError:
            errors["personal_email"] = "Please enter a valid personal email address."

    normalized_phone = (
        re.sub(r"[\s().-]", "", phone_number)
        if phone_number is not None
        else (student.phone_number if student is not None else "")
    )
    if normalized_phone and not re.fullmatch(r"\+?\d{7,15}", normalized_phone):
        errors["phone_number"] = "Enter a valid phone number with 7 to 15 digits."

    year_of_study = (payload.get("year_of_study") or "").strip()
    valid_years = {choice[0] for choice in Student.YEAR_OF_STUDY_CHOICES}
    if year_of_study and year_of_study not in valid_years:
        errors["year_of_study"] = "Please choose a valid year of study."

    if errors:
        return JsonResponse({"ok": False, "errors": errors}, status=400)

    student = student or get_or_create_session_student(request)
    student.full_name = (payload.get("full_name") or "").strip()[:150]
    student.course = (payload.get("course") or "").strip()[:180]
    student.phone_number = normalized_phone
    if university is not None:
        student.university = university[:180]
    student.year_of_study = year_of_study
    student.student_email = student_email
    student.personal_email = personal_email
    student.save()

    if "interest_ids" in payload and isinstance(payload["interest_ids"], list):
        valid_ids = [int(i) for i in payload["interest_ids"] if str(i).isdigit()]
        student.interests.set(Interest.objects.filter(pk__in=valid_ids))

    student.onboarding_complete = student.onboarding_complete or bool(
        student.full_name
        and (student.personal_email or student.student_email)
        and student.phone_number
        and student.course
        and student.university
    )
    student.save(update_fields=["onboarding_complete"])
    student.refresh_from_db()
    return JsonResponse(
        {
            "ok": True,
            "message": "Your GradBridge student profile has been saved!",
            "student": serialize_student(student),
        }
    )


@require_GET
def api_academic_state(request):
    student = get_session_student(request)
    return JsonResponse(serialize_academic_state(request, student))


@require_http_methods(["POST"])
def api_academic_add_unit(request):
    payload = _parse_json(request)
    name = (payload.get("name") or "").strip()
    if not name:
        return JsonResponse({"ok": False, "error": "Please enter a course or unit name."}, status=400)

    code = (payload.get("code") or "").strip()[:30]
    semester = (payload.get("semester") or "Year 1 · Semester 1").strip()[:80]
    grade = (payload.get("grade") or "A").strip()
    if grade not in CourseUnit.GRADE_POINTS:
        return JsonResponse({"ok": False, "error": "Please select a valid grade."}, status=400)

    try:
        credits = Decimal(str(payload.get("credits", "3.0")))
        if credits <= 0 or credits > 15:
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        return JsonResponse({"ok": False, "error": "Credits should be between 0.5 and 15."}, status=400)

    student = get_or_create_session_student(request)
    CourseUnit.objects.create(
        student=student,
        code=code,
        name=name[:180],
        semester=semester,
        credits=credits,
        grade=grade,
    )
    return JsonResponse({"ok": True, "state": serialize_academic_state(request, student)})


@require_http_methods(["DELETE", "POST"])
def api_academic_delete_unit(request, unit_id: int):
    student = get_session_student(request)
    if student is None:
        return JsonResponse({"ok": False, "error": "No active student profile."}, status=404)

    unit = get_object_or_404(CourseUnit, pk=unit_id, student=student)
    unit.delete()
    return JsonResponse({"ok": True, "state": serialize_academic_state(request, student)})


@require_http_methods(["POST"])
def api_academic_update_certification(request):
    payload = _parse_json(request)
    cert_id = payload.get("certification_id")
    status = (payload.get("status") or StudentCertification.INTERESTED).strip()
    certification = get_object_or_404(Certification, pk=cert_id)
    student = get_or_create_session_student(request)

    if status == "remove":
        StudentCertification.objects.filter(student=student, certification=certification).delete()
        return JsonResponse({"ok": True, "state": serialize_academic_state(request, student)})

    valid_statuses = {choice[0] for choice in StudentCertification.STATUS_CHOICES}
    if status not in valid_statuses:
        return JsonResponse({"ok": False, "error": "Invalid certification status."}, status=400)

    raw_progress = payload.get("progress_percent")
    if status == StudentCertification.COMPLETED:
        progress = 100
    elif raw_progress is not None:
        try:
            progress = max(0, min(100, int(raw_progress)))
        except (ValueError, TypeError):
            progress = 0
    else:
        progress = 35 if status == StudentCertification.IN_PROGRESS else 10

    StudentCertification.objects.update_or_create(
        student=student,
        certification=certification,
        defaults={"status": status, "progress_percent": progress},
    )
    return JsonResponse({"ok": True, "state": serialize_academic_state(request, student)})


@require_http_methods(["POST"])
def api_academic_update_interests(request):
    payload = _parse_json(request)
    interest_ids = payload.get("interest_ids", [])
    if not isinstance(interest_ids, list):
        return JsonResponse({"ok": False, "error": "interest_ids must be a list."}, status=400)

    student = get_or_create_session_student(request)
    valid_ids = [int(i) for i in interest_ids if str(i).isdigit()]
    student.interests.set(Interest.objects.filter(pk__in=valid_ids))
    return JsonResponse({"ok": True, "state": serialize_academic_state(request, student)})


@require_http_methods(["POST"])
def api_academic_target_gpa(request):
    payload = _parse_json(request)
    try:
        target = Decimal(str(payload.get("target_gpa", "3.5")))
        if target < Decimal("1.0") or target > Decimal("4.0"):
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        return JsonResponse({"ok": False, "error": "Target GPA must be between 1.00 and 4.00."}, status=400)

    student = get_or_create_session_student(request)
    student.target_gpa = target.quantize(Decimal("0.01"))
    student.save(update_fields=["target_gpa"])
    return JsonResponse({"ok": True, "state": serialize_academic_state(request, student)})
