"use client";

import { useEffect, useMemo, useState, type MouseEvent } from "react";
import {
  estimatesQueryString,
  parseEstimatesQuery,
  type EstimatesFilterState,
  type FilterOption,
} from "@/lib/estimatesIndex";

function applyFilterToDom(listId: string, filter: EstimatesFilterState): number {
  const container = document.getElementById(listId);
  if (!container) return 0;
  const sections = container.querySelectorAll<HTMLElement>("section[data-estimate-proposal]");
  let visible = 0;
  for (const section of sections) {
    const orgs = (section.dataset.orgs ?? "").split(" ").filter(Boolean);
    const reasons = (section.dataset.reasons ?? "").split(" ").filter(Boolean);
    const matchesOrg = filter.org === null || orgs.includes(filter.org);
    const matchesReason = filter.reason === null || reasons.includes(filter.reason);
    const matches = matchesOrg && matchesReason;
    section.hidden = !matches;
    if (matches) visible += 1;
  }
  return visible;
}

/** URL-synced filter chips for /estimates. Without JavaScript, every proposal remains visible. */
export function EstimatesFilter({
  organizations,
  reasons,
  total,
  listId,
}: {
  organizations: FilterOption[];
  reasons: FilterOption[];
  total: number;
  listId: string;
}) {
  const [filter, setFilter] = useState<EstimatesFilterState>({ org: null, reason: null });
  const [shown, setShown] = useState<number>(total);

  const validOrgs = useMemo(() => new Set(organizations.map((item) => item.code)), [organizations]);
  const validReasons = useMemo(() => new Set(reasons.map((item) => item.code)), [reasons]);

  useEffect(() => {
    const syncFromUrl = () => {
      const parsed = parseEstimatesQuery(window.location.search);
      const clean: EstimatesFilterState = {
        org: parsed.org && validOrgs.has(parsed.org) ? parsed.org : null,
        reason: parsed.reason && validReasons.has(parsed.reason) ? parsed.reason : null,
      };
      setFilter(clean);
      setShown(applyFilterToDom(listId, clean));
    };
    syncFromUrl();
    window.addEventListener("popstate", syncFromUrl);
    return () => window.removeEventListener("popstate", syncFromUrl);
  }, [listId, validOrgs, validReasons]);

  function select(event: MouseEvent<HTMLAnchorElement>, next: EstimatesFilterState) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) {
      return;
    }
    event.preventDefault();
    setFilter(next);
    setShown(applyFilterToDom(listId, next));
    window.history.replaceState(null, "", `/estimates${estimatesQueryString(next)}`);
  }

  return (
    <div className="estfilter">
      <div className="estfiltergroup">
        <span className="estfilterlabel">Organization</span>
        <div className="estchips" role="group" aria-label="Organization">
          <a
            href={`/estimates${estimatesQueryString({ org: null, reason: filter.reason })}`}
            aria-current={filter.org === null ? "true" : undefined}
            onClick={(event) => select(event, { org: null, reason: filter.reason })}
          >
            All
          </a>
          {organizations.map((item) => {
            const next = { org: item.code, reason: filter.reason };
            return (
              <a
                key={item.code}
                href={`/estimates${estimatesQueryString(next)}`}
                aria-current={filter.org === item.code ? "true" : undefined}
                onClick={(event) => select(event, next)}
              >
                {item.label}
              </a>
            );
          })}
        </div>
      </div>

      {reasons.length > 0 ? (
        <div className="estfiltergroup">
          <span className="estfilterlabel">Reason it differs</span>
          <div className="estchips" role="group" aria-label="Reason it differs">
            <a
              href={`/estimates${estimatesQueryString({ org: filter.org, reason: null })}`}
              aria-current={filter.reason === null ? "true" : undefined}
              onClick={(event) => select(event, { org: filter.org, reason: null })}
            >
              All
            </a>
            {reasons.map((item) => {
              const next = { org: filter.org, reason: item.code };
              return (
                <a
                  key={item.code}
                  href={`/estimates${estimatesQueryString(next)}`}
                  aria-current={filter.reason === item.code ? "true" : undefined}
                  onClick={(event) => select(event, next)}
                >
                  {item.label}
                </a>
              );
            })}
          </div>
        </div>
      ) : null}

      <p className="note" role="status" aria-live="polite">
        Showing {shown} of {total} {total === 1 ? "proposal" : "proposals"}.
        {shown === 0 ? " No proposal matches both filters." : ""}
      </p>
    </div>
  );
}
