import type { InvoiceStatus } from "../storage/invoices.js";

export type NextStep = { retry: true } | { retry: false; status: InvoiceStatus };

export function nextStep(httpStatus: number): NextStep {
  if (httpStatus === 409) return { retry: false, status: "needs_review" };
  if (httpStatus >= 500 || httpStatus === 429) return { retry: true };
  if (httpStatus >= 400) return { retry: false, status: "needs_review" };
  return { retry: false, status: "accepted" };
}
