---
paths:
  - "modules/**/*.tf"
---

# Modules

- Never rename a resource without a `moved` block. Without one, Terraform deletes the listener and creates it again, which takes the edge down for about ten minutes.
- Give every variable a `validation` block. The staging and production files are edited by hand.
