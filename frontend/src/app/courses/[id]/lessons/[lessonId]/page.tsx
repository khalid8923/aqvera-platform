"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { CompassIcon, SparkIcon, BookIcon, ClockIcon, ChevronRightIcon, PlayIcon } from "@/components/Icons";
import { Badge } from "@/components/Badge";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { Course, Lesson, Topic, Module } from "@/lib/types";
import { EduCourseCard } from "@/components/EduCourseCard";
import { EduCourseCurriculum } from "@/components/EduCourseCurriculum";
import { EduLessonNavigation } from "@/components/EduLessonNavigation";
import { EduLearningProgress } from "@/components/EduLearningProgress";
import { EduEmptyState } from "@/components/EduEmptyState";

export default function CourseWorkspacePage() {
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();
  const params = useParams();
  const courseId = Number(typeof params.id === "string" ? params.id : "");
  const validId = Number.isInteger(courseId) && courseId > 0;
  const [course, setCourse] = useState<Course | null>(null);
  const [modules, setModules] = useState<Module[]>([]);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [allLessons, setAllLessons] = useState<Lesson[]>([]);
  const [progress, setProgress] = useState<{
    lesson_id: number;
    completed: boolean;
    completed_at: string | null;
  }[]>([]);
  const [loading, setLoading] = useState(validId);
  const [error, setError] = useState("");

  const loadCourse = async () => {
    if (!validId) return;
    try {
      setLoading(true);
      const res = await apiFetch(`/api/courses/${courseId}`);
      if (!courseRes.ok) throw new Error("Course not found");
      const courseData = await courseRes.json();
      setCourse(courseData);
      setModules(courseData.modules || []);
      setTopics(courseData.topics || []);
      setAllLessons(courseData.lessons || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load course");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (validId) {
      loadCourse();
    }
  }, [courseId]);

  const currentLesson = allLessons.find((l) => l.id === Number(params.lessonId));
  const prevLesson = currentLessonIndex > 0 ? allLessons[currentLessonIndex - 1] : null;
  const nextLesson = currentLessonIndex < allLessons.length - 1 ? allLessons[currentLessonIndex + 1] : null;

  if (loading) {
    return (
      <Shell>
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="flex flex-col items-center gap-4">
            <div className="w-8 h-8 rounded-full border-4 border-baby-blue/30 border-t-blue-deep animate-spin" />
            <span className="text-muted">Loading lesson...</span>
          </div>
        </div>
      </Shell>
    );
  }

  if (error) {
    return (
      <Shell>
        <PageContainer>
          <PageHeader title="Lesson" subtitle="Loading failed" />
          <Alert variant="destructive" title="Unable to load lesson">
            {error}
          </Alert>
          <Button variant="outline" onClick={() => loadCourse()}>
            Try Again
          </Button>
        </PageContainer>
      </Shell>
    );
  }

  if (!course || !lesson) {
    return (
      <Shell>
        <PageContainer>
          <PageHeader title="Lesson" subtitle="Loading..." />
          <EduEmptyState icon={<SparkIcon size={32} />} title="Loading lesson..." />
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageHeader
        title={lesson.title}
        subtitle={course.title}
        actions={
          <div className="flex items-center gap-3">
            <LinkButton href={`/courses/${course.id}`} variant="secondary">
              Back to Course
            </LinkButton>
            <Button variant="outline">Ask AI Tutor</Button>
          </div>
        }
      >
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Lesson Content */}
          <div className="lg:col-span-8 space-y-6">
            <h1 className="text-3xl font-bold text-ink mb-4">{lesson.title}</h1>
            <div className="prose prose-lg text-ink-600 space-y-6">
              {lesson.content || <p className="text-muted">No content available for this lesson.</p>}
            </div>
          </div>

          {/* Right Sidebar */}
          <div className="lg:col-span-4 space-y-6">
            {/* Lesson Info */}
            <div className="rounded-xl border border-border bg-surface p-4">
              <h3 className="text-lg font-semibold text-ink mb-4">Lesson Details</h3>
              <div className="space-y-3 text-sm text-ink-600">
                <div className="flex justify-between">
                  <span className="text-muted">Estimated time:</span>
                  <span>{lesson.estimated_minutes || 0} min</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted">Order:</span>
                  <span>#{lesson.order_index}</span>
                </div>
              </div>
            </div>

            {/* Related Lessons */}
            <div className="mt-6">
              <h3 className="text-lg font-semibold text-ink mb-4">Related Lessons</h3>
              <div className="space-y-3">
                {allLessons
                  .filter((l) => l.id !== lesson.id)
                  .slice(0, 3)
                  .map((l) => (
                    <Link
                      key={l.id}
                      href={`/courses/${course.id}/lessons/${l.id}`}
                      className="flex items-center gap-3 p-3 rounded-lg border border-border hover:bg-muted hover:border-blue/50 transition-colors"
                    >
                      <div className="flex-1">
                        <h4 className="font-semibold text-ink">{l.title}</h4>
                        <p className="text-xs text-muted">{l.estimated_minutes} min</p>
                      </div>
                    </Link>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </PageContainer>
    </Shell>
  );
}
