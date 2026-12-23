import { toProblem } from "./problem";

export async function reserve(seatId: string, taken: Set<string>): Promise<Response> {
  if (taken.has(seatId)) return toProblem(409, "seat_taken", `${seatId} is already sold`);
  taken.add(seatId);
  return Response.json({ seatId });
}
