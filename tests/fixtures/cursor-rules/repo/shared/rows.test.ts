import { expect, test } from "vitest";
import { rowIndex } from "./rows";

test("row J follows row H", () => {
  expect(rowIndex("J") - rowIndex("H")).toBe(1);
});
