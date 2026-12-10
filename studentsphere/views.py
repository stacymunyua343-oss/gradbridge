from datetime import timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps

from django.contrib import messages
from django.db.models import Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .api_views import get_or_create_session_student, serialize_academic_state, serialize_student
from .ats import MAX_FILE_SIZE, analyze, extract_text
from .cv_templates import generate_docx, get_cv_template, get_cv_templates
from .forms import (
    CourseUnitForm,
    EmailLoginForm,
    InterestSelectionForm,
    OnboardingForm,
    StudentCustomCertificationForm,
    StudentForm,
)
from .matching import rank_recommendations, score_recommendation
from .models import (
    Article,
    Certification,
    CourseUnit,
    CvReview,
    Event,
    Interest,
    Job,
    ShortCourse,
    Student,
    StudentCertification,
    StudentCustomCertification,
)
from .recommendations import (
    build_warm_cv_coaching,
    extract_cv_skill_signals,
    get_matched_opportunities,
    get_recommended_certifications,
    get_student_interest_profile,
)


def get_current_student(request):
    """Return the session's student profile, if valid."""
    student_id = request.session.get("student_id")
    if student_id is None:
        return None

    try:
        return Student.objects.prefetch_related(
            "interests",
            "cv_detected_interests",
            "course_units",
            "student_certifications__certification__interests",
        ).get(pk=student_id)
    except (Student.DoesNotExist, TypeError, ValueError):
        return None


def student_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        student = get_current_student(request)
        if student is None:
            return redirect("login")
        if not student.onboarding_complete:
            return redirect("onboarding")
        return view_func(request, *args, **kwargs)

    return wrapped


def _grade_strengths(units):
    buckets = {}
    for unit in units:
        matched = extract_cv_skill_signals(unit.name)["interests"]
        area = matched[0].name if matched else unit.name.split()[0].title()
        bucket = buckets.setdefault(area, {"points": 0.0, "credits": 0.0, "courses": 0})
        credits = float(unit.credits)
        bucket["points"] += unit.grade_point * credits
        bucket["credits"] += credits
        bucket["courses"] += 1
    strengths = [
        {
            "area": name,
            "average": round(bucket["points"] / bucket["credits"], 2),
            "courses": bucket["courses"],
        }
        for name, bucket in buckets.items()
        if bucket["credits"]
    ]
    return sorted(strengths, key=lambda item: (-item["average"], item["area"]))


def _match_profile(student):
    if student is None:
        return {
            "interests": [],
            "course": "",
            "strengths": [],
            "cv_skills": [],
            "certifications": [],
        }
    return {
        "interests": list(student.interests.values_list("name", flat=True)),
        "course": student.course,
        "strengths": [
            item["area"]
            for item in _grade_strengths(list(student.course_units.all()))[:3]
        ],
        "cv_skills": [
            skill.strip().casefold()
            for skill in student.last_cv_keywords.split(",")
            if skill.strip()
        ],
        "certifications": list(
            student.student_certifications.select_related("certification").values_list(
                "certification__name",
                flat=True,
            )
        )
        + list(
            student.custom_certifications.values_list("name", flat=True)
        ),
    }


def _rank_items(items, student):
    profile = _match_profile(student)
    for item in items:
        if hasattr(item, "interests"):
            item.tags = list(item.interests.all())
        if isinstance(item, Job):
            item.tags.extend(
                item.preferred_certifications.values_list("name", flat=True)
            )
            item.tags.extend(
                skill.strip()
                for skill in item.required_skills.split(",")
                if skill.strip()
            )
    ranked = rank_recommendations(list(items), profile)
    for entry in ranked:
        entry["resource"].match_score = entry["score"]
        entry["resource"].match_reasons = entry["reasons"]
    return [entry["resource"] for entry in ranked]


