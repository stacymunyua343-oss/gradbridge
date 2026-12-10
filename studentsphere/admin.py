from django.contrib import admin

from .models import (
    Article,
    Certification,
    CourseUnit,
    Event,
    Interest,
    Job,
    Student,
    StudentCertification,
)


@admin.register(Interest)
class InterestAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ("name", "provider", "level", "duration", "cost_estimate")
    list_filter = ("level", "provider")
    search_fields = ("name", "provider", "keywords")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("interests",)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "__str__",
        "course",
        "year_of_study",
        "student_email",
        "personal_email",
        "last_cv_score",
    )
    search_fields = ("full_name", "course", "student_email", "personal_email")
    filter_horizontal = ("interests", "cv_detected_interests")


@admin.register(CourseUnit)
class CourseUnitAdmin(admin.ModelAdmin):
    list_display = ("student", "code", "name", "semester", "credits", "grade")
    list_filter = ("grade", "semester")


@admin.register(StudentCertification)
class StudentCertificationAdmin(admin.ModelAdmin):
    list_display = ("student", "certification", "status", "progress_percent", "updated_at")
    list_filter = ("status",)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "date", "location")
    list_filter = ("date",)
    filter_horizontal = ("interests",)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "job_type", "location", "deadline")
    list_filter = ("job_type", "location")
    filter_horizontal = ("interests", "preferred_certifications")


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "source", "published")
    list_filter = ("kind", "source")
    filter_horizontal = ("interests",)
