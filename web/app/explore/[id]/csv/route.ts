import { preset, presets, yearCsv } from "@/lib/data";
import { scoredAgainst } from "@/lib/lawStatus";

export const dynamic = "force-static";

export function generateStaticParams() {
  return presets().map((info) => ({ id: info.id }));
}

export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const file = preset(id);
  if (!file) return new Response("Not found", { status: 404 });
  const measured = scoredAgainst(presets().find((info) => info.id === id)?.status);
  return new Response(yearCsv(file.conventional, file.dynamic, measured), {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": `attachment; filename="${id}.csv"`,
    },
  });
}
