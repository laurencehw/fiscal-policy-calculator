"use client";
// The home page's one control: swap the second proposal in the live compare.
// A plain GET form, so it works without JavaScript; with it, changing the
// select submits straight away and the Show button is not drawn.

import { useEffect, useState } from "react";

export type HomeSwapOption = { id: string; label: string; group: string };

export function HomeSwap({ first, second, options }: { first: string; second: string; options: HomeSwapOption[] }) {
  const [scripted, setScripted] = useState(false);
  useEffect(() => setScripted(true), []);
  const shown = options.filter((option) => option.id !== first);
  // Group by tier so each option is just its name; the group heading says the tier once.
  const groups = [...new Set(shown.map((option) => option.group))];
  return (
    <form className="homeswap" method="get" action="/#example">
      <label>
        <span>Compare with</span>
        <select name="vs" defaultValue={second} onChange={(event) => event.currentTarget.form?.requestSubmit()}>
          {groups.map((group) => (
            <optgroup key={group} label={group}>
              {shown
                .filter((option) => option.group === group)
                .map((option) => (
                  <option key={option.id} value={option.id}>
                    {option.label}
                  </option>
                ))}
            </optgroup>
          ))}
        </select>
      </label>
      {scripted ? null : <button type="submit">Show</button>}
    </form>
  );
}
