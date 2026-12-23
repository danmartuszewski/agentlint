import { homedir } from "node:os";
import { join } from "node:path";

export function certificatePath(partner: string): string {
  return join(homedir(), ".invoice-relay", "certs", `${partner}.pem`);
}
