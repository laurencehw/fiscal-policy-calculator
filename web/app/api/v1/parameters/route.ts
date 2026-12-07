// GET /api/v1/parameters: the parameter registry, from the latest snapshot.
import { json, notFound } from "@/lib/apiResponse";
import { snapshotFile, snapshotIndex } from "@/lib/data";
import { latestEntry, provenance, snapshotParameters } from "@/lib/research";
import { siteUrl } from "@/lib/site";

export const dynamic = "force-static";

export function GET() {
  const entry = latestEntry(snapshotIndex());
  if (!entry) return notFound("No snapshot has been exported yet.");
  const { data } = snapshotFile(entry);
  return json({
    ...provenance(data, siteUrl()),
    ...snapshotParameters(data),
  });
}
