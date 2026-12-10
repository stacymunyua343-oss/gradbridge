import React from "react";
import { createRoot } from "react-dom/client";
import DashboardProfileApp from "./components/DashboardProfileApp";
import AcademicTrackerApp from "./components/AcademicTrackerApp";
import OpportunitySearchBar from "./components/OpportunitySearchBar";
import CVJobHelper from "./components/CVJobHelper";

function readJsonScript(id) {
  const el = document.getElementById(id);
  if (!el) return null;
  try {
    return JSON.parse(el.textContent || "null");
  } catch {
    return null;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const dashboardMount = document.getElementById("react-dashboard-profile");
  if (dashboardMount) {
    const initialData = readJsonScript("dashboard-profile-data");
    createRoot(dashboardMount).render(<DashboardProfileApp initialData={initialData} />);
  }

  const academicMount = document.getElementById("react-academic-tracker");
  if (academicMount) {
    const initialState = readJsonScript("academic-tracker-data");
    createRoot(academicMount).render(<AcademicTrackerApp initialState={initialState} />);
  }

  const cvJobHelperMount = document.getElementById("react-cv-job-helper");
  if (cvJobHelperMount) {
    const jobs = readJsonScript("cv-matched-jobs-data") || [];
    createRoot(cvJobHelperMount).render(<CVJobHelper jobs={jobs} />);
  }

  const searchBarMount = document.getElementById("react-opportunity-search");
  if (searchBarMount) {
    const targetSelector = searchBarMount.getAttribute("data-target-selector") || ".card";
    const placeholder = searchBarMount.getAttribute("data-placeholder") || "Search opportunities...";
    const rawTypes = searchBarMount.getAttribute("data-types") || "";
    const typeOptions = rawTypes ? rawTypes.split("|").filter(Boolean) : [];
    createRoot(searchBarMount).render(
      <OpportunitySearchBar
        targetSelector={targetSelector}
        placeholder={placeholder}
        typeOptions={typeOptions}
      />
    );
  }
});
