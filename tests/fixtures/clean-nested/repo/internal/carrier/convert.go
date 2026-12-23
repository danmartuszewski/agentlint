package carrier

import "fmt"

// Kilograms formats a weight in grams for carriers that want kilograms.
func Kilograms(grams int) string {
	return fmt.Sprintf("%d.%03d", grams/1000, grams%1000)
}
