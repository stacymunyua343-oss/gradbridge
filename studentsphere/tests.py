import io
from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from docx import Document
from pypdf import PdfWriter

from .ats import analyze, extract_text
from .cv_templates import get_cv_templates
from .models import Article, Event, Interest, Job, Student


class ATSAnalysisTests(TestCase):
    def test_detects_email_and_phone(self):
        result = analyze(
            "Jordan Example\njordan@example.com\n+1 (212) 555-0198\n"
            "Toronto, Canada\nlinkedin.com/in/jordan-example"
        )

        self.assertEqual(result["categories"]["contact_details"]["score"], 100)
        self.assertFalse(any("email address" in issue["message"] for issue in result["issues"]))
        self.assertFalse(any("phone number" in issue["message"] for issue in result["issues"]))

    def test_detects_standard_sections(self):
        result = analyze(
            "Summary\nGraduate student.\nExperience\nEducation\nSkills"
        )

        self.assertEqual(result["categories"]["section_structure"]["score"], 100)

    def test_matches_keywords_and_multi_word_phrases(self):
        result = analyze(
            "Skills\nPython and project management",
            "Python project management and data analysis",
        )

        self.assertIn("project management", result["keywords"]["matched"])
        self.assertIn("data analysis", result["keywords"]["missing"])
        self.assertGreater(result["keywords"]["match_percentage"], 0)

    def test_detects_image_only_pdf(self):
        pdf_writer = PdfWriter()
        pdf_writer.add_blank_page(width=200, height=200)
        pdf_stream = io.BytesIO()
        pdf_writer.write(pdf_stream)
        uploaded_file = SimpleUploadedFile(
            "scanned.pdf",
            pdf_stream.getvalue(),
            content_type="application/pdf",
        )

        extracted = extract_text(uploaded_file)
        result = analyze(extracted, file_meta=uploaded_file.ats_file_meta)

        self.assertTrue(uploaded_file.ats_file_meta["scanned"])
        self.assertTrue(any(issue["severity"] == "critical" for issue in result["issues"]))

    def test_rejects_bad_file_type(self):
        uploaded_file = SimpleUploadedFile(
            "resume.txt",
            b"plain text",
            content_type="text/plain",
        )

        with self.assertRaisesRegex(ValueError, "PDF or DOCX"):
            extract_text(uploaded_file)


