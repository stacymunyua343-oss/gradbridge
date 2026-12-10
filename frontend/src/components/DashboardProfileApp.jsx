import React, { useEffect, useState } from "react";
import { apiRequest } from "../utils/api";

export default function DashboardProfileApp({ initialData }) {
  const [loading, setLoading] = useState(!initialData);
  const [saving, setSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [allInterests, setAllInterests] = useState(initialData?.all_interests || []);
  const [yearChoices, setYearChoices] = useState(initialData?.year_choices || []);
  const [completion, setCompletion] = useState(initialData?.student?.profile_completion || 0);

  const [form, setForm] = useState({
    full_name: initialData?.student?.full_name || "",
    course: initialData?.student?.course || "",
    year_of_study: initialData?.student?.year_of_study || "",
    student_email: initialData?.student?.student_email || "",
    personal_email: initialData?.student?.personal_email || "",
    interest_ids: initialData?.student?.interest_ids || [],
  });

  useEffect(() => {
    if (initialData) return;
    apiRequest("/api/student/profile/")
      .then((data) => {
        setAllInterests(data.all_interests || []);
        setYearChoices(data.year_choices || []);
        if (data.student) {
          setCompletion(data.student.profile_completion || 0);
          setForm({
            full_name: data.student.full_name || "",
            course: data.student.course || "",
            year_of_study: data.student.year_of_study || "",
            student_email: data.student.student_email || "",
            personal_email: data.student.personal_email || "",
            interest_ids: data.student.interest_ids || [],
          });
        }
      })
      .finally(() => setLoading(false));
  }, [initialData]);

  const toggleInterest = (id) => {
    setForm((prev) => {
      const exists = prev.interest_ids.includes(id);
      return {
        ...prev,
        interest_ids: exists
          ? prev.interest_ids.filter((item) => item !== id)
          : [...prev.interest_ids, id],
      };
    });
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setStatusMessage("");
    setFieldErrors({});

    try {
      const data = await apiRequest("/api/student/profile/", {
        method: "POST",
        body: JSON.stringify(form),
      });
      setCompletion(data.student?.profile_completion || 0);
      setStatusMessage(
        "Profile saved! Refreshing your personalized career feed and certification matches..."
      );
      window.setTimeout(() => {
        window.location.reload();
      }, 700);
    } catch (err) {
      setFieldErrors(err.details || {});
      setStatusMessage(err.message || "Could not save profile.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <p className="field-help">Loading your student profile...</p>;
  }

  return (
    <form onSubmit={handleSubmit} className="gb-react-profile" noValidate>
      <div style={{ marginBottom: "1rem" }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "0.35rem",
            fontSize: "0.9rem",
            fontWeight: 700,
          }}
        >
          <span>Profile completeness</span>
          <span>{completion}%</span>
        </div>
        <div className="progress-track" role="progressbar" aria-valuenow={completion} aria-valuemin={0} aria-valuemax={100}>
          <div className="progress-fill" style={{ width: `${completion}%` }} />
        </div>
      </div>

      {statusMessage && (
        <div
          className={`notice ${Object.keys(fieldErrors).length ? "notice-error" : "notice-success"}`}
          role="status"
        >
          {statusMessage}
        </div>
      )}

      <div className="form-grid">
        <div className="form-field">
          <label htmlFor="dash-full-name">Full Name</label>
          <input
            id="dash-full-name"
            type="text"
            placeholder="e.g. Amina Wanjiku"
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          />
        </div>

        <div className="form-field">
          <label htmlFor="dash-course">Course / Degree Programme</label>
          <input
            id="dash-course"
            type="text"
            placeholder="e.g. BSc Computer Science, BCom Finance"
            value={form.course}
            onChange={(e) => setForm({ ...form, course: e.target.value })}
          />
        </div>

        <div className="form-field">
          <label htmlFor="dash-year">Year of Study</label>
          <select
            id="dash-year"
            value={form.year_of_study}
            onChange={(e) => setForm({ ...form, year_of_study: e.target.value })}
          >
            <option value="">Select your year of study</option>
            {yearChoices.map((choice) => (
              <option key={choice.value} value={choice.value}>
                {choice.label}
              </option>
            ))}
          </select>
          {fieldErrors.year_of_study && (
            <p className="field-help" style={{ color: "#b42318" }}>{fieldErrors.year_of_study}</p>
          )}
        </div>

        <div className="form-field">
          <label htmlFor="dash-student-email">Student Email</label>
          <input
            id="dash-student-email"
            type="email"
            placeholder="e.g. name@students.university.ac.ke"
            value={form.student_email}
            onChange={(e) => setForm({ ...form, student_email: e.target.value })}
          />
          {fieldErrors.student_email && (
            <p className="field-help" style={{ color: "#b42318" }}>{fieldErrors.student_email}</p>
          )}
        </div>

        <div className="form-field full-width">
          <label htmlFor="dash-personal-email">Personal Email (optional if using student email)</label>
          <input
            id="dash-personal-email"
            type="email"
            placeholder="e.g. name@gmail.com"
            value={form.personal_email}
            onChange={(e) => setForm({ ...form, personal_email: e.target.value })}
          />
          {fieldErrors.personal_email && (
            <p className="field-help" style={{ color: "#b42318" }}>{fieldErrors.personal_email}</p>
          )}
        </div>
      </div>

      <div className="form-field" style={{ marginTop: "0.9rem" }}>
        <label>Career &amp; Certification Areas of Interest</label>
        <p className="field-help" style={{ marginBottom: "0.55rem" }}>
          Tap the areas you're excited about — these filter your Jobs, Events, Articles, and Certification recommendations automatically.
        </p>
        <div className="badge-row">
          {allInterests.map((interest) => {
            const active = form.interest_ids.includes(interest.id);
            return (
              <button
                key={interest.id}
                type="button"
                className={`chip ${active ? "active" : ""}`}
                onClick={() => toggleInterest(interest.id)}
                aria-pressed={active}
              >
                {active ? "✓ " : "+ "}
                {interest.name}
              </button>
            );
          })}
        </div>
      </div>

      <div className="form-actions">
        <button type="submit" className="button button-primary" disabled={saving}>
          {saving ? "Saving your details..." : "Save Student Details & Sync Feed"}
        </button>
        <a className="button button-secondary" href="/academic_tracker/">
          Go to Academic Tracker →
        </a>
      </div>
    </form>
  );
}
