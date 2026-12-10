from decimal import Decimal

from django.db import models


class Interest(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class Certification(models.Model):
    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"

    LEVEL_CHOICES = (
        (BEGINNER, "Beginner / Foundational"),
        (INTERMEDIATE, "Intermediate / Associate"),
        (ADVANCED, "Advanced / Professional"),
    )

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    provider = models.CharField(max_length=150)
    level = models.CharField(max_length=30, choices=LEVEL_CHOICES, default=BEGINNER)
    duration = models.CharField(max_length=80, blank=True)
    cost_estimate = models.CharField(max_length=80, blank=True)
    description = models.TextField()
    url = models.URLField(blank=True)
    keywords = models.TextField(
        blank=True,
        help_text="Comma-separated skill keywords used for CV and job matching.",
    )
    recommended_for_courses = models.TextField(
        blank=True,
        help_text="Comma-separated degree or course keywords.",
    )
    interests = models.ManyToManyField(
        Interest,
        blank=True,
        related_name="certifications",
    )

    class Meta:
        ordering = ("name",)

    def keyword_list(self):
        return [item.strip().lower() for item in self.keywords.split(",") if item.strip()]

    def course_keyword_list(self):
        return [
            item.strip().lower()
            for item in self.recommended_for_courses.split(",")
            if item.strip()
        ]

    def __str__(self):
        return f"{self.name} ({self.provider})"


class Student(models.Model):
    YEAR_1 = "Year 1"
    YEAR_2 = "Year 2"
    YEAR_3 = "Year 3"
    YEAR_4 = "Year 4"
    YEAR_5_PLUS = "Year 5+"
    GRADUATE = "Recent Graduate"

    YEAR_OF_STUDY_CHOICES = (
        (YEAR_1, "Year 1"),
        (YEAR_2, "Year 2"),
        (YEAR_3, "Year 3"),
        (YEAR_4, "Year 4"),
        (YEAR_5_PLUS, "Year 5+"),
        (GRADUATE, "Recent Graduate"),
    )

    full_name = models.CharField(max_length=150, blank=True)
    course = models.CharField(max_length=180, blank=True)
    phone_number = models.CharField(max_length=30, blank=True)
    university = models.CharField(max_length=180, blank=True)
    onboarding_complete = models.BooleanField(default=False)
    year_of_study = models.CharField(
        max_length=40,
        choices=YEAR_OF_STUDY_CHOICES,
        blank=True,
    )
    student_email = models.EmailField(blank=True)
    personal_email = models.EmailField(blank=True)
    target_gpa = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
    )
    interests = models.ManyToManyField(
        Interest,
        blank=True,
        related_name="students",
    )
    cv_detected_interests = models.ManyToManyField(
        Interest,
        blank=True,
        related_name="cv_matched_students",
    )
    last_cv_score = models.PositiveSmallIntegerField(null=True, blank=True)
    last_cv_keywords = models.TextField(blank=True)
    last_cv_reviewed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def primary_email(self):
        return self.student_email or self.personal_email

    @property
    def has_profile_details(self):
        return bool(
            self.full_name
            or self.course
            or self.phone_number
            or self.university
            or self.year_of_study
            or self.student_email
            or self.personal_email
        )

    def profile_completion_percent(self):
        checks = [
            bool(self.full_name),
            bool(self.course),
            bool(self.phone_number),
            bool(self.university),
            bool(self.year_of_study),
            bool(self.student_email or self.personal_email),
            self.interests.exists(),
        ]
        return round(100 * sum(checks) / len(checks))

    def calculate_gpa_summary(self):
        units = list(self.course_units.all())
        if not units:
            return {
                "gpa": None,
                "total_credits": 0.0,
                "unit_count": 0,
                "standing": "Add your courses to calculate your GPA",
                "semesters": [],
            }

        total_points = Decimal("0.0")
        total_credits = Decimal("0.0")
        semester_buckets = {}

        for unit in units:
            points = Decimal(str(CourseUnit.GRADE_POINTS.get(unit.grade, 0.0)))
            credits = Decimal(str(unit.credits))
            total_points += points * credits
            total_credits += credits

            bucket = semester_buckets.setdefault(
                unit.semester,
                {"semester": unit.semester, "points": Decimal("0.0"), "credits": Decimal("0.0"), "units": 0},
            )
            bucket["points"] += points * credits
            bucket["credits"] += credits
            bucket["units"] += 1

        gpa = round(float(total_points / total_credits), 2) if total_credits > 0 else 0.0

        if gpa >= 3.7:
            standing = "First Class Honours / Dean's List"
        elif gpa >= 3.3:
            standing = "Second Class Honours (Upper Division)"
        elif gpa >= 2.7:
            standing = "Second Class Honours (Lower Division)"
        elif gpa >= 2.0:
            standing = "Good Academic Standing (Pass)"
        else:
            standing = "Needs Academic Support"

        semesters = []
        for bucket in semester_buckets.values():
            sem_gpa = round(float(bucket["points"] / bucket["credits"]), 2) if bucket["credits"] > 0 else 0.0
            semesters.append(
                {
                    "semester": bucket["semester"],
                    "gpa": sem_gpa,
                    "credits": float(bucket["credits"]),
                    "units": bucket["units"],
                }
            )

        return {
            "gpa": gpa,
            "total_credits": float(total_credits),
            "unit_count": len(units),
            "standing": standing,
            "semesters": semesters,
        }

    def __str__(self):
        if self.full_name:
            return self.full_name
        return f"Student profile {self.pk}" if self.pk else "Student profile"


