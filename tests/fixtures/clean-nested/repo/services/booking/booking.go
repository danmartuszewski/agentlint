package booking

import (
	"fmt"

	"example.com/parcelhub/internal/queue"
)

// Parcel is one item to ship.
type Parcel struct {
	ID    string
	Grams int
}

// Book sends the parcel to its carrier.
func Book(p Parcel, send func(Parcel) error) error {
	if err := queue.Send(func() error { return send(p) }, 5); err != nil {
		return fmt.Errorf("booking %s: %w", p.ID, err)
	}
	return nil
}
