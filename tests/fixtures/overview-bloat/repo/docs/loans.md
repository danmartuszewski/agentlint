# Loans

An object must be insured before anyone packs it. The policy doesn't cover damage during packing unless the loan already has the status `insured`, so the order is fixed:

requested, insured, packed, shipped, returned

A loan never goes back a step. Cancel it and create a new one instead.
