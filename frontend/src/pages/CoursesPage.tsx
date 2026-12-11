import { useEffect, useMemo, useState } from "react";
import { ArrowRight, BookOpen, Clock3, Compass, Layers3, LoaderCircle, Search, X } from "lucide-react";
import { Link } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/ui/button";
import { apiRequest, ApiError } from "../lib/api";
import { fetchCourseCatalog, type CourseCatalog } from "../lib/learning";

interface CategoryMeta {
  name: string;
  course_count: number;
  course_slugs: string[];
}

interface LearningPathMeta {
  slug: string;
  title: string;
  category: string;
  summary: string;
  course_slugs: string[];
  projects: string[];
  outcomes: string[];
}

interface CatalogMetaResponse {
  total_active_courses: number;
  categories: CategoryMeta[];
  learning_paths: LearningPathMeta[];
}
export function CoursesPage() {
  const { user } = useAuth();
  const [courses, setCourses] = useState<CourseCatalog[]>([]);
  const [meta, setMeta] = useState<CatalogMetaResponse | null>(null);
  const [search, setSearch] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("All");
  const [selectedDifficulty, setSelectedDifficulty] = useState("All");
  const [activeCourse, setActiveCourse] = useState<CourseCatalog | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    void Promise.all([
      fetchCourseCatalog(),
      apiRequest<CatalogMetaResponse>("/learning/paths").catch(() => null),
    ])
      .then(([catalog, pathMeta]) => {
        if (!active) return;
        setCourses(catalog);
        setMeta(pathMeta);
      })
      .catch((requestError: unknown) => {
        if (active) {
          setError(
            requestError instanceof ApiError || requestError instanceof Error
              ? requestError.message
              : "We could not load the course catalog.",
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const slugToCategory = useMemo(() => {
    const map = new Map<string, string>();
    for (const cat of meta?.categories ?? []) {
      for (const slug of cat.course_slugs) {
        map.set(slug, cat.name);
      }
    }
    return map;
  }, [meta]);

  const filteredCourses = useMemo(() => {
    const needle = search.trim().toLowerCase();
    const allowedSlugs =
      selectedCategory !== "All"
        ? new Set(
            meta?.categories.find((c) => c.name === selectedCategory)?.course_slugs ?? [],
          )
        : null;

    return courses.filter((course) => {
      if (allowedSlugs && !allowedSlugs.has(course.slug)) return false;
      if (
        selectedDifficulty !== "All" &&
        !course.level_range.toLowerCase().includes(selectedDifficulty.toLowerCase())
      ) {
        return false;
      }
      if (!needle) return true;
      const categoryLabel = slugToCategory.get(course.slug) ?? "";
      const topicMatch = course.topics.some((t) => t.name.toLowerCase().includes(needle));
      return (
        course.title.toLowerCase().includes(needle) ||
        course.summary.toLowerCase().includes(needle) ||
        categoryLabel.toLowerCase().includes(needle) ||
        topicMatch
      );
    });
  }, [courses, meta, search, selectedCategory, selectedDifficulty, slugToCategory]);

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Loading the course library…
        </p>
      </main>
    );
  }
  const categories = ["All", ...(meta?.categories.map((c) => c.name) ?? [])];
  const difficulties = ["All", "Beginner", "Intermediate", "Advanced"];

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-7xl px-4 py-10 sm:px-6 sm:py-14">
      <header className="max-w-3xl">
        <p className="text-sm font-bold text-primary">Course library</p>
        <h1 className="mt-2 font-heading text-4xl font-bold sm:text-5xl">
          Learn one useful idea at a time
        </h1>
        <p className="mt-4 text-lg leading-8 text-slate-600">
          Browse structured courses across software engineering, languages, frontend, backend,
          databases, AI/ML, data science, cloud/DevOps, cybersecurity, mobile, and career skills.
        </p>
      </header>

      {error && (
        <p role="alert" className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-red-800">
          {error}
        </p>
      )}

      <section className="mt-8 rounded-2xl border border-indigo-100 bg-white p-5 shadow-card" aria-label="Filter courses">
        <div className="flex flex-col gap-3 md:flex-row md:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-3.5 size-4 text-slate-400" aria-hidden="true" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search courses by name, topic, or category…"
              className="min-h-11 w-full rounded-lg border border-indigo-200 pl-10 pr-4 text-sm outline-none focus:border-primary focus:ring-4 focus:ring-indigo-100"
            />
          </div>
          <select
            aria-label="Filter by category"
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="min-h-11 rounded-lg border border-indigo-200 bg-white px-3 text-sm font-medium outline-none focus:border-primary"
          >
            {categories.map((cat) => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </select>
          <select
            aria-label="Filter by difficulty"
            value={selectedDifficulty}
            onChange={(e) => setSelectedDifficulty(e.target.value)}
            className="min-h-11 rounded-lg border border-indigo-200 bg-white px-3 text-sm font-medium outline-none focus:border-primary"
          >
            {difficulties.map((diff) => (
              <option key={diff} value={diff}>{diff}</option>
            ))}
          </select>
        </div>
        <p className="mt-3 text-xs font-semibold text-slate-500">
          Showing {filteredCourses.length} of {courses.length} active courses
          {meta ? ` across ${meta.categories.length} categories` : ""}
        </p>
      </section>
      <section className="mt-8 grid gap-6" aria-label="Available courses">
        {filteredCourses.map((course) => {
          const topicCount = course.topics.length;
          const lessonCount = course.topics.reduce((total, topic) => total + topic.lessons.length, 0);
          const topicNames = course.topics.map((topic) => topic.name);
          const categoryName = slugToCategory.get(course.slug) ?? "Core Curriculum";
          return (
            <article
              key={course.slug}
              className="overflow-hidden rounded-3xl border border-indigo-100 bg-white shadow-card"
            >
              <div className="grid gap-8 p-6 sm:p-8 lg:grid-cols-[1fr_auto] lg:items-center">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex rounded-full bg-indigo-50 px-3 py-1 text-sm font-bold text-primary">
                      {course.level_range}
                    </span>
                    <span className="inline-flex rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-700">
                      {categoryName}
                    </span>
                  </div>
                  <h2 className="mt-4 font-heading text-3xl font-bold">{course.title}</h2>
                  <p className="mt-3 max-w-3xl leading-7 text-slate-600">{course.summary}</p>
                  <ul className="mt-5 flex flex-wrap gap-2" aria-label="Course topics">
                    {topicNames.map((name) => (
                      <li
                        key={name}
                        className="rounded-full border border-indigo-100 px-3 py-1 text-sm font-semibold text-slate-700"
                      >
                        {name}
                      </li>
                    ))}
                  </ul>
                </div>
                <dl className="grid grid-cols-2 gap-3 sm:min-w-72">
                  <div className="rounded-2xl bg-canvas p-4">
                    <dt className="flex items-center gap-2 text-sm font-semibold text-slate-600">
                      <Layers3 className="size-4 text-primary" aria-hidden="true" />
                      Topics
                    </dt>
                    <dd className="mt-2 font-heading text-2xl font-bold">{topicCount}</dd>
                  </div>
                  <div className="rounded-2xl bg-canvas p-4">
                    <dt className="flex items-center gap-2 text-sm font-semibold text-slate-600">
                      <BookOpen className="size-4 text-primary" aria-hidden="true" />
                      Lessons
                    </dt>
                    <dd className="mt-2 font-heading text-2xl font-bold">{lessonCount}</dd>
                  </div>
                  <div className="col-span-2 rounded-2xl bg-canvas p-4">
                    <dt className="flex items-center gap-2 text-sm font-semibold text-slate-600">
                      <Clock3 className="size-4 text-primary" aria-hidden="true" />
                      Estimated study time
                    </dt>
                    <dd className="mt-2 font-heading text-xl font-bold">
                      {Math.floor(course.estimated_minutes / 60)} hr {course.estimated_minutes % 60} min
                    </dd>
                  </div>
                </dl>
              </div>
              <div className="flex flex-col gap-3 border-t border-indigo-100 bg-indigo-50/50 p-5 sm:flex-row sm:items-center sm:justify-between sm:px-8">
                <button
                  type="button"
                  onClick={() => setActiveCourse(course)}
                  className="text-left text-sm font-bold text-primary hover:underline"
                >
                  View modules & learning details
                </button>
                <Button asChild>
                  <Link to={user?.role === "student" ? "/learning" : "/login"}>
                    {user?.role === "student" ? "Open my learning path" : "Sign in to learn"}
                    <ArrowRight className="size-4" aria-hidden="true" />
                  </Link>
                </Button>
              </div>
            </article>
          );
        })}
      </section>
      {filteredCourses.length === 0 && !error && (
        <p className="mt-8 rounded-2xl border border-indigo-100 bg-white p-6 text-slate-700">
          No courses match your current search or filter criteria.
        </p>
      )}

      {meta && meta.learning_paths.length > 0 && (
        <section className="mt-14" aria-label="Structured learning paths">
          <div className="max-w-3xl">
            <p className="flex items-center gap-2 text-sm font-bold text-primary">
              <Compass className="size-4" aria-hidden="true" />
              Structured learning paths
            </p>
            <h2 className="mt-1 font-heading text-3xl font-bold">Role & skill roadmaps</h2>
            <p className="mt-2 text-slate-600">
              Follow multi-course learning paths with practical projects and clear skill outcomes.
            </p>
          </div>
          <div className="mt-6 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {meta.learning_paths.map((path) => (
              <article
                key={path.slug}
                className="flex flex-col justify-between rounded-2xl border border-indigo-100 bg-white p-6 shadow-card"
              >
                <div>
                  <span className="inline-flex rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-primary">
                    {path.category}
                  </span>
                  <h3 className="mt-3 font-heading text-xl font-bold">{path.title}</h3>
                  <p className="mt-2 text-sm leading-6 text-slate-600">{path.summary}</p>
                  <p className="mt-3 text-xs font-semibold text-slate-500">
                    Courses ({path.course_slugs.length}): {path.course_slugs.join(" → ")}
                  </p>
                </div>
                <div className="mt-4 border-t border-indigo-50 pt-3 text-xs text-slate-600">
                  <p className="font-semibold text-slate-800">Sample project: {path.projects[0]}</p>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {activeCourse && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="max-h-[88vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-indigo-100 bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between gap-4">
              <div>
                <span className="inline-flex rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-primary">
                  {activeCourse.level_range}
                </span>
                <h2 className="mt-2 font-heading text-2xl font-bold">{activeCourse.title}</h2>
              </div>
              <button
                type="button"
                onClick={() => setActiveCourse(null)}
                className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100"
              >
                <X className="size-4" aria-hidden="true" />
              </button>
            </div>
            <p className="mt-3 text-sm leading-6 text-slate-600">{activeCourse.summary}</p>
            <div className="mt-4 space-y-3">
              <h3 className="font-heading text-base font-bold">Topics & Lessons</h3>
              {activeCourse.topics.map((topic) => (
                <div key={topic.slug} className="rounded-xl border border-indigo-100 bg-canvas p-4">
                  <p className="font-bold text-slate-900">{topic.name}</p>
                  <p className="mt-1 text-xs text-slate-600">{topic.description}</p>
                  {topic.lessons.length > 0 && (
                    <ul className="mt-2 list-disc pl-5 text-xs text-slate-700">
                      {topic.lessons.map((lesson) => (
                        <li key={lesson.slug}>
                          {lesson.title} ({lesson.difficulty}, {lesson.estimated_minutes} min)
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
