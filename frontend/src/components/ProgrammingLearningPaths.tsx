"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import {
  BookIcon,
  CodeIcon,
  LanguagesIcon,
  LayoutIcon,
  MonitorIcon,
  DataTableIcon,
  TerminalIcon,
  LockIcon,
  GitBranchIcon,
} from "@/components/Icons";
import { Badge } from "@/components/Badge";

type PathLevel = "beginner" | "intermediate" | "advanced";

interface PathCourse {
  code: string;
  title: string;
  level: PathLevel;
  hours: number;
}

interface ProgrammingPath {
  id: string;
  label: string;
  description: string;
  icon: React.ElementType;
  level: PathLevel;
  courseCount: number;
  totalHours: number;
  courses: PathCourse[];
}

const LEVEL_TONE: Record<PathLevel, string> = {
  beginner: "bg-success-light text-success border border-success/40",
  intermediate: "bg-baby-blue text-baby-blue-text border border-baby-blue/40",
  advanced: "bg-orange-light text-orange-deep border border-orange/40",
};

const PATH_ICONS: Record<string, React.ElementType> = {
  foundations: CodeIcon,
  languages: LanguagesIcon,
  "data-structures": DataTableIcon,
  frontend: LayoutIcon,
  backend: TerminalIcon,
  databases: DataTableIcon,
  mobile: MonitorIcon,
  engineering: LockIcon,
  testing: LockIcon,
  git: GitBranchIcon,
};

const PROGRAMMING_PATHS: ProgrammingPath[] = [
  {
    id: "foundations",
    label: "Programming Foundations",
    description:
      "Computational thinking, variables, conditionals, loops, functions, and debugging fundamentals.",
    icon: CodeIcon,
    level: "beginner",
    courseCount: 3,
    totalHours: 150,
    courses: [
      { code: "PRG101", title: "Computational Thinking & Programming Fundamentals", level: "beginner", hours: 40 },
      { code: "PRG102", title: "C++ Programming Fundamentals", level: "beginner", hours: 60 },
      { code: "PRG103", title: "Object-Oriented Programming with C++", level: "intermediate", hours: 50 },
    ],
  },
  {
    id: "languages",
    label: "Programming Languages & Paradigms",
    description:
      "Python for general software development, programming paradigms, and language concepts.",
    icon: LanguagesIcon,
    level: "intermediate",
    courseCount: 2,
    totalHours: 90,
    courses: [
      { code: "PRG201", title: "Python for General Software Development", level: "beginner", hours: 50 },
      { code: "PRG202", title: "Programming Paradigms & Language Concepts", level: "intermediate", hours: 40 },
    ],
  },
  {
    id: "data-structures",
    label: "Data Structures & Algorithms",
    description:
      "Arrays, linked lists, stacks, queues, hash tables, trees, graphs, sorting, searching, and algorithmic problem solving.",
    icon: DataTableIcon,
    level: "intermediate",
    courseCount: 3,
    totalHours: 140,
    courses: [
      { code: "PRG301", title: "Data Structures", level: "intermediate", hours: 50 },
      { code: "PRG302", title: "Algorithms Design & Analysis", level: "intermediate", hours: 50 },
      { code: "PRG303", title: "Algorithmic Problem Solving", level: "advanced", hours: 40 },
    ],
  },
  {
    id: "frontend",
    label: "Frontend & Web Development",
    description:
      "HTML, CSS, responsive design, JavaScript, TypeScript, and React application development.",
    icon: LayoutIcon,
    level: "intermediate",
    courseCount: 4,
    totalHours: 200,
    courses: [
      { code: "PRG401", title: "HTML, CSS & Responsive Web Design", level: "beginner", hours: 40 },
      { code: "PRG402", title: "JavaScript for Web Development", level: "beginner", hours: 50 },
      { code: "PRG403", title: "TypeScript & Modern Frontend Engineering", level: "intermediate", hours: 50 },
      { code: "PRG404", title: "React Application Development", level: "intermediate", hours: 60 },
    ],
  },
  {
    id: "backend",
    label: "Backend Development & APIs",
    description:
      "Server-side architecture, Node.js, Express.js, REST API design, authentication, and API documentation.",
    icon: TerminalIcon,
    level: "intermediate",
    courseCount: 3,
    totalHours: 160,
    courses: [
      { code: "PRG501", title: "Backend Development Fundamentals", level: "intermediate", hours: 50 },
      { code: "PRG502", title: "Server-Side Development with Node.js", level: "intermediate", hours: 60 },
      { code: "PRG503", title: "REST API Design & Development", level: "intermediate", hours: 50 },
    ],
  },
  {
    id: "databases",
    label: "Databases & SQL",
    description:
      "SQL queries, joins, aggregation, schema design, normalization, transactions, and query optimization.",
    icon: DataTableIcon,
    level: "intermediate",
    courseCount: 2,
    totalHours: 90,
    courses: [
      { code: "PRG601", title: "SQL & Relational Database Fundamentals", level: "beginner", hours: 40 },
      { code: "PRG602", title: "Database Design, Transactions & Query Optimization", level: "intermediate", hours: 50 },
    ],
  },
  {
    id: "mobile",
    label: "Mobile & Desktop Development",
    description:
      "Cross-platform mobile development with Flutter and desktop application development.",
    icon: MonitorIcon,
    level: "intermediate",
    courseCount: 2,
    totalHours: 110,
    courses: [
      { code: "PRG701", title: "Cross-Platform Mobile Development with Flutter", level: "intermediate", hours: 60 },
      { code: "PRG702", title: "Desktop Application Development", level: "intermediate", hours: 50 },
    ],
  },
  {
    id: "engineering",
    label: "Software Engineering & Architecture",
    description:
      "Requirements engineering, UML modeling, SOLID principles, design patterns, clean code, and architectural styles.",
    icon: LockIcon,
    level: "advanced",
    courseCount: 2,
    totalHours: 100,
    courses: [
      { code: "PRG801", title: "Software Engineering: Requirements, Design & Modeling", level: "intermediate", hours: 50 },
      { code: "PRG802", title: "Software Architecture, Design Patterns & Clean Code", level: "advanced", hours: 50 },
    ],
  },
  {
    id: "testing",
    label: "Testing, Debugging & Code Quality",
    description:
      "Unit testing, test-driven development, test doubles, code coverage, debugging, profiling, and performance optimization.",
    icon: LockIcon,
    level: "intermediate",
    courseCount: 2,
    totalHours: 80,
    courses: [
      { code: "PRG901", title: "Software Testing & Quality Assurance", level: "intermediate", hours: 40 },
      { code: "PRG902", title: "Debugging, Profiling & Performance Optimization", level: "advanced", hours: 40 },
    ],
  },
  {
    id: "git",
    label: "Git & Collaborative Development",
    description:
      "Git version control, branching, merging, pull requests, code reviews, and CI/CD workflows.",
    icon: GitBranchIcon,
    level: "intermediate",
    courseCount: 2,
    totalHours: 70,
    courses: [
      { code: "PRG1001", title: "Git & Version Control", level: "beginner", hours: 30 },
      { code: "PRG1002", title: "Collaborative Development & CI/CD Workflows", level: "intermediate", hours: 40 },
    ],
  },
];

