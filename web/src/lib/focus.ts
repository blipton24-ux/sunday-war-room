/**
 * Where Tab should put focus to stay inside a sheet: `items` are its focusable controls in order.
 * Null leaves the key to the browser.
 */
export function tabTarget<T>(items: readonly T[], active: unknown, sheet: unknown, shift: boolean): T | null {
  const [first, last] = [items[0], items[items.length - 1]];
  if (first === undefined || last === undefined) return null;
  if (active !== sheet && !items.includes(active as T)) return shift ? last : first; // focus was lost
  if (shift) return active === first || active === sheet ? last : null;
  return active === last ? first : null;
}
