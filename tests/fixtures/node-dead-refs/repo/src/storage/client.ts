import pg from "pg";

const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });

/** Runs `work` on a connection that is limited to one tenant by row-level security. */
export async function withTenant<T>(
  tenantId: string,
  work: (client: pg.PoolClient) => Promise<T>,
): Promise<T> {
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    await client.query("SELECT set_config('app.tenant_id', $1, true)", [tenantId]);
    const result = await work(client);
    await client.query("COMMIT");
    return result;
  } catch (error) {
    await client.query("ROLLBACK");
    throw error;
  } finally {
    client.release();
  }
}