interface ProgrammingLearningPathsProps {
  className?: string;
}

export function ProgrammingLearningPaths({ className }: ProgrammingLearningPathsProps) {
  return (
    <section className={cn("space-y-5", className)}>
      <div className="flex items-center justify-between gap-3 mb-4">
        <div>
          <h2 className="font-editorial text-xl font-semibold text-ink">
            Learning Paths
          </h2>
          <p className="text-sm text-muted">
            {PROGRAMMING_PATHS.length} curated paths · {PROGRAMMING_PATHS.reduce((sum, p) => sum + p.courseCount, 0)} courses
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {PROGRAMMING_PATHS.map((path) => {
          const Icon = PATH_ICONS[path.id] || CodeIcon;
          return (
            <article
              key={path.id}
              className={cn(
                "group relative rounded-xl border border-border bg-surface p-5 hover:border-blue/50 hover:shadow-sm transition-colors",
              )}
            >
              <div className="flex items-start justify-between gap-3 mb-4">
                <div className="min-w-0">
                  <Link
                    href={`/learn/programming/paths/${path.id}`}
                    className="inline-block min-w-0"
                  >
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-light text-blue-deep mb-3">
                      <Icon size={18} className="shrink-0" />
                    </div>
                    <h3 className="font-editorial text-lg font-semibold text-ink leading-snug group-hover:text-blue-deep">
                      {path.label}
                    </h3>
                  </Link>
                  <p className="mt-1 text-[11px] leading-relaxed text-muted line-clamp-2">
                    {path.description}
                  </p>
                </div>
                <Badge
                  tone="neutral"
                  className={cn("px-2 py-1 text-xs", LEVEL_TONE[path.level])}
                >
                  {path.level.charAt(0).toUpperCase() + path.level.slice(1)}
                </Badge>
              </div>

              <div className="mb-4 flex items-center justify-between gap-2 text-xs text-muted">
                <span className="flex items-center gap-1">
                  <BookIcon size={12} />
                  {path.courseCount} course{path.courseCount === 1 ? "" : "s"}
                </span>
                <span className="flex items-center gap-1">
                  <span className="hidden sm:inline">≈</span>{path.totalHours} hrs
                </span>
              </div>

              <div className="space-y-2">
                {path.courses.map((course) => (
                  <div
                    key={course.code}
                    className="flex items-center justify-between gap-2 px-2 py-1.5 rounded-lg border border-surface-secondary text-sm"
                  >
                    <div className="flex items-center gap-2 min-w-0">
                      <span
                        className={cn(
                          "flex h-2 w-2 items-center justify-center rounded-full border border-current text-[7px]",
                          course.level === "beginner"
                            ? "border-success text-success"
                            : course.level === "intermediate"
                              ? "border-baby-blue text-baby-blue-text"
                              : "border-orange-deep text-orange-deep",
                        )}
                      />
                      <Link
                        href={`/courses/search?q=${course.code}`}
                        className="font-medium text-ink truncate hover:text-blue-deep"
                        title={course.title}
                      >
                        {course.title}
                      </Link>
                    </div>
                    <Badge
                      tone="neutral"
                      className={cn("px-1.5 py-0.5 text-[10px]", LEVEL_TONE[course.level].replace("border", "border border-current"))}
                    >
                      {course.level.charAt(0).toUpperCase() + course.level.slice(1)}
                    </Badge>
                  </div>
                ))}
              </div>
            </article>
          );
        })}
      </div>

      <div className="mt-4 border-t border-border pt-4 text-center">
        <p className="text-[11px] uppercase tracking-wider text-muted/70">
          All courses are published and ready for enrollment.
        </p>
      </div>
    </section>
  );
}
