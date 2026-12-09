import Link from "next/link";
import { Logo } from "@/components/Logo";
import { LinkButton } from "@/components/Button";
import { Badge } from "@/components/Badge";
import {
  BookIcon,
  CardsIcon,
  ChartIcon,
  ClipboardIcon,
  CheckIcon,
  FileTextIcon,
  NotebookIcon,
  SparkIcon,
  GraduationIcon,
  BrainIcon,
  SettingsIcon,
  UserIcon,
} from "@/components/Icons";

const FEATURES = [
  {
    icon: BrainIcon,
    title: "Adaptive Learning",
    description: "Your study record shapes what comes next. Mastery estimates update from real evidence, not guesses.",
  },
  {
    icon: BookIcon,
    title: "Structured Courses",
    description: "Organize materials into modules, topics, and objectives. One methodology across every subject.",
  },
  {
    icon: SparkIcon,
    title: "AI Study Companion",
    description: "Ask questions, get explanations, generate practice. Grounded in your materials when a provider is configured.",
  },
  {
    icon: SettingsIcon,
    title: "Unified Workspace",
    description: "Notes, flashcards, assessments, and progress — connected to the courses they belong to.",
  },
  {
    icon: GraduationIcon,
    title: "Learning Analytics",
    description: "See mastery by topic, weak areas, and retention reviews. Evidence confidence shown for every estimate.",
  },
  {
    icon: UserIcon,
    title: "Your Pace, Your Goals",
    description: "Set learning goals, build study plans, track weekly progress. The platform adapts to your schedule.",
  },
];

const HOW_IT_WORKS = [
  {
    step: "01",
    title: "Add your materials",
    description: "Upload PDFs, documents, and readings. Files are validated, stored, and processed into structured content.",
    icon: FileTextIcon,
  },
  {
    step: "02",
    title: "Study inside a course",
    description: "Keep notes, flashcard decks, and assessments connected to the course they belong to.",
    icon: NotebookIcon,
  },
  {
    step: "03",
    title: "Review recorded evidence",
    description: "Flashcard reviews and assessment answers update topic mastery with confidence values.",
    icon: ChartIcon,
  },
];

const METHODOLOGY_POINTS = [
  "Versioned teaching methodology",
  "No fixed learning-style labels",
  "Mastery estimates grounded in recorded evidence",
  "Provider-independent AI integration",
  "Course materials treated as untrusted source data",
];

const CURRENT_CAPABILITIES = [
  "Course library organized by academic section",
  "Material upload with server-side processing",
  "Notes, flashcard decks, and spaced review",
  "Quizzes and mock exams with graded attempts",
  "Evidence-based topic mastery estimates",
  "Source-grounded AI tutor when a provider is configured",
];

const WORKSPACE_ITEMS = [
  { label: "Course library", icon: BookIcon, detail: "Your courses and materials" },
  { label: "Notes", icon: NotebookIcon, detail: "Private study notes" },
  { label: "Flashcards", icon: CardsIcon, detail: "Due cards and review history" },
  { label: "Assessments", icon: ClipboardIcon, detail: "Practice and mock exams" },
  { label: "Progress", icon: ChartIcon, detail: "Mastery from recorded evidence" },
];

