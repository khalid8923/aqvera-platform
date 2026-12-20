"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { CompassIcon, SparkIcon, BookIcon, CodeIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { DomainDetail, TrackRead } from "@/lib/api";
import { EduDomainHeader } from "@/components/EduDomainHeader";
import { EduDomainNavigation } from "@/components/EduDomainNavigation";
import { EduCourseCard } from "@/components/EduCourseCard";
import { EduCourseGrid } from "@/components/EduCourseGrid";
import { EduEmptyState } from "@/components/EduEmptyState";

interface TrackItem {
  key: string;
  label: string;
  description: string | null;
  difficulty_level: string | null;
  estimated_hours: number | null;
}

interface CourseItem {
  id: number;
  title: string;
  course_code?: string | null;
  subject_domain?: string | null;
  track_id?: number | null;
  domain_key?: string | null;
  description?: string | null;
  difficulty_level?: string | null;
  estimated_hours?: number | null;
  is_published: boolean;
  is_archived: boolean;
  owner_id: number;
  created_at: string;
  updated_at: string;
}

export default function ProgrammingDomainPage() {
  const { isLoading, isGuest } = useAuth();
  const api = useAdaptiveLearningApi();
  const [domain, setDomain] = useState<DomainDetail | null>(null);
  const [tracks, setTracks] = useState<TrackItem[]>([]);
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = async () => {
    try {
      setLoading(true);
      setError("");

      const [domRes, tracksRes, coursesRes] = await Promise.all([
        api.getDomain("programming"),
        api.listDomainTracks("programming"),
        api.listCoursesByDomain("programming", { skip: 0, limit: 50 }),
      ]);

      setDomain(domRes);
      setTracks(tracksRes);
      setCourses(
        coursesRes.filter((c) => c.is_published && !c.is_archived)
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load programming content."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  const trackCount = tracks.length;
  const courseCount = courses.length;

  if (loading) {
    return (
      <Shell>
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="flex flex-col items-center gap-4">
            <div className="w-8 h-8 rounded-full border-4 border-baby-blue/30 border-t-blue-deep animate-spin" />
            <span className="text-muted">Loading Programming domain...</span>
          </div>
        </div>
      </Shell>
    );
  }

  if (error) {
    return (
      <Shell>
        <PageContainer>
          <PageHeader title="Programming" subtitle="Loading failed" />
          <Alert variant="destructive" title="Unable to load programming content.">
            {error}
          </Alert>
          <Button variant="outline" onClick={() => loadData()}>
            Try Again
          </Button>
        </PageContainer>
      </Shell>
    );
  }

  if (!domain || !tracks) {
    return (
      <Shell>
        <PageContainer>
          <PageHeader title="Programming" subtitle="Loading domain data..." />
          <EduEmptyState
            icon={<SparkIcon size={32} />}
            title="Loading Academic Content"
            description="Loading programming curriculum..."
          />
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <EduDomainHeader
        domain={domain.label}
        description={domain.description || "Computer science and programming education"}
        stats={[
          { label: "Tracks", value: trackCount.toString() },
          { label: "Courses", value: courseCount.toString() },
          { label: "Verified Sources", value: domain.verified_sources.toString() },
        ]}
      />
      <EduDomainNavigation currentSection="courses" />
      <PageContainer>
        <PageHeader
          title={domain.label}
          description={domain.description || "Explore programming tracks and courses."}
        />
        {trackCount === 0 && (
          <Alert variant="info" title="No tracks yet">
            There are no tracks in the Programming domain yet. Check back as AQVERA expands its curriculum.
          </Alert>
        )}
        {trackCount > 0 && (
          <section className="mb-10">
            <div className="flex flex-wrap justify-between items-center mb-6">
              <h2 className="text-xl font-semibold text-ink">Tracks</h2>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
              {tracks.map((track) => (
                <EduCourseCard
                  key={track.key}
                  course={{
                    id: track.key,
                    title: track.label,
                    description: track.description || "No description available",
                    difficulty_level: track.difficulty_level || "Intermediate",
                    estimated_hours: track.estimated_hours || 0,
                    is_published: true,
                    is_archived: false,
                    subject_domain: "programming",
                  }}
                />
              ))}
            </div>
          </section>
        )}
        {courseCount > 0 && (
          <section className="mt-8">
            <h2 className="text-xl font-semibold text-ink mb-4">Courses</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {courses.map((course) => (
                <EduCourseCard
                  key={course.id}
                  course={{
                    id: course.id,
                    title: course.title,
                    description: course.description || "No description available.",
                    difficulty_level: course.difficulty_level || "Intermediate",
                    estimated_hours: course.estimated_hours,
                    is_published: course.is_published,
                    is_archived: course.is_archived,
                    subject_domain: course.subject_domain || "programming",
                  }}
                />
              ))}
            </div>
          </section>
        )}

        <section className="mt-12">
          <h2 className="text-xl font-semibold text-ink mb-6">Learning activities</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <Link
              href="./practice"
              className="group block p-6 bg-card border border-border rounded-xl hover:border-baby-blue/50 hover:shadow-sm transition-colors"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-lg bg-baby-blue/10 flex items-center justify-center group-hover:bg-baby-blue/20 transition-colors">
                  <CompassIcon size={20} />
                </div>
                <span className="text-ink font-semibold">Guided Practice</span>
              </div>
              <p className="text-sm text-muted leading-relaxed">
                Solve programming problems step by step with progressive hints
                and AI feedback.
              </p>
            </Link>
            <Link
              href="./assessment"
              className="group block p-6 bg-card border border-border rounded-xl hover:border-baby-blue/50 hover:shadow-sm transition-colors"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-lg bg-orange-light/20 flex items-center justify-center group-hover:bg-orange-light/30 transition-colors">
                  <BookIcon size={20} />
                </div>
                <span className="text-ink font-semibold">Assessment</span>
              </div>
              <p className="text-sm text-muted leading-relaxed">
                Take programming knowledge assessments with scoring and feedback.
              </p>
            </Link>
            <Link
              href=".."
              className="group block p-6 bg-card border border-border rounded-xl hover:border-baby-blue/50 hover:shadow-sm transition-colors"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-lg bg-spark/10 flex items-center justify-center group-hover:bg-spark/20 transition-colors">
                  <SparkIcon size={20} />
                </div>
                <span className="text-ink font-semibold">AI Tutor</span>
              </div>
              <p className="text-sm text-muted leading-relaxed">
                Ask the AI tutor questions about programming concepts and code.
              </p>
            </Link>
            <Link
              href="./simulations"
              className="group block p-6 bg-card border border-border rounded-xl hover:border-baby-blue/50 hover:shadow-sm transition-colors"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-lg bg-baby-blue/10 flex items-center justify-center group-hover:bg-baby-blue/20 transition-colors">
                  <CompassIcon size={20} />
                </div>
                <span className="text-ink font-semibold">Simulations</span>
              </div>
              <p className="text-sm text-muted leading-relaxed">
                Explore interactive data structure and algorithm visualizations.
              </p>
            </Link>
            <Link
              href="./ide"
              className="group block p-6 bg-card border border-border rounded-xl hover:border-baby-blue/50 hover:shadow-sm transition-colors"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-lg bg-orange-light/20 flex items-center justify-center group-hover:bg-orange-light/30 transition-colors">
                  <CodeIcon size={20} />
                </div>
                <span className="text-ink font-semibold">IDE / Code Editor</span>
              </div>
              <p className="text-sm text-muted leading-relaxed">
                Write and edit code in a multi-file in-browser workspace with AI
                Tutor context.
              </p>
            </Link>
          </div>
        </section>
      </PageContainer>
    </Shell>
  );
}
