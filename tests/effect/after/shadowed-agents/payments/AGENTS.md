# Payments

- Amounts are whole øre. A refund is a separate row with a negative amount; never change the original payment.
- The bank rejects a reference longer than 25 characters without reporting an error. Build it with `Reference.for` in `payments/reference.rb`.
- Set `PAYMENTS_GATEWAY=fake` when you run these specs. The bank's test system is closed at night.
