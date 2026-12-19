"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { CompassIcon, SparkIcon, BookIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { DomainDetail, TrackRead, Course } from "@/lib/api";
import { EduDomainHeader } from "@/components/EduDomainHeader";
import { EduDomainNavigation } from "@/components/EduDomainNavigation";
import { EduCourseCard } from "@/components/EduCourseCard";
import { EduEmptyState } from "@/components/EduEmptyState";

export default function TrackPage({
  params,
}: { params: { domain: string; track: string } }) {
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();
  const [domain, setDomain] = useState<DomainDetail | null>(null);
  const [track, setTrack] = useState<TrackRead | null>(null);
  const [courses, setCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = async () => {
    try {
      setLoading(true);
      setError("");
      const [domainRes, trackRes, coursesRes] = await Promise.all([
        api.getDomain(domain.key),
        api.getDomainTrack(domain.key, track.key),
        api.listCoursesByTrack(domain.key, track.key, { skip: 0, limit: 50 }),
      ]);
      setDomain(domRes);
      setTrack(trackRes);
      setCourses(coursesRes.filter((c) => c.is_published && !c.is_archived));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load track.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  if (loading) {
    return (
      <Shell>
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="flex flex-col items-center gap-4">
            <div className="w-8 h-8 rounded-full border-4 border-baby-blue/30 border-t-blue-deep animate-spin" />
            <span className="text-muted">Loading track...</span>
          </div>
        </div>
      </Shell>
    );
  }

  if (error) {
    return (
      <Shell>
        <PageContainer>
          <PageHeader title="Track" subtitle="Loading failed" />
          <Alert variant="destructive" title="Unable to load track">
            {error}
          </Alert>
          <Button variant="outline" onClick={() => loadData()}>
            Try Again
          </Button>
        </PageContainer>
      </Shell>
    );
  }

  if (!domain || !track) {
    return (
      <Shell>
        <PageContainer>
          <PageHeader title="Track Not Found" />
          <EduEmptyState
            icon={<CompassIcon size={32} />}
            title="Track Not Found"
            description="The requested track could not be found."
          />
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <EduDomainHeader
        domain={domain.label}
        description={domain.description || "Explore tracks and courses in this academic domain."}
        stats={[
          { label: "Tracks", value: domain.tracks?.length.toString() || "1" },
          { label: "Courses", value: courses.length.toString() },
          { label: "Verified Sources", value: domain.verified_sources.toString() },
        ]}
      />
      <EduDomainNavigation
        domainKey={domain.key}
        domainLabel={domain.label}
        currentSection="tracks"
      />
      <PageContainer>
        <PageHeader
          title={track.label}
          description={track.description || "Explore courses in this track."}
        />
        {courses.length === 0 && (
          <EduEmptyState
            icon={<BookIcon size={32} />}
            title="No courses in this track yet"
            description={`There are no courses published in ${track.label} yet. Check back as AQVERA expands its curriculum.`}
            action={
              <LinkButton href={`/learn/${domain.key}`} variant="secondary">
                Back to Domain
              </LinkButton>
            }
          />
        )}
        {courses.length > 0 && (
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
        )}
      </PageContainer>
    </Shell>
  );
}