class CVTemplateViewTests(TestCase):
    def test_gallery_detail_and_download_pages_return_success(self):
        self.assertEqual(self.client.get(reverse("cv-templates")).status_code, 200)

        for template in get_cv_templates():
            detail = self.client.get(
                reverse("cv-template-detail", kwargs={"slug": template["slug"]})
            )
            download = self.client.get(
                reverse("cv-template-download", kwargs={"slug": template["slug"]})
            )

            self.assertEqual(detail.status_code, 200)
            self.assertEqual(download.status_code, 200)
            self.assertEqual(
                download["Content-Type"],
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
            self.assertTrue(download.content.startswith(b"PK"))
            generated_document = Document(io.BytesIO(download.content))
            self.assertEqual(len(generated_document.tables), 0)
            self.assertEqual(len(generated_document.inline_shapes), 0)
            self.assertEqual(generated_document.styles["Normal"].font.name, "Arial")
            document_text = "\n".join(
                paragraph.text for paragraph in generated_document.paragraphs
            )
            self.assertIn("you@example.com", document_text)
            self.assertIn("City, Country", document_text)

    def test_reviewer_post_renders_report_and_preserves_job_description(self):
        reviewer_page = self.client.get(reverse("CVreviewer"))
        self.assertEqual(reviewer_page.status_code, 200)

        document = Document()
        document.add_paragraph("Jordan Example")
        document.add_paragraph("jordan@example.com | +1 212 555 0198")
        document.add_paragraph("Toronto, Canada")
        document.add_paragraph("Summary")
        document.add_paragraph("Recent university graduate.")
        document.add_paragraph("Experience")
        document.add_paragraph("Education")
        document.add_paragraph("Skills")
        file_stream = io.BytesIO()
        document.save(file_stream)
        uploaded_file = SimpleUploadedFile(
            "resume.docx",
            file_stream.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        job_description = "Python and project management"

        response = self.client.post(
            reverse("CVreviewer"),
            {"cv_file": uploaded_file, "job_description": job_description},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ATS compatibility estimate")
        self.assertContains(response, job_description)


class InterestPersonalizationTests(TestCase):
    def setUp(self):
        self.coding = Interest.objects.create(name="Coding", slug="coding")
        self.design = Interest.objects.create(name="Design", slug="design")
        self.student = Student.objects.create()
        future_date = timezone.now() + timedelta(days=5)

        self.coding_event = Event.objects.create(
            title="Coding event",
            description="A coding workshop for graduates.",
            date=future_date,
            location="Nairobi, Kenya",
        )
        self.coding_event.interests.add(self.coding)
        self.design_event = Event.objects.create(
            title="Design event",
            description="A design workshop for graduates.",
            date=future_date,
            location="Nairobi, Kenya",
        )
        self.design_event.interests.add(self.design)

        self.coding_job = Job.objects.create(
            title="Coding graduate role",
            company="Example Kenya",
            location="Nairobi, Kenya",
            job_type=Job.GRADUATE_PROGRAMME,
        )
        self.coding_job.interests.add(self.coding)
        self.design_job = Job.objects.create(
            title="Design graduate role",
            company="Example Kenya",
            location="Nairobi, Kenya",
            job_type=Job.INTERNSHIP,
        )
        self.design_job.interests.add(self.design)

        self.coding_article = Article.objects.create(
            title="Coding career guide",
            summary="A guide for coding graduates.",
            url="https://example.com/coding",
            source="Example Source",
            kind=Article.ARTICLE,
            published=future_date,
        )
        self.coding_article.interests.add(self.coding)
        self.design_article = Article.objects.create(
            title="Design career guide",
            summary="A guide for design graduates.",
            url="https://example.com/design",
            source="Example Source",
            kind=Article.ARTICLE,
            published=future_date,
        )
        self.design_article.interests.add(self.design)

    def save_student_in_session(self):
        session = self.client.session
        session["student_id"] = self.student.pk
        session.save()

    def test_saved_coding_interest_filters_all_content_types(self):
        self.student.interests.add(self.coding)
        self.save_student_in_session()

        page_data = (
            ("events", "events", "Coding event"),
            ("jobs", "jobs", "Coding graduate role"),
            ("articles", "articles", "Coding career guide"),
        )
        for route_name, context_key, expected_title in page_data:
            response = self.client.get(reverse(route_name))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Showing results for your interests:")
            self.assertEqual(
                [item.title for item in response.context[context_key]],
                [expected_title],
            )
            if route_name == "events":
                self.assertContains(response, 'class="chip active"')

    def test_design_query_override_beats_saved_coding_interest(self):
        self.student.interests.add(self.coding)
        self.save_student_in_session()

        page_data = (
            ("events", "events", "Design event"),
            ("jobs", "jobs", "Design graduate role"),
            ("articles", "articles", "Design career guide"),
        )
        for route_name, context_key, expected_title in page_data:
            response = self.client.get(
                reverse(route_name),
                {"interest": "design"},
            )
            self.assertEqual(response.context["active"], "design")
            self.assertEqual(
                [item.title for item in response.context[context_key]],
                [expected_title],
            )

    def test_all_query_override_shows_everything(self):
        self.student.interests.add(self.coding)
        self.save_student_in_session()

        for route_name, context_key in (
            ("events", "events"),
            ("jobs", "jobs"),
            ("articles", "articles"),
        ):
            response = self.client.get(reverse(route_name), {"interest": "all"})
            self.assertEqual(response.context["active"], "all")
            self.assertEqual(len(response.context[context_key]), 2)

    def test_items_with_two_saved_interests_are_not_duplicated(self):
        self.student.interests.add(self.coding, self.design)
        self.save_student_in_session()

        shared_event = Event.objects.create(
            title="Shared event",
            description="Relevant to both interests.",
            date=timezone.now() + timedelta(days=8),
            location="Nairobi, Kenya",
        )
        shared_event.interests.add(self.coding, self.design)
        shared_job = Job.objects.create(
            title="Shared job",
            company="Example Kenya",
            location="Nairobi, Kenya",
            job_type=Job.FULL_TIME,
        )
        shared_job.interests.add(self.coding, self.design)
        shared_article = Article.objects.create(
            title="Shared article",
            summary="Relevant to both interests.",
            url="https://example.com/shared",
            source="Example Source",
            kind=Article.RESEARCH_PAPER,
        )
        shared_article.interests.add(self.coding, self.design)

        expected_titles = {
            "events": {"Coding event", "Design event", "Shared event"},
            "jobs": {"Coding graduate role", "Design graduate role", "Shared job"},
            "articles": {
                "Coding career guide",
                "Design career guide",
                "Shared article",
            },
        }
        for route_name, context_key in (
            ("events", "events"),
            ("jobs", "jobs"),
            ("articles", "articles"),
        ):
            response = self.client.get(reverse(route_name))
            titles = [item.title for item in response.context[context_key]]
            self.assertEqual(len(titles), len(set(titles)))
            self.assertEqual(set(titles), expected_titles[context_key])

    def test_student_details_saves_interests_and_session(self):
        response = self.client.post(
            reverse("student_details"),
            {"interests": [self.coding.pk]},
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(
            list(Student.objects.get(pk=self.client.session["student_id"]).interests.all()),
            [self.coding],
        )

    def test_dashboard_prompts_without_student_session(self):
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose your interests")
        self.assertContains(response, reverse("student_details"))

    def test_personalization_and_existing_feature_pages_return_http_200(self):
        page_names = (
            "home",
            "academictracker",
            "student_details",
            "events",
            "jobs",
            "articles",
            "dashboard",
            "CVreviewer",
            "cv-templates",
        )
        for page_name in page_names:
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name))
                self.assertEqual(response.status_code, 200)
                if page_name == "home":
                    self.assertContains(
                        response,
                        '<a href="https://www.facebook.com/Gradbridge" target="_blank" rel="noopener noreferrer">@Gradbridge</a>',
                    )

    def test_seed_data_command_is_idempotent(self):
        baseline_counts = (
            Event.objects.count(),
            Job.objects.count(),
            Article.objects.count(),
        )
        call_command("seed_data", stdout=StringIO())
        first_counts = (
            Interest.objects.count(),
            Event.objects.count(),
            Job.objects.count(),
            Article.objects.count(),
        )

        call_command("seed_data", stdout=StringIO())
        second_counts = (
            Interest.objects.count(),
            Event.objects.count(),
            Job.objects.count(),
            Article.objects.count(),
        )

        self.assertEqual(
            first_counts,
            (12, baseline_counts[0] + 36, baseline_counts[1] + 36, baseline_counts[2] + 36),
        )
        self.assertEqual(second_counts, first_counts)


class GradBridgeConnectedPlatformTests(TestCase):
    def setUp(self):
        call_command("seed_data", stdout=StringIO())
        self.coding = Interest.objects.get(slug="coding")
        self.finance = Interest.objects.get(slug="finance")

    def test_student_profile_api_saves_all_details_and_syncs_dashboard(self):
        response = self.client.post(
            reverse("api_student_profile"),
            data={
                "full_name": "Stacy Wanjiku",
                "course": "BSc Computer Science",
                "year_of_study": Student.YEAR_3,
                "student_email": "stacy@students.uonbi.ac.ke",
                "personal_email": "stacy@example.com",
                "interest_ids": [self.coding.pk],
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["student"]["full_name"], "Stacy Wanjiku")
        self.assertEqual(payload["student"]["course"], "BSc Computer Science")
        self.assertGreaterEqual(payload["student"]["profile_completion"], 70)

        dashboard_response = self.client.get(reverse("dashboard"))
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertContains(dashboard_response, "Stacy Wanjiku")
        self.assertContains(dashboard_response, "BSc Computer Science")

    def test_academic_tracker_gpa_and_certification_workflow(self):
        unit_resp = self.client.post(
            reverse("api_academic_add_unit"),
            data={
                "code": "CSC 301",
                "name": "Algorithms",
                "semester": "Year 3 · Semester 1",
                "credits": "3.0",
                "grade": "A",
            },
            content_type="application/json",
        )
        self.assertEqual(unit_resp.status_code, 200)
        state = unit_resp.json()["state"]
        self.assertEqual(state["student"]["gpa_summary"]["gpa"], 4.0)
        self.assertEqual(state["student"]["gpa_summary"]["unit_count"], 1)

        unit_resp_2 = self.client.post(
            reverse("api_academic_add_unit"),
            data={
                "code": "CSC 302",
                "name": "Databases",
                "semester": "Year 3 · Semester 1",
                "credits": "3.0",
                "grade": "B",
            },
            content_type="application/json",
        )
        self.assertEqual(unit_resp_2.json()["state"]["student"]["gpa_summary"]["gpa"], 3.5)

        cert = self.coding.certifications.first()
        cert_resp = self.client.post(
            reverse("api_academic_update_certification"),
            data={
                "certification_id": cert.pk,
                "status": "in_progress",
                "progress_percent": 60,
            },
            content_type="application/json",
        )
        self.assertEqual(cert_resp.status_code, 200)
        cert_state = cert_resp.json()["state"]
        self.assertEqual(len(cert_state["tracked_certifications"]), 1)
        self.assertEqual(cert_state["tracked_certifications"][0]["progress_percent"], 60)

        # Pursued coding certification automatically filters jobs/events/articles even without explicit saved interests
        jobs_resp = self.client.get(reverse("jobs"))
        self.assertEqual(jobs_resp.status_code, 200)
        self.assertTrue(len(jobs_resp.context["jobs"]) > 0)
        for job in jobs_resp.context["jobs"]:
            self.assertIn(self.coding, job.interests.all())

    def test_cv_reviewer_warm_coaching_links_tracked_certifications_and_jobs(self):
        student = Student.objects.create(
            full_name="Brian Otieno",
            course="BSc Computer Science",
            year_of_study=Student.YEAR_4,
        )
        student.interests.add(self.coding)
        cert = self.coding.certifications.first()
        student.student_certifications.create(
            certification=cert,
            status="in_progress",
            progress_percent=70,
        )
        session = self.client.session
        session["student_id"] = student.pk
        session.save()

        document = Document()
        document.add_paragraph("Brian Otieno")
        document.add_paragraph("brian@example.com | +254 712 345 678")
        document.add_paragraph("Nairobi, Kenya | linkedin.com/in/brian-otieno")
        document.add_paragraph("Summary")
        document.add_paragraph("Final-year BSc Computer Science student building Python and Django web apps.")
        document.add_paragraph("Experience")
        document.add_paragraph("- Built a React and Django portal serving 500 students.")
        document.add_paragraph("Education")
        document.add_paragraph("BSc Computer Science")
        document.add_paragraph("Skills")
        document.add_paragraph("Python, Django, React, JavaScript, SQL")
        stream = io.BytesIO()
        document.save(stream)

        uploaded = SimpleUploadedFile(
            "brian_cv.docx",
            stream.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        response = self.client.post(reverse("CVreviewer"), {"cv_file": uploaded})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ATS compatibility estimate")
        self.assertContains(response, "Brian")
        # Gently reminds the student about their tracked certification not yet listed on CV
        self.assertContains(response, cert.name)
        # Shows matched jobs, events, and articles directly inside CV Reviewer
        self.assertTrue(len(response.context["matched_jobs"]) > 0)
        self.assertTrue(len(response.context["matched_events"]) > 0)
        self.assertTrue(len(response.context["matched_articles"]) > 0)

    def test_interest_explorer_and_job_prefill_in_cv_reviewer(self):
        interest_resp = self.client.get(reverse("interest"))
        self.assertEqual(interest_resp.status_code, 200)
        self.assertContains(interest_resp, "Your interests")

        job = Job.objects.first()
        cv_resp = self.client.get(reverse("CVreviewer"), {"job": job.pk})
        self.assertEqual(cv_resp.status_code, 200)
        self.assertContains(cv_resp, job.title)

