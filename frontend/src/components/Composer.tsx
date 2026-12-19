"use client";

import { useState } from "react";
import { AttachIcon, SendIcon, SparkIcon } from "@/components/Icons";
import { Button } from "@/components/Button";
import { Field } from "@/components/Field";
import { cn } from "@/lib/cn";

interface ComposerProps {
  placeholder?: string;
  disabled?: boolean;
}

export function Composer({ placeholder = "Describe what you want to learn…", disabled }: ComposerProps) {
  const [value, setValue] = useState("");

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    // Presentation-only: no AI or API call in this visual design.
  }

  return (
    <form
      onSubmit={handleSubmit}
      className={cn(
        "border-t border-border bg-surface px-5 pb-4 sm:px-6 pt-3 sticky bottom-0 z-20 backdrop-blur-sm",
        disabled ? "pointer-events-none opacity-60" : "",
      )}
    >
      <div className="flex items-end gap-3">
        <Button
          variant="ghost"
          size="icon"
          onClick={() => {}}
          aria-label="Attach file"
          disabled={disabled}
          className="h-10 w-10 shrink-0"
        >
          <AttachIcon size={17} />
        </Button>

        <div className="flex-1 min-w-0 relative">
          <Field
            id="tutor-composer"
            label={null as unknown as string}
            className="-mt-px"
          >
            {({ id, "aria-describedby": describedBy, "aria-invalid": ariaInvalid, required }) => (
              <textarea
                id={id}
                aria-describedby={describedBy}
                aria-invalid={ariaInvalid}
                required={required}
                value={value}
                onChange={(event) => setValue(event.target.value)}
                placeholder={placeholder}
                disabled={disabled}
                rows={1}
                className="w-full min-h-[46px] resize-none border-none bg-transparent px-0 py-2 text-sm text-ink placeholder:text-muted/60 focus:ring-0 focus:outline-none disabled:cursor-not-allowed"
              />
            )}
          </Field>
        </div>

        <div className="flex items-end gap-2">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => {}}
            aria-label="Tools"
            disabled={disabled}
            className="h-10 w-10 shrink-0"
          >
            <SparkIcon size={16} className="text-muted" />
          </Button>
          <Button
            variant="secondary"
            size="icon"
            onClick={() => {}}
            aria-label="Deep learning mode"
            disabled={disabled}
            className="h-10 w-10 shrink-0 border-t-0 border-b-0"
          >
            <span className="text-[10px] font-semibold text-muted uppercase tracking-tighter">Pro</span>
          </Button>
          <Button
            type="submit"
            disabled={disabled || value.trim() === ""}
            className="h-10 px-5 shrink-0"
          >
            <SendIcon size={17} className="text-white" />
          </Button>
        </div>
      </div>

      <p className="mt-2.5 text-[11px] text-muted">
        Controls are visual placeholders. No AI or tool execution is implemented in this design.
      </p>
    </form>
  );
}