class CourseUnit(models.Model):
    GRADE_POINTS = {
        "A": 4.0,
        "A-": 3.7,
        "B+": 3.3,
        "B": 3.0,
        "B-": 2.7,
        "C+": 2.3,
        "C": 2.0,
        "C-": 1.7,
        "D+": 1.3,
        "D": 1.0,
        "F": 0.0,
    }

    GRADE_CHOICES = (
        ("A", "A (4.0)"),
        ("A-", "A- (3.7)"),
        ("B+", "B+ (3.3)"),
        ("B", "B (3.0)"),
        ("B-", "B- (2.7)"),
        ("C+", "C+ (2.3)"),
        ("C", "C (2.0)"),
        ("C-", "C- (1.7)"),
        ("D+", "D+ (1.3)"),
        ("D", "D (1.0)"),
        ("F", "F (0.0)"),
    )

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="course_units",
    )
    code = models.CharField(max_length=30, blank=True)
    name = models.CharField(max_length=180)
    semester = models.CharField(max_length=80, default="Year 1 · Semester 1")
    credits = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal("3.0"))
    grade = models.CharField(max_length=3, choices=GRADE_CHOICES, default="A")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("semester", "created_at")

    @property
    def grade_point(self):
        return self.GRADE_POINTS.get(self.grade, 0.0)

    def __str__(self):
        prefix = f"{self.code} - " if self.code else ""
        return f"{prefix}{self.name} ({self.grade})"


class ShortCourse(models.Model):
    title = models.CharField(max_length=200)
    provider = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    url = models.URLField()
    tags = models.ManyToManyField(Interest, blank=True, related_name="short_courses")

    class Meta:
        ordering = ("title",)

    def __str__(self):
        return f"{self.title} ({self.provider})"


class CvReview(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="cv_reviews")
    overall_score = models.PositiveSmallIntegerField()
    categories = models.JSONField(default=dict)
    suggestions = models.JSONField(default=list)
    matched_keywords = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.student} CV review ({self.overall_score}/100)"


class StudentCertification(models.Model):
    INTERESTED = "interested"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"

    STATUS_CHOICES = (
        (INTERESTED, "Interested"),
        (IN_PROGRESS, "In Progress"),
        (COMPLETED, "Completed"),
    )

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="student_certifications",
    )
    certification = models.ForeignKey(
        Certification,
        on_delete=models.CASCADE,
        related_name="student_records",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=INTERESTED,
    )
    progress_percent = models.PositiveSmallIntegerField(default=0)
    target_date = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("student", "certification")
        ordering = ("-updated_at",)

    def __str__(self):
        return f"{self.student} - {self.certification.name} ({self.get_status_display()})"


class StudentCustomCertification(models.Model):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    STATUS_CHOICES = (
        (PLANNED, "Planned"),
        (IN_PROGRESS, "In progress"),
        (COMPLETED, "Completed"),
    )

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="custom_certifications",
    )
    name = models.CharField(max_length=200)
    provider = models.CharField(max_length=150, blank=True)
    url = models.URLField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PLANNED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    date = models.DateTimeField()
    location = models.CharField(max_length=200)
    link = models.URLField(blank=True)
    interests = models.ManyToManyField(
        Interest,
        blank=True,
        related_name="events",
    )

    class Meta:
        ordering = ("date",)

    def __str__(self):
        return self.title


class Job(models.Model):
    FULL_TIME = "Full-time"
    PART_TIME = "Part-time"
    INTERNSHIP = "Internship"
    GRADUATE_PROGRAMME = "Graduate programme"

    JOB_TYPE_CHOICES = (
        (FULL_TIME, "Full-time"),
        (PART_TIME, "Part-time"),
        (INTERNSHIP, "Internship"),
        (GRADUATE_PROGRAMME, "Graduate programme"),
    )

    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    job_type = models.CharField(max_length=30, choices=JOB_TYPE_CHOICES)
    description = models.TextField(blank=True)
    required_skills = models.TextField(blank=True)
    deadline = models.DateField(null=True, blank=True)
    apply_link = models.URLField(blank=True)
    interests = models.ManyToManyField(
        Interest,
        blank=True,
        related_name="jobs",
    )
    preferred_certifications = models.ManyToManyField(
        Certification,
        blank=True,
        related_name="jobs",
    )

    def __str__(self):
        return f"{self.title} at {self.company}"


class Article(models.Model):
    ARTICLE = "Article"
    RESEARCH_PAPER = "Research paper"
    KIND_CHOICES = (
        (ARTICLE, "Article"),
        (RESEARCH_PAPER, "Research paper"),
    )

    title = models.CharField(max_length=250)
    summary = models.TextField()
    url = models.URLField()
    source = models.CharField(max_length=200)
    kind = models.CharField(max_length=30, choices=KIND_CHOICES)
    published = models.DateTimeField(null=True, blank=True)
    interests = models.ManyToManyField(
        Interest,
        blank=True,
        related_name="articles",
    )

    class Meta:
        ordering = ("-published", "-pk")

    def __str__(self):
        return self.title
