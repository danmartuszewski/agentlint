.PHONY: test check

test:
	go build -o /tmp/parcelhub-fakecarrier ./cmd/fakecarrier
	/tmp/parcelhub-fakecarrier & pid=$$!; go test ./...; code=$$?; kill $$pid; exit $$code

check:
	scripts/check-imports.sh
