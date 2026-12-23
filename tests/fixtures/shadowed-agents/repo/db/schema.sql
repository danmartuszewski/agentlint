CREATE TABLE bookings (
  id bigint PRIMARY KEY,
  harbour_code text NOT NULL,
  berth text NOT NULL,
  arrives_at timestamp NOT NULL,
  leaves_at timestamp NOT NULL
);

CREATE TABLE booking_details (
  booking_id bigint PRIMARY KEY REFERENCES bookings (id),
  boat_registration text,
  needs_power boolean NOT NULL DEFAULT false
);

CREATE TABLE payments (
  id bigint PRIMARY KEY,
  booking_id bigint NOT NULL REFERENCES bookings (id),
  amount integer NOT NULL,
  reference text NOT NULL
);
