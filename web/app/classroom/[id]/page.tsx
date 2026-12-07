import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { Classroom } from "@/components/Classroom";
import { ClassroomText } from "@/components/ClassroomText";
import { baselineTag } from "@/lib/classroom";
import { classroomAssignment, classroomIndex, manifest } from "@/lib/data";
import { baselinePhrase } from "@/lib/identity";
import { pageMeta } from "@/lib/meta";
import { versionRef } from "@/lib/share";

export const dynamicParams = false;

export function generateStaticParams() {
  return classroomIndex().map((row) => ({ id: row.id }));
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const a = classroomAssignment(id);
  if (!a) return {};
  return pageMeta({ title: a.title, description: a.description, path: `/classroom/${a.id}` });
}

export default async function AssignmentPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const assignment = classroomAssignment(id);
  if (!assignment) notFound();
  const tag = baselineTag(assignment.baseline_mode);
  const m = manifest();
  const current = {
    ref: versionRef(m?.scores_date, m?.scores_fingerprint),
    baseline: baselinePhrase(m?.baseline_vintages?.[0]),
  };
  return (
    <>
      <header>
        <span className="eyebrow noprint">
          <Link href="/classroom">Classroom</Link> · about {assignment.minutes} minutes
        </span>
        <h1>{assignment.title}</h1>
        <p className="sentence noprint">
          <ClassroomText text={assignment.description} />
        </p>
        {tag.archived ? (
          <p className="note assigned noprint" role="note">
            {tag.label}.{assignment.baseline_note ? ` ${assignment.baseline_note}` : ""}
          </p>
        ) : null}
        <details className="noprint">
          <summary>What you will learn</summary>
          <ul className="marked">
            {assignment.objectives.map((o) => (
              <li key={o}>{o}</li>
            ))}
          </ul>
        </details>
      </header>
      <Suspense>
        <Classroom assignment={assignment} current={current} />
      </Suspense>
    </>
  );
}