def _apply_discovery_filters(request, queryset, kind):
    search = request.GET.get("q", "").strip()
    tag = request.GET.get("tag", "").strip()
    location = request.GET.get("location", "").strip()
    if search:
        query = Q(title__icontains=search) | Q(description__icontains=search)
        if kind == "jobs":
            query |= Q(company__icontains=search)
        else:
            query |= Q(location__icontains=search)
        queryset = queryset.filter(query)
    if tag:
        queryset = queryset.filter(interests__slug=tag)
    if location:
        queryset = queryset.filter(location__icontains=location)
    if kind == "jobs" and request.GET.get("type"):
        queryset = queryset.filter(job_type=request.GET["type"])
    if kind == "events":
        today = timezone.localdate()
        date_filter = request.GET.get("date")
        if date_filter == "week":
            queryset = queryset.filter(date__date__lte=today + timedelta(days=7))
        elif date_filter == "month":
            queryset = queryset.filter(date__date__lte=today + timedelta(days=30))
    return queryset.distinct()


def login(request):
    if request.method == "POST":
        form = EmailLoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].strip()
            student = Student.objects.filter(
                Q(personal_email__iexact=email) | Q(student_email__iexact=email)
            ).first()
            if student is None:
                student = Student.objects.create(personal_email=email)
            request.session["student_id"] = student.pk
            return redirect("home" if student.onboarding_complete else "onboarding")
    else:
        form = EmailLoginForm()
    return render(request, "login.html", {"form": form})


@require_POST
def logout(request):
    request.session.pop("student_id", None)
    return redirect("home")


def onboarding(request):
    student = get_current_student(request)
    if student is None:
        return redirect("login")
    if student.onboarding_complete:
        return redirect("home")
    if request.method == "POST":
        form = OnboardingForm(request.POST, instance=student)
        if form.is_valid():
            student = form.save(commit=False)
            student.onboarding_complete = True
            student.save()
            suggested = Interest.objects.filter(
                pk__in=[
                    interest.pk
                    for interest in extract_cv_skill_signals(student.course)["interests"]
                ]
            )
            if suggested:
                student.interests.add(*suggested)
            messages.success(request, "Your profile is ready. Welcome to GradBridge!")
            return redirect("home")
    else:
        form = OnboardingForm(instance=student)
    return render(request, "onboarding.html", {"form": form})


@student_required
def profile(request):
    student = get_current_student(request)
    if request.method == "POST":
        form = OnboardingForm(request.POST, instance=student)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.onboarding_complete = True
            updated.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("dashboard")
    else:
        form = OnboardingForm(instance=student)
    return render(request, "profile.html", {"student": student, "form": form})


def filter_by_interest(queryset, request):
    """Apply a URL override first, then unified student interests, otherwise show all."""
    if "interest" in request.GET:
        active_slug = request.GET.get("interest", "")
        if active_slug == "all":
            return queryset.distinct(), active_slug

        interest_obj = Interest.objects.filter(slug=active_slug).first()
        if interest_obj is None:
            return queryset.none(), active_slug
        return queryset.filter(interests=interest_obj).distinct(), active_slug

    student = get_current_student(request)
    profile = get_student_interest_profile(student, session=request.session)
    unified = profile["unified"]
    if unified:
        return queryset.filter(interests__in=unified).distinct(), None
    return queryset.distinct(), "all"


def _filtered_list_context(request, queryset, route_name):
    """Build shared filter-bar context for events, jobs, and articles pages."""
    student = get_current_student(request)
    filtered_items, active = filter_by_interest(queryset, request)
    profile = get_student_interest_profile(student, session=request.session)
    unified_interests = profile["unified"]
    return {
        "interests": Interest.objects.all(),
        "active": active,
        "student": student,
        "saved_interest_names": ", ".join(item.name for item in unified_interests),
        "saved_interest_slugs": [item.slug for item in unified_interests],
        "interest_sources": profile["sources"],
        "filter_url_name": route_name,
        "filtered_items": filtered_items,
    }


def home(request):
    student = get_current_student(request)
    stats = {
        "certifications": Certification.objects.count(),
        "jobs": Job.objects.count(),
        "events": Event.objects.count() + Article.objects.count(),
    }
    return render(
        request,
        "home.html",
        {
            "student": student,
            "stats": stats,
        },
    )


