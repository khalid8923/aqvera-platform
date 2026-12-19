"use client";

import { useState, useCallback, useEffect } from "react";
import { cn } from "@/lib/cn";
import { SearchIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Field } from "@/components/Field";
import { inputClasses } from "@/components/Field";

interface EduCourseFiltersProps {
  search: string;
  domain: string;
  onSearchChange: (value: string) => void;
  onDomainChange: (value: string) => void;
  onReset: () => void;
  domains: Array<{ id: string; label: string }>;
  className?: string;
}

export function EduCourseFilters({
  search,
  domain,
  onSearchChange,
  onDomainChange,
  onReset,
  domains,
  className,
}: EduCourseFiltersProps) {
  const [showFilters, setShowFilters] = useState(false);
  const filtersActive = search.trim().length > 0 || domain !== "all";

  const handleKeyDown = useCallback(
    (event: React.KeyboardEvent) => {
      if (event.key === "Enter") {
        event.preventDefault();
      }
    },
    [],
  );

  return (
    <div
      className={cn(
        "mb-6 flex flex-col gap-3 rounded-xl border border-border bg-surface p-4 lg:flex-row lg:items-end",
        className,
      )}
    >
      <Field id="course-search" label="Search courses" className="flex-1">
        {(props) => (
          <div className="relative">
            <SearchIcon
              size={17}
              className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
            />
            <input
              {...props}
              type="search"
              value={search}
              onChange={(event) => onSearchChange(event.target.value)}
              onKeyDown={handleKeyDown}
              className={`${inputClasses} pl-9`}
              placeholder="Search by title, code, or description"
            />
          </div>
        )}
      </Field>

      <div className="flex flex-wrap items-start gap-1.5 sm:flex-row sm:items-center sm:justify-between lg:flex-1 lg:min-w-0">
        <span className="text-sm font-semibold text-ink">Academic section</span>
        <div className="flex flex-wrap gap-1.5 mt-1.5 sm:mt-0" role="tablist" aria-label="Filter by academic section">
          <Button
            variant={domain === "all" ? "primary" : "secondary"}
            size="sm"
            onClick={() => onDomainChange("all")}
            role="tab"
            aria-selected={domain === "all"}
          >
            All sections
          </Button>
          {domains.map((section) => (
            <Button
              key={section.id}
              variant={domain === section.id ? "primary" : "secondary"}
              size="sm"
              onClick={() => onDomainChange(section.id)}
              role="tab"
              aria-selected={domain === section.id}
            >
              {section.label}
            </Button>
          ))}
        </div>
      </div>

      <div className="flex items-center gap-2 mt-3 sm:mt-0 lg:flex-1 lg:min-w-0">
        <Button
          type="button"
          variant={filtersActive ? "primary" : "secondary"}
          onClick={onReset}
          size="sm"
        >
          {filtersActive ? "Clear filters" : "Show filters"}
        </Button>
      </div>
    </div>
  );
}
