// Command go-smoke is the Go leg of the cross-language JCS smoke test (P00.2 step 3.5).
//
// It reads a JSON file holding an array of documents, canonicalizes each element with the
// pinned upstream implementation (github.com/cyberphone/json-canonicalization, package
// webpki.org/jsoncanonicalizer) and prints one canonical serialization per line.
//
// Each element is passed to Transform as the original raw JSON text (json.RawMessage) so that
// the Go leg canonicalizes exactly the bytes that were pinned in the fixture, with no
// intermediate re-serialization.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"

	jsoncanonicalizer "github.com/cyberphone/json-canonicalization/go/src/webpki.org/jsoncanonicalizer"
)

func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "usage: go-smoke <fixture.json>")
		os.Exit(2)
	}
	if err := run(os.Args[1]); err != nil {
		fmt.Fprintln(os.Stderr, "smoke:", err)
		os.Exit(1)
	}
}

func run(path string) error {
	raw, err := os.ReadFile(path)
	if err != nil {
		return err
	}
	var docs []json.RawMessage
	if err := json.Unmarshal(raw, &docs); err != nil {
		return fmt.Errorf("fixture is not a JSON array: %w", err)
	}
	out := bufio.NewWriter(os.Stdout)
	for i, doc := range docs {
		canonical, err := jsoncanonicalizer.Transform(doc)
		if err != nil {
			return fmt.Errorf("document %d: %w", i, err)
		}
		if _, err := out.Write(canonical); err != nil {
			return err
		}
		if err := out.WriteByte('\n'); err != nil {
			return err
		}
	}
	return out.Flush()
}
