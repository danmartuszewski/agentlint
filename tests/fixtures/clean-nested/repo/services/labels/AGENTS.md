# Labels

- Exception to the root rule on weights: in this directory a weight is a string in kilograms with three decimals. The printer firmware prints the value exactly as it receives it.
- The files in `services/labels/testdata/` are compared byte for byte, including the trailing space on the weight line. Turn off trim-on-save before editing them.