export default function LandingPage() {
  return (
    <div className="flex min-h-screen flex-col bg-background text-ink">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-ink focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-white"
      >
        Skip to content
      </a>

      <header className="sticky top-0 z-20 border-b border-border bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-6 py-4">
          <Link
            href="/"
            className="rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue focus-visible:ring-offset-2"
            aria-label="AQVERA home"
          >
            <Logo />
          </Link>
          <nav aria-label="Account" className="flex items-center gap-2 sm:gap-3">
            <LinkButton href="/login" variant="ghost" size="sm">
              Sign in
            </LinkButton>
            <LinkButton href="/register" size="sm">
              Create account
            </LinkButton>
          </nav>
        </div>
      </header>

      <main id="main-content" className="flex-1">
        {/* Hero Section */}
        <section className="mx-auto max-w-6xl px-6 py-20 text-center sm:py-24 lg:py-32">
          <Badge tone="baby-blue" className="mb-6 inline-block">
            Academic learning platform
          </Badge>
          <h1 className="mx-auto max-w-4xl font-editorial text-4xl font-semibold leading-tight md:text-6xl lg:text-7xl">
            Learn Smarter. Understand Deeper.
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg leading-relaxed text-muted sm:text-xl">
            AQVERA keeps your courses, source materials, notes, reviews, and assessments in one
            academic workspace. Study evidence shapes your progress record; AI is one capability
            inside that structure, not the product itself.
          </p>
          <div className="mt-10 flex flex-col justify-center gap-4 sm:flex-row">
            <LinkButton href="/register" size="lg" className="w-full sm:w-auto">
              Start your first course
            </LinkButton>
            <LinkButton href="/login" variant="secondary" size="lg" className="w-full sm:w-auto">
              Sign in
            </LinkButton>
          </div>
          <p className="mt-6 text-xs text-muted">
            AI answers require a configured provider. The interface reports provider status instead
            of pretending to be live.
          </p>
        </section>

        {/* How It Works Section */}
        <section aria-labelledby="how-heading" className="border-y border-border bg-white py-20 sm:py-24">
          <div className="mx-auto max-w-6xl px-6">
            <h2 id="how-heading" className="font-editorial text-2xl font-semibold md:text-3xl lg:text-4xl text-center">
              How AQVERA works
            </h2>
            <p className="mx-auto mt-3 max-w-2xl text-sm leading-relaxed text-muted text-center">
              The platform owns the learning structure. Each tool reads and writes the same academic
              record, so work in one place is visible in the others.
            </p>
            <div className="mx-auto mt-12 max-w-5xl grid gap-8 md:grid-cols-3">
              {HOW_IT_WORKS.map((item) => (
                <article
                  key={item.title}
                  className="text-center rounded-xl border border-border bg-surface p-6 sm:p-8 hover:border-baby-blue/50 transition-colors"
                >
                  <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-lg bg-baby-blue/50 text-baby-blue-text">
                    <item.icon size={28} />
                  </div>
                  <p className="mt-4 text-sm font-medium text-muted">{item.step}</p>
                  <h3 className="mt-2 font-editorial text-lg font-semibold text-ink">{item.title}</h3>
                  <p className="mt-3 text-sm leading-relaxed text-muted">{item.description}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* Methodology Section */}
        <section aria-labelledby="method-heading" className="py-20 sm:py-24 lg:py-32">
          <div className="mx-auto grid max-w-6xl items-start gap-12 px-6 lg:grid-cols-2 lg:gap-16">
            <div>
              <h2 id="method-heading" className="font-editorial text-2xl font-semibold md:text-3xl lg:text-4xl">
                One teaching methodology, whatever the subject
              </h2>
              <p className="mt-4 text-sm leading-relaxed text-muted">
                AQVERA applies a consistent instructional approach across academic domains. AI
                models provide capabilities; the platform owns the sequence, the evidence rules, and
                the academic record.
              </p>
              <ul className="mt-7 space-y-3.5">
                {METHODOLOGY_POINTS.map((item) => (
                  <li key={item} className="flex items-start gap-3 text-sm text-ink">
                    <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-baby-blue/30 text-baby-blue-text">
                      <CheckIcon size={13} />
                    </span>
                    {item}
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-border bg-white p-6 sm:p-8">
              <div className="flex items-center justify-between gap-3 border-b border-border pb-4">
                <div>
                  <h3 className="font-editorial text-xl font-semibold text-ink">
                    Inside the workspace
                  </h3>
                  <p className="mt-1 text-xs text-muted">Available after you sign in</p>
                </div>
                <span className="flex h-9 w-9 items-center justify-center rounded-md bg-baby-blue/25 text-baby-blue-text">
                  <SparkIcon size={18} />
                </span>
              </div>
              <ul className="mt-4 space-y-1">
                {WORKSPACE_ITEMS.map((item) => {
                  const Icon = item.icon;
                  return (
                    <li
                      key={item.label}
                      className="flex items-center gap-3 rounded-lg px-2 py-2.5 hover:bg-surface-secondary transition-colors"
                    >
                      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-baby-blue/30 text-baby-blue-text">
                        <Icon size={16} />
                      </span>
                      <span className="min-w-0">
                        <span className="block text-sm font-medium text-ink">{item.label}</span>
                        <span className="block text-xs text-muted">{item.detail}</span>
                      </span>
                    </li>
                  );
                })}
              </ul>
              <p className="mt-4 border-t border-border pt-4 text-xs leading-relaxed text-muted">
                Adaptive study recommendations, semantic retrieval, and additional languages are
                planned capabilities, not active features.
              </p>
            </div>
          </div>
        </section>

        {/* Features Section */}
        <section aria-labelledby="features-heading" className="border-y border-border bg-white py-20 sm:py-24">
          <div className="mx-auto max-w-6xl px-6">
            <div className="text-center">
              <h2 id="features-heading" className="font-editorial text-2xl font-semibold md:text-3xl lg:text-4xl">
                Built for how you actually study
              </h2>
              <p className="mt-3 max-w-2xl mx-auto text-sm leading-relaxed text-muted">
                Every feature serves the learning workflow — no chatbot window dressing.
              </p>
            </div>
            <div className="mt-12 grid gap-8 md:grid-cols-2 lg:grid-cols-3">
              {FEATURES.map((feature) => (
                <article
                  key={feature.title}
                  className="rounded-xl border border-border bg-surface p-6 sm:p-8 hover:border-baby-blue/50 transition-colors"
                >
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-baby-blue/50 text-baby-blue-text">
                    <feature.icon size={24} />
                  </div>
                  <h3 className="mt-4 font-editorial text-lg font-semibold text-ink">{feature.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted">{feature.description}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* Available Today Section */}
        <section aria-labelledby="available-heading" className="border-y border-border bg-white py-20 sm:py-24">
          <div className="mx-auto max-w-6xl px-6">
            <div className="grid gap-10 lg:grid-cols-[1fr_1.2fr] lg:gap-16">
              <div>
                <h2
                  id="available-heading"
                  className="font-editorial text-2xl font-semibold md:text-3xl"
                >
                  What is available today
                </h2>
                <p className="mt-3 max-w-md text-sm leading-relaxed text-muted">
                  This list reflects the implemented core workflow. Planned features are described
                  as planned, and provider-dependent capabilities show their status in the product.
                </p>
                <LinkButton href="/register" className="mt-6">
                  Create your account
                </LinkButton>
              </div>
              <ul className="grid gap-3 sm:grid-cols-2">
                {CURRENT_CAPABILITIES.map((item) => (
                  <li
                    key={item}
                    className="flex items-start gap-2.5 rounded-lg border border-border bg-surface px-4 py-3 text-sm leading-relaxed text-ink"
                  >
                    <CheckIcon size={16} className="mt-0.5 shrink-0 text-baby-blue-text" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        {/* Final CTA Section */}
        <section className="px-6 py-20 sm:py-24 lg:py-32 text-center">
          <div className="mx-auto max-w-2xl">
            <h2 className="font-editorial text-2xl font-semibold md:text-3xl lg:text-4xl">
              Start with one course
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-muted sm:text-base">
              Create an account, add a course, and upload a first document. Notes, reviews, and
              assessments can follow when you are ready.
            </p>
            <div className="mt-7 flex flex-col justify-center gap-4 sm:flex-row">
              <LinkButton href="/register" size="lg" className="w-full sm:w-auto">
                Create your account
              </LinkButton>
              <LinkButton href="/login" variant="secondary" size="lg" className="w-full sm:w-auto">
                Sign in instead
              </LinkButton>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-border bg-white py-10">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-6 sm:flex-row">
          <Logo size={22} />
          <p className="text-sm text-muted">
            Academic learning platform. Your study record stays tied to your account.
          </p>
        </div>
      </footer>
    </div>
  );
}