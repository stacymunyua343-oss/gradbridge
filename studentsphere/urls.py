from django.urls import path

from . import api_views, views

urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.login, name="login"),
    path("logout/", views.logout, name="logout"),
    path("onboarding/", views.onboarding, name="onboarding"),
    path("profile/", views.profile, name="profile"),
    path("academic_tracker/", views.academictracker, name="academictracker"),
    path("CVreviewer/", views.CVreviewer, name="CVreviewer"),
    path("cv-templates/", views.cv_templates, name="cv-templates"),
    path("cv-templates/<slug:slug>/", views.cv_template_detail, name="cv-template-detail"),
    path("cv-templates/<slug:slug>/download/", views.cv_template_download, name="cv-template-download"),
    path("student-details/", views.student_details, name="student_details"),
    path("events/", views.events, name="events"),
    path("jobs/", views.jobsearch, name="jobs"),
    path("articles/", views.articles, name="articles"),
    path("interest/", views.interest, name="interest"),
    path("dashboard/", views.dashboard, name="dashboard"),
    # JSON APIs for React interactive modules
    path("api/student/profile/", api_views.api_student_profile, name="api_student_profile"),
    path("api/academic/", api_views.api_academic_state, name="api_academic_state"),
    path("api/academic/units/", api_views.api_academic_add_unit, name="api_academic_add_unit"),
    path(
        "api/academic/units/<int:unit_id>/",
        api_views.api_academic_delete_unit,
        name="api_academic_delete_unit",
    ),
    path(
        "api/academic/certifications/",
        api_views.api_academic_update_certification,
        name="api_academic_update_certification",
    ),
    path(
        "api/academic/interests/",
        api_views.api_academic_update_interests,
        name="api_academic_update_interests",
    ),
    path(
        "api/academic/target-gpa/",
        api_views.api_academic_target_gpa,
        name="api_academic_target_gpa",
    ),
]
