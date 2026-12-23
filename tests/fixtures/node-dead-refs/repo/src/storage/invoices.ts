import { withTenant } from "./client.js";

export type InvoiceStatus = "queued" | "accepted" | "needs_review";

export function setStatus(tenantId: string, invoiceId: string, status: InvoiceStatus) {
  return withTenant(tenantId, (client) =>
    client.query("UPDATE invoices SET status = $1 WHERE id = $2", [status, invoiceId]),
  );
}
