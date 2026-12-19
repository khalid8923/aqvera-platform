"use client";

import { useState } from "react";
import { SearchIcon } from "@/components/Icons";
import { Field } from "@/components/Field";
import { cn } from "@/lib/cn";

interface ToolSearchProps {
  placeholder?: string;
  className?: string;
}

export function ToolSearch({ placeholder = "Search tools by name or concept", className }: ToolSearchProps) {
  const [query, setQuery] = useState("");

  return (
    <Field
      id="library-tool-search"
      label="Search tools"
      hint="Search by name, domain, or concept. Results are sample preview content."
      className={cn(className)}
    >
      {({ id, "aria-describedby": describedBy }) => (
        <div className="relative">
          <SearchIcon
            size={17}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
          />
          <input
            id={id}
            aria-describedby={describedBy}
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={placeholder}
            className="w-full rounded-md border border-border bg-surface px-3 pl-9 py-2.5 text-sm text-ink placeholder:text-muted/60 focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/40"
          />
        </div>
      )}
    </Field>
  );
}
