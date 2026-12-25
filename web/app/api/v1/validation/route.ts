// GET /api/v1/validation: the validation tiers and sealed checks, from the latest snapshot.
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
    note: "Report the tiers separately. The pre-registered rows were registered before they were first scored, but later fixes studied where they missed, so that tier is closer to a development set than to a sealed test. Calibrated rows are set from existing figures for the policy, so their gaps are not a test. When present, the sealed checks are a separate tier and are never pooled with the others.",
    links: { rows: `${site}${API_BASE}/validation/rows` },
    validation: validationSummary(data),
  });
}
