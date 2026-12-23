export function payloadKey(tenantId: string, invoiceId: string): string {
  const bucket = process.env.INVOICE_BUCKET;
  if (!bucket) throw new Error("INVOICE_BUCKET is not set");
  return `${bucket}/${tenantId}/${invoiceId}.xml`;
}
