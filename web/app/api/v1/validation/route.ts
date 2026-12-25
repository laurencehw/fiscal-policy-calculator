// GET /api/v1/validation: the averages for each group of checks, from the latest snapshot.
import { json, notFound } from "@/lib/apiResponse";
import { snapshotFile, snapshotIndex } from "@/lib/data";
import { API_BASE, latestEntry, provenance, validationSummary } from "@/lib/research";
import { siteUrl } from "@/lib/site";

export const dynamic = "force-static";

export function GET() {
  const entry = latestEntry(snapshotIndex());
  if (!entry) return notFound("No snapshot has been exported yet.");
  const { data } = snapshotFile(entry);
  const site = siteUrl();
  return json({
    ...provenance(data, site),
    note: "Report each group separately. out_of_sample holds the option checks. They were registered before they were first scored, but later fixes studied where they missed, so they are a practice set and not a blind test. reconstruction holds the real-policy checks. fitted rows are set from existing figures for the policy, so their gaps are not a test. sealed, when present, holds the blind tests, which are never pooled with the others.",
    links: { rows: `${site}${API_BASE}/validation/rows` },
    validation: validationSummary(data),
  });
}
