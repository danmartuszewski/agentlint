# harbour-bookings

- Run the specs with `bin/rspec`. It loads the time zone fixtures; plain `rspec` fails around midnight.
- Booking times are stored in the harbour's local time, not UTC. Convert them with `HarbourTime.to_utc` in `lib/harbour_time.rb`.
- Don't add columns to the `bookings` table. The harbour master's system copies it by column position. New fields go in `booking_details`.
- Open a console with `bin/sandbox-console`. It rolls back every change on exit.
- Guests' boat registration numbers are personal data. Don't print them in logs or test output.
