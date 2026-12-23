package carrier

import (
	"testing"
	"time"
)

func TestCarrierIsReady(t *testing.T) {
	if err := WaitReady("http://127.0.0.1:18080", 30*time.Second); err != nil {
		t.Fatal(err)
	}
}

func TestKilograms(t *testing.T) {
	if got := Kilograms(1250); got != "1.250" {
		t.Fatalf("got %s", got)
	}
}
