const ROWS = "ABCDEFGHJKLMNPQRSTUVWXYZ";

/** Position of a row, counted from the stage. Rows I and O don't exist. */
export function rowIndex(row: string): number {
  const index = ROWS.indexOf(row);
  if (index < 0) throw new Error(`Unknown row: ${row}`);
  return index;
}
