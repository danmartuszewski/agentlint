# invoice-relay

## Commands

- `npm test` runs the unit tests. For one file, use `npm test -- test/retry.test.ts`.
- `npm run typecheck:strict` must pass before you open a pull request.
- `npm run build` writes to `dist/`.

## Database

- Send every query through `src/db/client.ts`. It sets the tenant id that row-level security needs, so queries sent through `pg` directly fail.
- Name migrations `migrations/<timestamp>_<name>.sql`.

## Gateway

- The gateway blocks a resubmitted invoice number for 24 hours. Never retry a `409`; mark the invoice `needs_review` instead.
- The gateway contract is at https://gateway.example/docs/v2/submissions.
- Partner certificates are read from `~/.invoice-relay/certs/`, outside the repository.

## Files and data

- Only `test/**/*.test.ts` is picked up by the test runner. A test placed anywhere else never runs.
- Raw payloads go to the bucket named in `$INVOICE_BUCKET`. Don't write them to local disk, because they contain tax ids.
- `docs/webhooks.md` is planned for the webhook release and doesn't exist yet. Until then, the payload format is defined in `src/webhooks/schema.ts`.
