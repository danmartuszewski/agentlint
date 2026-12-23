# clinic-intake

- Run `./gradlew test` before you finish a change. `./gradlew integrationTest` needs Docker, so run it only after changes in `src/main/kotlin/clinic/store/`.
- Never commit secrets, tokens or credentials.
- Don't log patient names, dates of birth or insurance numbers, not even at debug level. Log the intake id.
- Don't delete, skip or weaken a failing test to get a green build. Fix the cause, or say that the test still fails.
- Ask before you change anything in `src/main/kotlin/clinic/consent/`. The data protection officer has to approve it first.
- Use only invented patients in tests. Take them from `src/test/kotlin/clinic/People.kt`.
- `./gradlew purgeIntake` deletes forms for good. It refuses to start without a ticket number; ask for one, never make one up.