def academictracker(request):
    student = get_current_student(request)
    unit_form = CourseUnitForm()
    custom_certification_form = StudentCustomCertificationForm()
    if request.method == "POST":
        if student is None:
            student = get_or_create_session_student(request)
        action = request.POST.get("action", "add_course")
        if action == "add_course":
            unit_form = CourseUnitForm(request.POST)
            if unit_form.is_valid():
                unit = unit_form.save(commit=False)
                unit.student = student
                unit.save()
                messages.success(request, "Course added to your academic tracker.")
                return redirect("academictracker")
        elif action == "delete_course":
            unit = get_object_or_404(
                CourseUnit,
                pk=request.POST.get("course_id"),
                student=student,
            )
            unit.delete()
            messages.success(request, "Course removed from your tracker.")
            return redirect("academictracker")
        elif action == "save_target":
            try:
                target = Decimal(request.POST.get("target_gpa", ""))
                if target < Decimal("0") or target > Decimal("4"):
                    raise InvalidOperation
                student.target_gpa = target.quantize(Decimal("0.01"))
                student.save(update_fields=["target_gpa"])
                messages.success(request, "Your GPA target has been saved.")
                return redirect("academictracker")
            except (InvalidOperation, ValueError):
                messages.error(request, "Enter a GPA target from 0.00 to 4.00.")
        elif action == "update_certification":
            cert = get_object_or_404(
                Certification,
                pk=request.POST.get("certification_id"),
            )
            status = request.POST.get("status", StudentCertification.INTERESTED)
            if status in dict(StudentCertification.STATUS_CHOICES):
                progress = 100 if status == StudentCertification.COMPLETED else 0
                StudentCertification.objects.update_or_create(
                    student=student,
                    certification=cert,
                    defaults={"status": status, "progress_percent": progress},
                )
                messages.success(request, "Certification roadmap updated.")
            return redirect("academictracker")
        elif action == "add_custom_certification":
            custom_certification_form = StudentCustomCertificationForm(request.POST)
            if custom_certification_form.is_valid():
                custom = custom_certification_form.save(commit=False)
                custom.student = student
                custom.save()
                messages.success(request, "Custom certification added to your roadmap.")
                return redirect("academictracker")
        elif action == "update_custom_certification":
            custom = get_object_or_404(
                StudentCustomCertification,
                pk=request.POST.get("certification_id"),
                student=student,
            )
            status = request.POST.get("status", "")
            if status in dict(StudentCustomCertification.STATUS_CHOICES):
                custom.status = status
                custom.save(update_fields=["status"])
                messages.success(request, "Custom certification status updated.")
            else:
                messages.error(request, "Choose a valid certification status.")
            return redirect("academictracker")
        elif action == "delete_custom_certification":
            get_object_or_404(
                StudentCustomCertification,
                pk=request.POST.get("certification_id"),
                student=student,
            ).delete()
            messages.success(request, "Custom certification removed.")
            return redirect("academictracker")

    academic_state = serialize_academic_state(request, student)
    units = list(student.course_units.all()) if student is not None else []
    gpa_summary = (
        student.calculate_gpa_summary()
        if student is not None
        else {
            "gpa": None,
            "total_credits": 0.0,
            "unit_count": 0,
            "standing": "Add your courses to calculate your GPA",
            "semesters": [],
        }
    )
    semesters = gpa_summary["semesters"]
    chart_points = " ".join(
        f"{25 + index * (350 / max(len(semesters) - 1, 1)):.1f},{180 - semester['gpa'] * 35:.1f}"
        for index, semester in enumerate(semesters)
    )
    short_courses = _rank_items(
        ShortCourse.objects.prefetch_related("tags"),
        student,
    )
    tracked = (
        {
            record.certification_id: record
            for record in student.student_certifications.select_related("certification")
        }
        if student is not None
        else {}
    )
    certifications = []
    for cert in Certification.objects.prefetch_related("interests"):
        cert.tags = cert.interests.all()
        match = score_recommendation(cert, _match_profile(student))
        cert.match_score = match["score"]
        cert.match_reasons = match["reasons"]
        cert.tracked_record = tracked.get(cert.pk)
        certifications.append(cert)
    certifications.sort(key=lambda item: (-item.match_score, item.name))
    return render(
        request,
        "academictracker.html",
        {
            "student": student,
            "academic_state": academic_state,
            "interests": Interest.objects.all(),
            "unit_form": unit_form,
            "custom_certification_form": custom_certification_form,
            "units": units,
            "gpa": gpa_summary,
            "chart_points": chart_points,
            "strengths": _grade_strengths(units)[:3],
            "short_courses": short_courses[:4],
            "certifications": certifications[:8],
            "custom_certifications": student.custom_certifications.all() if student is not None else [],
        },
    )


