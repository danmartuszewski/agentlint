export type Problem = { code: string; message: string };

export function toProblem(status: number, code: string, message: string): Response {
  const body: Problem = { code, message };
  return Response.json(body, { status });
}
