import { expect, test } from "vitest";
import { nextStep } from "../src/gateway/retry.js";

test("a duplicate invoice number is never retried", () => {
  expect(nextStep(409)).toEqual({ retry: false, status: "needs_review" });
});

test("a gateway outage is retried", () => {
  expect(nextStep(503)).toEqual({ retry: true });
});
