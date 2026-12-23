package carrier

import (
	"errors"
	"fmt"
	"net/http"
	"time"
)

// ErrBusy means the carrier did not answer and the parcel may be sent again.
var ErrBusy = errors.New("carrier busy")

// WaitReady polls the carrier until it answers or the time is up.
func WaitReady(baseURL string, limit time.Duration) error {
	deadline := time.Now().Add(limit)
	for time.Now().Before(deadline) {
		resp, err := http.Get(baseURL + "/ready")
		if err == nil {
			resp.Body.Close()
			return nil
		}
		time.Sleep(100 * time.Millisecond)
	}
	return fmt.Errorf("waiting for %s: %w", baseURL, ErrBusy)
}
