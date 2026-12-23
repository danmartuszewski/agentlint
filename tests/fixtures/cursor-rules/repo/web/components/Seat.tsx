import { seatColours } from "../theme";

type Props = {
  id: string;
  state: keyof typeof seatColours;
  onSelect: (id: string) => void;
};

export function Seat({ id, state, onSelect }: Props) {
  return (
    <button
      type="button"
      aria-label={`Seat ${id}, ${state}`}
      aria-pressed={state === "selected"}
      disabled={state === "taken"}
      style={{ background: seatColours[state] }}
      onClick={() => onSelect(id)}
    />
  );
}
