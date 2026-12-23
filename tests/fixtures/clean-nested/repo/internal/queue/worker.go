package queue

import (
	"errors"

	"example.com/parcelhub/internal/carrier"
)

// Send tries to hand over a parcel and gives up on errors that a retry can't fix.
func Send(send func() error, attempts int) error {
	var err error
	for range attempts {
		err = send()
		if err == nil || !errors.Is(err, carrier.ErrBusy) {
			return err
		}
	}
	return err
}
