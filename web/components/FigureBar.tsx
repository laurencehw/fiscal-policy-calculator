/**
 * One bar on a scale that a list's figures share. `to` is the far end of a published range, drawn fainter beyond
 * the near one. The figure beside it says the same in numbers, so a screen reader skips it.
 */
export function FigureBar({ value, to, scale, published }: { value: number; to?: number; scale: number; published?: boolean }) {
  const width = `${Math.max(1, (Math.abs(value) / scale) * 100)}%`;
  const tone = published ? "published" : value > 0 ? "adds" : "reduces";
  return (
    <span className="bartrack" aria-hidden="true">
      {to === undefined ? null : (
        <span className={`bar ${tone} beyond`} style={{ width: `${((Math.abs(to) - Math.abs(value)) / scale) * 100}%` }} />
      )}
      <span className={`bar ${tone}`} style={{ width }} />
    </span>
  );
}
