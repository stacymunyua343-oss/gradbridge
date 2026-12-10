import React, { useState } from "react";

export default function CVJobHelper({ jobs = [] }) {
  const [selectedJobId, setSelectedJobId] = useState("");
  const [appliedNote, setAppliedNote] = useState("");

  if (!jobs.length) return null;

  const handleApplyJob = (jobId) => {
    setSelectedJobId(jobId);
    const found = jobs.find((item) => String(item.id) === String(jobId));
    const textarea = document.getElementById("job-description");
    if (found && textarea) {
      textarea.value = `${found.title} at ${found.company} (${found.location})\n\n${found.description || ""}`;
      textarea.focus();
      setAppliedNote(`Loaded "${found.title}" into the job description box — ready to compare against your CV!`);
    }
  };

  return (
    <div className="panel panel-warm" style={{ marginTop: "0.75rem", marginBottom: "1rem", padding: "1rem 1.2rem" }}>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", alignItems: "center", justifyContent: "space-between" }}>
        <div>
          <strong style={{ color: "#0f4f32" }}>Quick-match with a curated GradBridge role</strong>
          <p className="field-help" style={{ margin: "0.15rem 0 0" }}>
            Pick one of your matched jobs to automatically fill the job description below.
          </p>
        </div>
        <select
          aria-label="Choose a matched job to compare with your CV"
          value={selectedJobId}
          onChange={(e) => handleApplyJob(e.target.value)}
          style={{ maxWidth: "340px" }}
        >
          <option value="">Choose a matched job...</option>
          {jobs.map((job) => (
            <option key={job.id} value={job.id}>
              {job.title} ({job.job_type})
            </option>
          ))}
        </select>
      </div>
      {appliedNote && (
        <p className="field-help" style={{ color: "#0f4f32", fontWeight: 700, marginTop: "0.55rem" }} role="status">
          ✓ {appliedNote}
        </p>
      )}
    </div>
  );
}
