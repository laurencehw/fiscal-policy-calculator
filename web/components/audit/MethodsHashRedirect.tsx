"use client";

import { useEffect } from "react";
import { auditHashTarget } from "@/lib/audit";

/** Redirects old /methods#sealed and /methods#bench-<id> links to /audit with the same hash. */
export function MethodsHashRedirect() {
  useEffect(() => {
    const target = auditHashTarget(window.location.hash);
    if (target) window.location.replace(target);
  }, []);
  return null;
}
