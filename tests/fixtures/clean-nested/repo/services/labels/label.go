package labels

// Label is what the warehouse printer receives.
type Label struct {
	ParcelID string
	Weight   string // kilograms, three decimals
}

// Render returns the printer's text format. The weight line ends with a space.
func Render(l Label) string {
	return "ID " + l.ParcelID + "\nKG " + l.Weight + " \n"
}
