import type { Metadata } from "next";
import { pageMeta } from "@/lib/meta";
import { LabBody } from "./LabBody";

export const metadata: Metadata = pageMeta({
  title: "Score a proposal in 15 minutes",
  description:
    "A short walkthrough of how a budget score is built, checked against published estimates, and quoted, using this calculator's current figures.",
  path: "/classroom/lab",
});

export default function ClassroomLabPage() {
  return <LabBody />;
}
