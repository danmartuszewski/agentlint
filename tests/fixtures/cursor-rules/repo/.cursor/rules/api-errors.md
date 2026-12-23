# API errors

- Return every error in `server/api/` through `toProblem()` from `server/api/problem.ts`. The mobile app crashes on any other error shape.
- A sold seat is a `409` with the code `seat_taken`, never a `400`. The app only offers other seats after a `409`.
