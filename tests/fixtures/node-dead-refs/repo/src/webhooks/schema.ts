/** Body of the webhook sent to a partner when an invoice changes status. */
export interface WebhookPayload {
  invoiceId: string;
  status: "accepted" | "needs_review";
  changedAt: string;
}
