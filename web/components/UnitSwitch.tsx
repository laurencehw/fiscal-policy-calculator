/** Dollars or percent of GDP, in the same order on every chart that offers both. */
export function UnitSwitch({
  share,
  onChange,
  label = "Units",
}: {
  /** True while the chart shows percent of GDP. */
  share: boolean;
  onChange: (share: boolean) => void;
  label?: string;
}) {
  return (
    <div className="seg" role="group" aria-label={label}>
      <button type="button" aria-pressed={!share} onClick={() => onChange(false)}>
        Dollars
      </button>
      <button type="button" aria-pressed={share} onClick={() => onChange(true)}>
        Percent of GDP
      </button>
    </div>
  );
}
