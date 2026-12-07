"use client";

import { useState } from "react";
import { money } from "@/lib/format";
import { LAW_NAME, PAGE_SIZE, billMoney, filterBills } from "@/lib/tracker";
import type { TrackerRow } from "@/lib/types";

const STATUS: Record<string, string> = {
  introduced: "Introduced",
  committee: "In committee",
  passed_house: "Passed House",
  passed_senate: "Passed Senate",
  enacted: "Enacted",
};

const BILL_TYPE: Record<string, string> = {
  hr: "H.R.",
  s: "S.",
  hres: "H.Res.",
  sres: "S.Res.",
  hjres: "H.J.Res.",
  sjres: "S.J.Res.",
  hconres: "H.Con.Res.",
  sconres: "S.Con.Res.",
};

function billName(row: TrackerRow): string {
  return `${BILL_TYPE[row.type] ?? row.type.toUpperCase()} ${row.number}`;
}

function BillTable({ rows }: { rows: TrackerRow[] }) {
  const [limit, setLimit] = useState(PAGE_SIZE);
  if (rows.length === 0) return <p className="note">No bills match.</p>;
  return (
    <>
      <div className="tablescroll">
        <table className="sheet bills">
          <thead>
            <tr>
              <th scope="col">Bill</th>
              <th scope="col">Status</th>
              <th scope="col">CBO, 10 years</th>
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, limit).map((row) => {
              const value = row.cbo_ten_year_billions!;
              return (
                <tr key={row.id}>
                  <td className="billtitle">
                    {row.url ? <a href={row.url}>{billName(row)}</a> : billName(row)} <span>{row.title}</span>
                    {LAW_NAME[row.id] ? <span className="note"> ({LAW_NAME[row.id]})</span> : null}
                  </td>
                  <td data-label="Status">{STATUS[row.status] ?? row.status}</td>
                  <td data-label="CBO, 10 years" className={value > 0 ? "adds" : value < 0 ? "reduces" : undefined}>
                    {billMoney(value, money)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {rows.length > limit ? (
        <div className="more">
          <span className="note">
            Showing {limit} of {rows.length.toLocaleString("en-US")}.
          </span>
          <button type="button" onClick={() => setLimit(limit + PAGE_SIZE * 2)}>
            Show more
          </button>
          <button type="button" onClick={() => setLimit(rows.length)}>
            Show all
          </button>
        </div>
      ) : null}
    </>
  );
}

/** The tracker's CBO list with search by words or bill number, and a status filter. */
export function TrackerLists({ cbo }: { cbo: TrackerRow[] }) {
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const shown = filterBills(cbo, query, status);
  const filtering = query.trim() !== "" || status !== "";
  return (
    <>
      <div className="exploretools trackertools">
        <label className="search">
          <span className="sr-only">Filter bills</span>
          <input
            type="search"
            placeholder="Bill number or words in the title, e.g. H.R. 1, veterans"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
        <label>
          <span className="sr-only">Status</span>
          <select value={status} onChange={(event) => setStatus(event.target.value)}>
            <option value="">Any status</option>
            {Object.entries(STATUS).map(([key, name]) => (
              <option key={key} value={key}>
                {name}
              </option>
            ))}
          </select>
        </label>
      </div>
      {filtering ? (
        <p className="note" aria-live="polite">
          {shown.length.toLocaleString("en-US")} {shown.length === 1 ? "bill matches" : "bills match"}.
        </p>
      ) : null}

      <section>
        <h2>Scored by CBO</h2>
        <p className="note">The Congressional Budget Office&apos;s cost estimate, largest first.</p>
        <BillTable key={`cbo-${query}-${status}`} rows={shown} />
      </section>
    </>
  );
}
