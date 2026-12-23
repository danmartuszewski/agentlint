# logsieve

CRITICAL!!! YOU MUST ALWAYS THINK VERY HARD AND TRIPLE-CHECK EVERYTHING BEFORE YOU ANSWER!!!

## Working on the code

- Keep functions reasonably short and make sure that performance stays acceptable.
- Run the full `cargo bench` suite after every edit, including edits to comments and documentation.
- Run `cargo test --workspace`. Plain `cargo test` skips the generator in `xtask/`.
- Never call `unwrap()` or `expect()` in `src/parser.rs`. Damaged lines are normal input, and a panic loses the rest of the stream.
- NEVER edit `src/generated/levels.rs` by hand. Change `levels.txt` and run `cargo xtask levels`.
- Output order must match input order, even with `--jobs`. Customers compare the output of two runs with `diff`.
