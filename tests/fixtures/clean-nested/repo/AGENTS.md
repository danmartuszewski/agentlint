# parcel-hub

- Run the tests with `make test`. It starts the fake carrier first; with plain `go test ./...` the carrier tests wait for it and time out.
- Weights are whole grams everywhere. Only `internal/carrier/convert.go` converts them, for carriers that want kilograms.
- Wrap errors with `%w`. The retry loop in `internal/queue/worker.go` uses `errors.Is` to decide whether to retry, so an unwrapped error drops the parcel.
- Code in `internal/` must not import from `services/`. `scripts/check-imports.sh` enforces this in CI.
