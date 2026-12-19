"use client";

import * as React from "react";
import { Button } from "@/components/Button";
import { PlayIcon, StopIcon, ArrowRightIcon, ArrowLeftIcon, RotateIcon, ClockIcon } from "@/components/Icons";
import type { SimStatus } from "@/lib/simulation";

interface SimControlsProps {
  status: SimStatus;
  currentStep: number;
  totalSteps: number;
  speed: number;
  isAtStart: boolean;
  isAtEnd: boolean;
  onPlay: () => void;
  onPause: () => void;
  onStepForward: () => void;
  onStepBackward: () => void;
  onReset: () => void;
  onSetSpeed: (ms: number) => void;
}

const SPEED_OPTIONS: Array<{ ms: number; label: string }> = [
  { ms: 200, label: "Fast" },
  { ms: 700, label: "Normal" },
  { ms: 1500, label: "Slow" },
];

export function SimControls({
  status,
  currentStep,
  totalSteps,
  speed,
  isAtStart,
  isAtEnd,
  onPlay,
  onPause,
  onStepForward,
  onStepBackward,
  onReset,
  onSetSpeed,
}: SimControlsProps) {
  const isRunning = status === "running";
  const hasSteps = totalSteps > 0;

  return (
    <div className="flex flex-wrap items-center gap-2 border-b border-border pb-4 mb-6 bg-surface-secondary/50 rounded-lg p-4">
      <div className="flex items-center gap-2">
        <Button
          variant="ghost"
          size="icon"
          onClick={onStepBackward}
          disabled={!hasSteps || isAtStart || isRunning}
          aria-label="Step backward"
        >
          <ArrowLeftIcon size={16} />
        </Button>
        {isRunning ? (
          <Button variant="danger" size="icon" onClick={onPause} aria-label="Pause">
            <StopIcon size={16} />
          </Button>
        ) : (
          <Button variant="primary" size="icon" onClick={onPlay} disabled={!hasSteps || isAtEnd && status === "completed"} aria-label="Play">
            <PlayIcon size={16} />
          </Button>
        )}
        <Button
          variant="ghost"
          size="icon"
          onClick={onStepForward}
          disabled={!hasSteps || isAtEnd || isRunning}
          aria-label="Step forward"
        >
          <ArrowRightIcon size={16} />
        </Button>
        <Button variant="secondary" size="icon" onClick={onReset} aria-label="Reset simulation">
          <RotateIcon size={16} />
        </Button>
      </div>

      <div className="flex items-center gap-2 ml-4 hidden sm:flex">
        <span className="text-xs text-muted">Speed</span>
        <select
          className="border border-border rounded-md bg-white text-sm text-ink focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/40"
          value={speed}
          onChange={(e) => onSetSpeed(Number(e.target.value))}
          aria-label="Simulation speed"
        >
          {SPEED_OPTIONS.map((option) => (
            <option key={option.ms} value={option.ms}>
              {option.label}
            </option>
          ))}
        </select>
      </div>

      <div className="ml-auto flex items-center gap-3 text-xs">
        <span className="text-muted">Step</span>
        <span className="font-mono font-semibold text-ink">{currentStep + 1}</span>
        <span className="text-muted">/</span>
        <span className="font-mono text-muted">{totalSteps}</span>
        {status === "completed" && (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-success-light text-success border border-success/40">
            Complete
          </span>
        )}
        {status === "running" && (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-baby-blue text-baby-blue-text border border-baby-blue/40">
            <ClockIcon size={10} className="animate-spin" /> Running
          </span>
        )}
      </div>
    </div>
  );
}
