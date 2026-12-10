import React, { useState } from "react";

export default function OpportunitySearchBar({ targetSelector, typeOptions = [], placeholder = "Search opportunities..." }) {
  const [query, setQuery] = useState("");
  const [selectedType, setSelectedType] = useState("all");
  const [visibleCount, setVisibleCount] = useState(null);

  const applyFilter = (nextQuery, nextType) => {
    const cards = document.querySelectorAll(targetSelector);
    const normalized = nextQuery.trim().toLowerCase();
    let count = 0;

    cards.forEach((card) => {
      const text = (card.textContent || "").toLowerCase();
      const cardType = (card.getAttribute("data-item-type") || "").toLowerCase();
      const matchesQuery = !normalized || text.includes(normalized);
      const matchesType = nextType === "all" || cardType === nextType.toLowerCase();
      const show = matchesQuery && matchesType;
      card.style.display = show ? "" : "none";
      if (show) count += 1;
    });

    setVisibleCount(count);
  };

  return (
    <div className="explorer-toolbar" role="search">
      <input
        type="search"
        value={query}
        placeholder={placeholder}
        aria-label={placeholder}
        onChange={(e) => {
          const val = e.target.value;
          setQuery(val);
          applyFilter(val, selectedType);
        }}
      />
      {typeOptions.length > 0 && (
        <select
          aria-label="Filter by category"
          value={selectedType}
          onChange={(e) => {
            const val = e.target.value;
            setSelectedType(val);
            applyFilter(query, val);
          }}
        >
          <option value="all">All categories</option>
          {typeOptions.map((opt) => (
            <option key={opt} value={opt}>
              {opt}
            </option>
          ))}
        </select>
      )}
      {visibleCount !== null && (
        <span className="tag" aria-live="polite">
          Showing {visibleCount} {visibleCount === 1 ? "item" : "items"}
        </span>
      )}
    </div>
  );
}
