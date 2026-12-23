package labels

import (
	"os"
	"testing"
)

func TestRenderMatchesPrinterFormat(t *testing.T) {
	want, err := os.ReadFile("testdata/basic.txt")
	if err != nil {
		t.Fatal(err)
	}
	if got := Render(Label{ParcelID: "P-100", Weight: "1.250"}); got != string(want) {
		t.Fatalf("got %q, want %q", got, want)
	}
}
