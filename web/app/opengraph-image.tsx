import { ImageResponse } from "next/og";
import { manifest, preset, presets } from "@/lib/data";
import { HOME_OG_PROPOSAL_IDS, homeOgCard } from "@/lib/ogcard";

export const alt = "Fiscal Policy Calculator";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const INK = "#1b1b1a";
const MUTED = "#5f5c55";
const TRACK = "#efece3";
const RULE = "#d8d3c7";
const COLOR = { adds: "#b14c28", reduces: "#1f5e7a", none: INK } as const;

/** The card a shared link shows: the site's title, live counts, and three scored proposals as horizontal bars. */
export default function OpenGraphImage() {
  const list = presets();
  const byId = new Map(list.map((row) => [row.id, row]));
  const rows = HOME_OG_PROPOSAL_IDS.flatMap((id) => {
    const file = preset(id);
    const info = byId.get(id);
    if (!file || !info) return [];
    return [
      {
        id,
        name: info.name,
        display_name: info.display_name,
        billions: file.conventional.ten_year_deficit_impact,
      },
    ];
  });
  const card = homeOgCard({
    count: list.length,
    window: manifest().budget_windows[0] ?? "FY2026-2035",
    rows,
  });
  const peak = Math.max(1, ...card.bars.map((bar) => Math.abs(bar.billions)));
  const halfTrack = 200;

  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: "#fbfaf6",
          color: INK,
          padding: "52px 72px",
        }}
      >
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ fontSize: 26, color: MUTED, letterSpacing: 1 }}>fiscal.lwilsesamson.com</div>
          <div style={{ fontSize: 70, fontWeight: 700, lineHeight: 1.06, marginTop: 12 }}>{card.title}</div>
          <div style={{ fontSize: 27, color: MUTED, marginTop: 14 }}>{card.subtitle}</div>
        </div>

        <div
          style={{
            display: "flex",
            flexDirection: "column",
            borderTop: `2px solid ${RULE}`,
            paddingTop: 22,
            gap: 18,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
            <div style={{ width: 416, fontSize: 20, color: MUTED }}>Ten-year deficit effect</div>
            <div
              style={{
                width: 420,
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                fontSize: 19,
              }}
            >
              <span style={{ color: COLOR.reduces }}>Reduces deficit</span>
              <span style={{ color: MUTED }}>$0</span>
              <span style={{ color: COLOR.adds }}>Adds to deficit</span>
            </div>
            <div style={{ width: 180 }} />
          </div>

          {card.bars.map((bar) => {
            const px = Math.max(10, Math.round((Math.abs(bar.billions) / peak) * halfTrack));
            return (
              <div key={bar.id} style={{ display: "flex", alignItems: "center", gap: 20 }}>
                <div
                  style={{
                    width: 416,
                    fontSize: 24,
                    fontWeight: 600,
                    lineHeight: 1.2,
                    color: INK,
                  }}
                >
                  {bar.name}
                </div>
                <div
                  style={{
                    width: 420,
                    height: 36,
                    display: "flex",
                    alignItems: "center",
                    background: TRACK,
                  }}
                >
                  <div
                    style={{
                      width: 209,
                      height: "100%",
                      display: "flex",
                      justifyContent: "flex-end",
                      alignItems: "center",
                    }}
                  >
                    {bar.billions < 0 ? (
                      <div style={{ width: px, height: 28, background: COLOR.reduces }} />
                    ) : null}
                  </div>
                  <div style={{ width: 2, height: "100%", background: INK }} />
                  <div
                    style={{
                      width: 209,
                      height: "100%",
                      display: "flex",
                      justifyContent: "flex-start",
                      alignItems: "center",
                    }}
                  >
                    {bar.billions > 0 ? (
                      <div style={{ width: px, height: 28, background: COLOR.adds }} />
                    ) : null}
                  </div>
                </div>
                <div
                  style={{
                    width: 180,
                    display: "flex",
                    justifyContent: "flex-end",
                    fontSize: 28,
                    fontWeight: 700,
                    color: COLOR[bar.tone],
                  }}
                >
                  {bar.figure}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    ),
    size,
  );
}