@require_http_methods(["GET", "POST"])
def CVreviewer(request):
    student = get_current_student(request)
    result = None
    coaching = None
    error = None
    job_description = ""
    cv_text = ""

    selected_job_id = request.GET.get("job")
    if request.method == "GET" and selected_job_id and selected_job_id.isdigit():
        selected_job = Job.objects.filter(pk=int(selected_job_id)).first()
        if selected_job is not None:
            job_description = (
                f"{selected_job.title} at {selected_job.company} ({selected_job.location})\n\n"
                f"{selected_job.description}"
            ).strip()

    if request.method == "POST":
        job_description = request.POST.get("job_description", "")
        cv_text = request.POST.get("cv_text", "").strip()
        uploaded_file = request.FILES.get("cv_file")
        if len(cv_text) > 100_000:
            error = "Pasted CV text must be 100,000 characters or fewer."
        elif uploaded_file is None and not cv_text:
            error = "Upload a PDF or DOCX CV, or paste your CV text."
        elif uploaded_file is not None and cv_text:
            error = "Choose either a file or pasted text, not both."
        elif uploaded_file is None:
            result = analyze(cv_text, job_description=job_description)
        else:
            extension = uploaded_file.name.rsplit(".", 1)[-1].lower() if "." in uploaded_file.name else ""
            if extension not in {"pdf", "docx"}:
                error = "Unsupported file type. Please upload a PDF or DOCX file."
            elif uploaded_file.size > MAX_FILE_SIZE:
                error = "The uploaded file is larger than the 5 MB limit."
            else:
                try:
                    cv_text = extract_text(uploaded_file)
                    result = analyze(
                        cv_text,
                        job_description=job_description,
                        file_meta=getattr(uploaded_file, "ats_file_meta", None),
                    )
                    cv_signals = extract_cv_skill_signals(cv_text)
                    request.session["last_cv_score"] = result["overall_score"]
                    if cv_signals["interest_slugs"]:
                        request.session["last_cv_interest_slugs"] = cv_signals["interest_slugs"]

                    if student is not None:
                        student.last_cv_score = result["overall_score"]
                        student.last_cv_keywords = ", ".join(cv_signals["skills"])
                        student.last_cv_reviewed_at = timezone.now()
                        student.save(
                            update_fields=[
                                "last_cv_score",
                                "last_cv_keywords",
                                "last_cv_reviewed_at",
                            ]
                        )
                        if cv_signals["interests"]:
                            student.cv_detected_interests.set(cv_signals["interests"])
                        else:
                            student.cv_detected_interests.clear()
                        CvReview.objects.create(
                            student=student,
                            overall_score=result["overall_score"],
                            categories=result["categories"],
                            suggestions=result["fix_suggestions"],
                            matched_keywords=result["keywords"]["matched"],
                        )

                    coaching = build_warm_cv_coaching(
                        result,
                        cv_text,
                        student=student,
                        session=request.session,
                    )
                except ValueError as exc:
                    error = str(exc)

        if result is not None and uploaded_file is None:
            cv_signals = extract_cv_skill_signals(cv_text)
            request.session["last_cv_score"] = result["overall_score"]
            request.session["last_cv_interest_slugs"] = cv_signals["interest_slugs"]
            if student is not None:
                student.last_cv_score = result["overall_score"]
                student.last_cv_keywords = ", ".join(cv_signals["skills"])
                student.last_cv_reviewed_at = timezone.now()
                student.save(
                    update_fields=[
                        "last_cv_score",
                        "last_cv_keywords",
                        "last_cv_reviewed_at",
                    ]
                )
                student.cv_detected_interests.set(cv_signals["interests"])
                CvReview.objects.create(
                    student=student,
                    overall_score=result["overall_score"],
                    categories=result["categories"],
                    suggestions=result["fix_suggestions"],
                    matched_keywords=result["keywords"]["matched"],
                )
            coaching = build_warm_cv_coaching(
                result,
                cv_text,
                student=student,
                session=request.session,
            )

    matched = get_matched_opportunities(
        student,
        session=request.session,
        cv_text=cv_text,
        job_limit=6,
        event_limit=3,
        article_limit=3,
    )
    tracked_certifications = (
        list(student.student_certifications.select_related("certification").all())
        if student is not None
        else []
    )
    recommended_certs = get_recommended_certifications(
        student,
        session=request.session,
        limit=3,
    )
    cv_jobs_payload = [
        {
            "id": item["job"].pk,
            "title": item["job"].title,
            "company": item["job"].company,
            "location": item["job"].location,
            "job_type": item["job"].get_job_type_display(),
            "description": item["job"].description,
        }
        for item in matched["jobs"]
    ]

    return render(
        request,
        "CVreviewer.html",
        {
            "student": student,
            "result": result,
            "coaching": coaching,
            "error": error,
            "job_description": job_description,
            "cv_text": cv_text,
            "matched_jobs": matched["jobs"],
            "matched_events": matched["events"],
            "matched_articles": matched["articles"],
            "tracked_certifications": tracked_certifications,
            "recommended_certs": recommended_certs,
            "cv_jobs_payload": cv_jobs_payload,
            "history": student.cv_reviews.all()[:8] if student is not None else [],
            "recommended_short_courses": _rank_items(
                ShortCourse.objects.prefetch_related("tags"),
                student,
            )[:3],
        },
    )


