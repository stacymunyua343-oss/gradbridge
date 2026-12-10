import React, { useEffect, useMemo, useState } from "react";
import { apiRequest } from "../utils/api";

const STATUS_OPTIONS = [
  { value: "interested", label: "Interested" },
  { value: "in_progress", label: "In Progress" },
  { value: "completed", label: "Completed" },
];

export default function AcademicTrackerApp({ initialState }) {
  const [state, setState] = useState(initialState || null);
  const [loading, setLoading] = useState(!initialState);
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const [unitForm, setUnitForm] = useState({
    code: "",
    name: "",
    semester: "Year 2 · Semester 1",
    credits: "3.0",
    grade: "A",
  });

  const [targetGpaInput, setTargetGpaInput] = useState(
    String(initialState?.student?.target_gpa ?? 3.5)
  );
  const [nextSemCredits, setNextSemCredits] = useState("15");
  const [levelFilter, setLevelFilter] = useState("all");
  const [certSearch, setCertSearch] = useState("");

  useEffect(() => {
    if (initialState) return;
    apiRequest("/api/academic/")
      .then((data) => {
        setState(data);
        setTargetGpaInput(String(data.student?.target_gpa ?? 3.5));
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [initialState]);

  const showSuccess = (msg) => {
    setError("");
    setFeedback(msg);
    window.setTimeout(() => setFeedback(""), 3500);
  };

  const handleAddUnit = async (e) => {
    e.preventDefault();
    if (!unitForm.name.trim()) {
      setError("Please enter the unit or course title.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const res = await apiRequest("/api/academic/units/", {
        method: "POST",
        body: JSON.stringify(unitForm),
      });
      setState(res.state);
      setUnitForm((prev) => ({ ...prev, code: "", name: "" }));
      showSuccess("Course unit added and GPA updated!");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteUnit = async (unitId) => {
    setBusy(true);
    setError("");
    try {
      const res = await apiRequest(`/api/academic/units/${unitId}/`, {
        method: "DELETE",
      });
      setState(res.state);
      showSuccess("Course unit removed.");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleToggleInterest = async (interestId) => {
    const current = state.student.interest_ids || [];
    const nextIds = current.includes(interestId)
      ? current.filter((id) => id !== interestId)
      : [...current, interestId];
    setBusy(true);
    setError("");
    try {
      const res = await apiRequest("/api/academic/interests/", {
        method: "POST",
        body: JSON.stringify({ interest_ids: nextIds }),
      });
      setState(res.state);
      showSuccess("Certification interests updated across your tracker, CV reviewer & opportunities!");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleCertUpdate = async (certId, status, progressPercent) => {
    setBusy(true);
    setError("");
    try {
      const res = await apiRequest("/api/academic/certifications/", {
        method: "POST",
        body: JSON.stringify({
          certification_id: certId,
          status,
          progress_percent: progressPercent,
        }),
      });
      setState(res.state);
      showSuccess(
        status === "remove"
          ? "Removed certification from your roadmap."
          : "Certification roadmap updated — your CV Reviewer and job matches now reflect this!"
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSaveTargetGpa = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await apiRequest("/api/academic/target-gpa/", {
        method: "POST",
        body: JSON.stringify({ target_gpa: targetGpaInput }),
      });
      setState(res.state);
      showSuccess("Target GPA saved!");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const targetAdvice = useMemo(() => {
    const gpa = state?.student?.gpa_summary?.gpa;
    const credits = state?.student?.gpa_summary?.total_credits || 0;
    const target = parseFloat(targetGpaInput);
    const upcoming = parseFloat(nextSemCredits);
    if (!gpa || !credits || Number.isNaN(target) || Number.isNaN(upcoming) || upcoming <= 0) {
      return null;
    }
    const needed = (target * (credits + upcoming) - gpa * credits) / upcoming;
    if (needed <= 0) {
      return {
        tone: "success",
        text: `You're already comfortably ahead of your ${target.toFixed(2)} target GPA — keep up the great rhythm!`,
      };
    }
    if (needed > 4.0) {
      return {
        tone: "info",
        text: `Reaching ${target.toFixed(2)} in one ${upcoming}-credit semester would require ${needed.toFixed(2)}, so plan to build toward it steadily across your next 2 semesters.`,
      };
    }
    return {
      tone: "success",
      text: `Aim for an average of ${needed.toFixed(2)} across your next ${upcoming} credits to reach your ${target.toFixed(2)} GPA goal.`,
    };
  }, [state, targetGpaInput, nextSemCredits]);

  const filteredRecommendations = useMemo(() => {
    if (!state) return [];
    const q = certSearch.trim().toLowerCase();
    return (state.recommended_certifications || []).filter((cert) => {
      if (levelFilter !== "all" && cert.level !== levelFilter) return false;
      if (!q) return true;
      return (
        cert.name.toLowerCase().includes(q) ||
        cert.provider.toLowerCase().includes(q) ||
        cert.description.toLowerCase().includes(q) ||
        cert.interests.some((item) => item.toLowerCase().includes(q))
      );
    });
  }, [state, levelFilter, certSearch]);

  if (loading || !state) {
    return <div className="panel">Loading your Academic Tracker...</div>;
  }

  const { student, course_units, tracked_certifications, all_interests, grade_choices, opportunities_preview } = state;
  const gpaSummary = student.gpa_summary;

  return (
    <div className="academic-tracker-react">
      {feedback && <div className="notice notice-success" role="status">{feedback}</div>}
      {error && <div className="notice notice-error" role="alert">{error}</div>}

      {/* Top KPI Summary Cards */}
      <section className="grid-4" aria-label="Academic snapshot">
        <article className="stat-card">
          <p className="stat-label">Cumulative GPA</p>
          <p className="stat-value">
            {gpaSummary.gpa !== null ? `${gpaSummary.gpa.toFixed(2)} / 4.0` : "—"}
          </p>
          <p className="stat-sub">{gpaSummary.standing}</p>
        </article>
        <article className="stat-card">
          <p className="stat-label">Tracked Credits</p>
          <p className="stat-value">{gpaSummary.total_credits}</p>
          <p className="stat-sub">{gpaSummary.unit_count} course unit{gpaSummary.unit_count === 1 ? "" : "s"} logged</p>
        </article>
        <article className="stat-card">
          <p className="stat-label">Certifications Pursued</p>
          <p className="stat-value">{tracked_certifications.length}</p>
          <p className="stat-sub">
            {tracked_certifications.filter((c) => c.status === "completed").length} completed · synced with CV Reviewer
          </p>
        </article>
        <article className="stat-card">
          <p className="stat-label">Degree &amp; Year</p>
          <p className="stat-value" style={{ fontSize: "1.2rem", paddingTop: "0.25rem" }}>
            {student.course || "Not set yet"}
          </p>
          <p className="stat-sub">
            {student.year_of_study || <a href="/dashboard/">Add details on Dashboard</a>}
          </p>
        </article>
      </section>

      {/* GPA Tracker + Target Planner */}
      <section className="grid-2" style={{ marginTop: "1.25rem" }}>
        <div className="panel" style={{ margin: 0 }}>
          <div className="panel-heading">
            <h2>1. GPA &amp; Course Unit Tracker</h2>
            <p>Log your completed or current university units to calculate your live cumulative and semester GPA.</p>
          </div>

          <form onSubmit={handleAddUnit}>
            <div className="form-grid">
              <div className="form-field">
                <label htmlFor="unit-code">Unit Code</label>
                <input
                  id="unit-code"
                  type="text"
                  placeholder="e.g. CSC 301"
                  value={unitForm.code}
                  onChange={(e) => setUnitForm({ ...unitForm, code: e.target.value })}
                />
              </div>
              <div className="form-field">
                <label htmlFor="unit-semester">Semester</label>
                <input
                  id="unit-semester"
                  type="text"
                  placeholder="e.g. Year 2 · Semester 1"
                  value={unitForm.semester}
                  onChange={(e) => setUnitForm({ ...unitForm, semester: e.target.value })}
                />
              </div>
              <div className="form-field full-width">
                <label htmlFor="unit-name">Course / Unit Name *</label>
                <input
                  id="unit-name"
                  type="text"
                  required
                  placeholder="e.g. Data Structures & Algorithms"
                  value={unitForm.name}
                  onChange={(e) => setUnitForm({ ...unitForm, name: e.target.value })}
                />
              </div>
              <div className="form-field">
                <label htmlFor="unit-credits">Credit Hours</label>
                <input
                  id="unit-credits"
                  type="number"
                  step="0.5"
                  min="0.5"
                  max="12"
                  value={unitForm.credits}
                  onChange={(e) => setUnitForm({ ...unitForm, credits: e.target.value })}
                />
              </div>
              <div className="form-field">
                <label htmlFor="unit-grade">Grade</label>
                <select
                  id="unit-grade"
                  value={unitForm.grade}
                  onChange={(e) => setUnitForm({ ...unitForm, grade: e.target.value })}
                >
                  {grade_choices.map((choice) => (
                    <option key={choice.value} value={choice.value}>
                      {choice.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="form-actions">
              <button type="submit" className="button button-primary" disabled={busy}>
                + Add Unit to GPA
              </button>
            </div>
          </form>
        </div>

        <div className="panel panel-warm" style={{ margin: 0 }}>
          <div className="panel-heading">
            <h2>Semester Trend &amp; Target GPA Planner</h2>
            <p>See how each semester contributes and plan your goal for next term.</p>
          </div>

          {gpaSummary.semesters.length > 0 ? (
            <div className="semester-bars">
              {gpaSummary.semesters.map((sem) => (
                <div key={sem.semester} className="semester-bar-row">
                  <strong>{sem.semester}</strong>
                  <div className="progress-track">
                    <div
                      className="progress-fill"
                      style={{ width: `${Math.min(100, (sem.gpa / 4.0) * 100)}%` }}
                    />
                  </div>
                  <span style={{ fontWeight: 700, textAlign: "right" }}>{sem.gpa.toFixed(2)}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="empty-state">Add your first unit on the left to visualize your semester GPA trend.</p>
          )}

          <form onSubmit={handleSaveTargetGpa} style={{ marginTop: "1.25rem", paddingTop: "1rem", borderTop: "1px solid #d6e8dc" }}>
            <div className="form-grid">
              <div className="form-field">
                <label htmlFor="target-gpa">Target GPA (1.0 – 4.0)</label>
                <input
                  id="target-gpa"
                  type="number"
                  step="0.05"
                  min="1.0"
                  max="4.0"
                  value={targetGpaInput}
                  onChange={(e) => setTargetGpaInput(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label htmlFor="next-credits">Next Semester Credits</label>
                <input
                  id="next-credits"
                  type="number"
                  step="1"
                  min="1"
                  max="30"
                  value={nextSemCredits}
                  onChange={(e) => setNextSemCredits(e.target.value)}
                />
              </div>
            </div>
            <button type="submit" className="button button-secondary button-sm" disabled={busy}>
              Save Target GPA
            </button>
          </form>

          {targetAdvice && (
            <div className={`notice ${targetAdvice.tone === "success" ? "notice-success" : "notice-info"}`} style={{ marginTop: "0.9rem", marginBottom: 0 }}>
              {targetAdvice.text}
            </div>
          )}
        </div>
      </section>

      {/* Logged Course Units Table */}
      {course_units.length > 0 && (
        <section className="panel" aria-label="Logged course units">
          <div className="panel-heading">
            <h2>Your Logged Course Units</h2>
          </div>
          <div className="unit-table-wrap">
            <table className="unit-table">
              <thead>
                <tr>
                  <th>Semester</th>
                  <th>Code</th>
                  <th>Unit Name</th>
                  <th>Credits</th>
                  <th>Grade</th>
                  <th>Points</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {course_units.map((unit) => (
                  <tr key={unit.id}>
                    <td>{unit.semester}</td>
                    <td>{unit.code || "—"}</td>
                    <td><strong>{unit.name}</strong></td>
                    <td>{unit.credits}</td>
                    <td><span className="tag">{unit.grade}</span></td>
                    <td>{unit.grade_point.toFixed(1)}</td>
                    <td style={{ textAlign: "right" }}>
                      <button
                        type="button"
                        className="button button-danger-ghost"
                        onClick={() => handleDeleteUnit(unit.id)}
                        disabled={busy}
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Certification Interest Selector & Recommendations */}
      <section className="panel panel-accent" aria-label="Certification interests and recommendations">
        <div className="panel-heading">
          <h2>2. Professional Certification Interests &amp; Recommendations</h2>
          <p>
            Select the career areas you want to build credentials in. Recommendations adapt to your
            interests, degree ({student.course || "set on Dashboard"}), year of study, and GPA.
          </p>
        </div>

        <div className="badge-row" role="group" aria-label="Certification interest areas">
          {all_interests.map((interest) => {
            const active = (student.interest_ids || []).includes(interest.id);
            return (
              <button
                key={interest.id}
                type="button"
                className={`chip ${active ? "active" : ""}`}
                onClick={() => handleToggleInterest(interest.id)}
                disabled={busy}
                aria-pressed={active}
              >
                {active ? "✓ " : "+ "}
                {interest.name}
              </button>
            );
          })}
        </div>

        {/* My Tracked Certifications */}
        {tracked_certifications.length > 0 && (
          <div style={{ marginTop: "1.35rem" }}>
            <h3 style={{ margin: "0 0 0.7rem", color: "#241345" }}>
              Your Certification Roadmap (Linked to CV Reviewer &amp; Job Matching)
            </h3>
            <div className="grid-2">
              {tracked_certifications.map((item) => (
                <article key={item.id} className="cert-card">
                  <div>
                    <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", alignItems: "center" }}>
                      <span className="tag tag-match">{item.status_label}</span>
                      <span className="cert-meta" style={{ margin: 0 }}>{item.provider}</span>
                    </div>
                    <h3>{item.name}</h3>
                    <div className="progress-track" style={{ margin: "0.6rem 0" }}>
                      <div className="progress-fill" style={{ width: `${item.progress_percent}%` }} />
                    </div>
                    <p className="cert-meta">Progress: <strong>{item.progress_percent}%</strong></p>
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem", alignItems: "center", marginTop: "0.5rem" }}>
                    <select
                      aria-label={`Status for ${item.name}`}
                      value={item.status}
                      onChange={(e) => handleCertUpdate(item.certification_id, e.target.value, e.target.value === "completed" ? 100 : item.progress_percent)}
                      style={{ width: "auto", padding: "0.35rem 0.6rem", fontSize: "0.85rem" }}
                    >
                      {STATUS_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </select>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      step="10"
                      aria-label={`Progress for ${item.name}`}
                      value={item.progress_percent}
                      onChange={(e) => handleCertUpdate(item.certification_id, Number(e.target.value) === 100 ? "completed" : "in_progress", Number(e.target.value))}
                      style={{ width: "110px" }}
                    />
                    <button
                      type="button"
                      className="button button-danger-ghost"
                      onClick={() => handleCertUpdate(item.certification_id, "remove", 0)}
                    >
                      Remove
                    </button>
                  </div>
                </article>
              ))}
            </div>
          </div>
        )}

        {/* Filter Bar for Recommended Certifications */}
        <div className="explorer-toolbar" style={{ marginTop: "1.4rem" }}>
          <input
            type="search"
            placeholder="Search recommended certifications (e.g. AWS, CPA, Figma, Power BI)..."
            value={certSearch}
            onChange={(e) => setCertSearch(e.target.value)}
            aria-label="Search certifications"
          />
          <select
            value={levelFilter}
            onChange={(e) => setLevelFilter(e.target.value)}
            aria-label="Filter by level"
          >
            <option value="all">All experience levels</option>
            <option value="Beginner">Beginner / Foundational</option>
            <option value="Intermediate">Intermediate / Associate</option>
            <option value="Advanced">Advanced / Professional</option>
          </select>
        </div>

        <div className="grid-3">
          {filteredRecommendations.map((cert) => (
            <article key={cert.id} className="cert-card">
              <div>
                <div className="badge-row" style={{ marginTop: 0 }}>
                  <span className="tag">{cert.level}</span>
                  {cert.interests.map((name) => (
                    <span key={name} className="tag tag-amber">{name}</span>
                  ))}
                </div>
                <h3>{cert.name}</h3>
                <p className="cert-meta">
                  {cert.provider} · {cert.duration} · {cert.cost_estimate}
                </p>
                <p style={{ fontSize: "0.91rem", margin: "0.45rem 0 0.7rem" }}>{cert.description}</p>
                <div className="badge-row">
                  {cert.reasons.map((reason) => (
                    <span key={reason} className="tag tag-match">{reason}</span>
                  ))}
                </div>
              </div>

              <div className="form-actions" style={{ marginTop: "0.85rem" }}>
                {cert.tracked_status ? (
                  <span className="tag tag-match">
                    ✓ In your roadmap ({cert.tracked_status.replace("_", " ")})
                  </span>
                ) : (
                  <button
                    type="button"
                    className="button button-emerald button-sm"
                    onClick={() => handleCertUpdate(cert.id, "in_progress", 20)}
                    disabled={busy}
                  >
                    + Start Pursuing
                  </button>
                )}
                {cert.url && (
                  <a
                    className="button button-secondary button-sm"
                    href={cert.url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Learn More
                  </a>
                )}
              </div>
            </article>
          ))}
        </div>
      </section>

      {/* Connected Career Bridge Preview */}
      <section className="panel" aria-label="Connected career bridge">
        <div className="panel-heading">
          <h2>3. How Your Academic Tracker Unlocks Opportunities</h2>
          <p>
            Your GPA, degree, and pursued certifications automatically connect to the CV Reviewer and filter Jobs, Events, and Articles for you.
          </p>
        </div>

        <div className="grid-3">
          <div>
            <h3 style={{ marginTop: 0 }}>Matched Jobs</h3>
            {opportunities_preview.jobs.length > 0 ? (
              opportunities_preview.jobs.map((job) => (
                <div key={job.id} className="stat-card" style={{ marginBottom: "0.75rem" }}>
                  <strong>{job.title}</strong>
                  <p className="stat-sub">{job.company} · {job.job_type}</p>
                  <div className="badge-row">
                    {job.reasons.map((r) => (
                      <span key={r} className="tag tag-match">{r}</span>
                    ))}
                  </div>
                  <a href={`/CVreviewer/?job=${job.id}`} style={{ fontSize: "0.85rem", fontWeight: 700 }}>
                    Tailor my CV for this role →
                  </a>
                </div>
              ))
            ) : (
              <p className="field-help">Select an interest area above to unlock matched roles.</p>
            )}
            <a className="button button-secondary button-sm" href="/jobs/">Browse All Matched Jobs</a>
          </div>

          <div>
            <h3 style={{ marginTop: 0 }}>Relevant Events</h3>
            {opportunities_preview.events.map((ev) => (
              <div key={ev.id} className="stat-card" style={{ marginBottom: "0.75rem" }}>
                <strong>{ev.title}</strong>
                <p className="stat-sub">{ev.date} · {ev.location}</p>
              </div>
            ))}
            <a className="button button-secondary button-sm" href="/events/">View All Events</a>
          </div>

          <div>
            <h3 style={{ marginTop: 0 }}>Recommended Reading &amp; CV Check</h3>
            {opportunities_preview.articles.map((art) => (
              <div key={art.id} className="stat-card" style={{ marginBottom: "0.75rem" }}>
                <a href={art.url} target="_blank" rel="noopener noreferrer"><strong>{art.title}</strong></a>
                <p className="stat-sub">{art.kind} · {art.source}</p>
              </div>
            ))}
            <a className="button button-primary button-sm" href="/CVreviewer/">
              Review My CV with These Certs →
            </a>
          </div>
        </div>
      </section>
    </div>
  );
}