def cv_templates(request):
    return render(
        request,
        "cv_templates.html",
        {
            "student": get_current_student(request),
            "templates": get_cv_templates(),
        },
    )


def cv_template_detail(request, slug):
    template = get_cv_template(slug)
    if template is None:
        raise Http404("CV template not found.")
    return render(
        request,
        "cv_template_detail.html",
        {
            "student": get_current_student(request),
            "template": template,
        },
    )


def cv_template_download(request, slug):
    template = get_cv_template(slug)
    if template is None:
        raise Http404("CV template not found.")
    document = generate_docx(slug)
    response = HttpResponse(
        document.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    response["Content-Disposition"] = f'attachment; filename="{slug}.docx"'
    return response


def student_details(request):
    """Create or update the session's student details and interest profile."""
    student = get_current_student(request)
    if request.method == "POST":
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            student = form.save()
            request.session["student_id"] = student.pk
            messages.success(request, "Your student profile and interests have been saved.")
            return redirect("dashboard")
    else:
        form = StudentForm(instance=student)

    return render(
        request,
        "student_details.html",
        {
            "student": student,
            "form": form,
        },
    )


def events(request):
    queryset = Event.objects.filter(date__gte=timezone.now()).prefetch_related("interests")
    context = _filtered_list_context(request, queryset, "events")
    filtered = _apply_discovery_filters(
        request,
        context.pop("filtered_items"),
        "events",
    )
    context["events"] = _rank_items(filtered, context["student"])
    context.update(
        {
            "query": request.GET.get("q", ""),
            "tag": request.GET.get("tag", ""),
            "location": request.GET.get("location", ""),
            "date_filter": request.GET.get("date", ""),
        }
    )
    return render(request, "events.html", context)


def jobsearch(request):
    context = _filtered_list_context(
        request,
        Job.objects.prefetch_related("interests", "preferred_certifications"),
        "jobs",
    )
    filtered = _apply_discovery_filters(
        request,
        context.pop("filtered_items"),
        "jobs",
    )
    student = context["student"]
    jobs_list = _rank_items(filtered, student)

    pursued_cert_ids = set()
    if student is not None:
        pursued_cert_ids = set(
            student.student_certifications.values_list("certification_id", flat=True)
        )

    cv_keywords = set()
    if student and student.last_cv_keywords:
        cv_keywords = {
            kw.strip().lower() for kw in student.last_cv_keywords.split(",") if kw.strip()
        }

    job_cards = []
    for job in jobs_list:
        reasons = []
        matched_certs = [
            cert.name
            for cert in job.preferred_certifications.all()
            if cert.pk in pursued_cert_ids
        ]
        if matched_certs:
            reasons.append(f"Matches your certification: {matched_certs[0]}")
        job_blob = f"{job.title} {job.description}".lower()
        cv_hits = [kw for kw in cv_keywords if kw in job_blob]
        if cv_hits:
            reasons.append(f"Matches your CV: {', '.join(cv_hits[:2])}")
        job_cards.append(
            {
                "job": job,
                "reasons": reasons or job.match_reasons,
                "match_score": job.match_score,
            }
        )

    context["jobs"] = jobs_list
    context["job_cards"] = job_cards
    context["job_types"] = [choice[1] for choice in Job.JOB_TYPE_CHOICES]
    context["query"] = request.GET.get("q", "")
    context["tag"] = request.GET.get("tag", "")
    context["location"] = request.GET.get("location", "")
    context["job_type"] = request.GET.get("type", "")
    return render(request, "jobs.html", context)


def articles(request):
    context = _filtered_list_context(
        request,
        Article.objects.prefetch_related("interests"),
        "articles",
    )
    context["articles"] = context.pop("filtered_items")
    context["article_kinds"] = [choice[1] for choice in Article.KIND_CHOICES]
    return render(request, "articles.html", context)


def interest(request):
    student = get_current_student(request)
    profile = get_student_interest_profile(student, session=request.session)
    saved_ids = {item.pk for item in profile["saved"]}
    form = InterestSelectionForm(
        request.POST or None,
        initial={"interests": student.interests.all() if student is not None else Interest.objects.none()},
    )
    if request.method == "POST" and form.is_valid():
        if student is None:
            student = get_or_create_session_student(request)
        form.save_for(student)
        messages.success(request, "Your interests have been updated.")
        return redirect("interest")
    interest_tracks = Interest.objects.annotate(
        cert_count=Count("certifications", distinct=True),
        job_count=Count("jobs", distinct=True),
        event_count=Count("events", distinct=True),
        article_count=Count("articles", distinct=True),
    )
    return render(
        request,
        "interest.html",
        {
            "student": student,
            "interest_tracks": interest_tracks,
            "saved_interest_ids": saved_ids,
            "form": form,
            "suggested_interests": [
                item for item in profile["from_course"] if item.pk not in saved_ids
            ],
        },
    )


def dashboard(request):
    student = get_current_student(request)
    if request.method == "POST":
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            student = form.save()
            request.session["student_id"] = student.pk
            messages.success(request, "Your student profile and interests have been saved.")
            return redirect("dashboard")
    else:
        form = StudentForm(instance=student)

    event_queryset = Event.objects.filter(date__gte=timezone.now()).prefetch_related("interests")
    job_queryset = Job.objects.prefetch_related("interests", "preferred_certifications")
    article_queryset = Article.objects.prefetch_related("interests")

    profile = get_student_interest_profile(student, session=request.session)
    unified_interests = profile["unified"]

    if unified_interests:
        event_queryset, active = filter_by_interest(event_queryset, request)
        job_queryset, _ = filter_by_interest(job_queryset, request)
        article_queryset, _ = filter_by_interest(article_queryset, request)
    else:
        active = "all"

    gpa_summary = student.calculate_gpa_summary() if student is not None else None
    tracked_certifications = (
        list(student.student_certifications.select_related("certification").all())
        if student is not None
        else []
    )
    recommended_certifications = get_recommended_certifications(
        student,
        session=request.session,
        limit=3,
    )

    dashboard_profile_data = {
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

    return render(
        request,
        "dashboard.html",
        {
            "student": student,
            "form": form,
            "dashboard_profile_data": dashboard_profile_data,
            "interests": Interest.objects.all(),
            "active": active,
            "saved_interest_names": ", ".join(item.name for item in unified_interests),
            "saved_interest_slugs": [item.slug for item in unified_interests],
            "interest_sources": profile["sources"],
            "gpa_summary": gpa_summary,
            "tracked_certifications": tracked_certifications,
            "recommended_certifications": recommended_certifications,
            "events": event_queryset[:3],
            "jobs": job_queryset[:3],
            "articles": article_queryset[:3],
            "last_cv_score": (
                student.last_cv_score
                if student and student.last_cv_score is not None
                else request.session.get("last_cv_score")
            ),
        },
    )
