package main

import (
	"os/exec"
	"path/filepath"
	"runtime"
	"testing"
)

func TestSplitCommand(t *testing.T) {
	got, err := splitCommand(`npx -y @modelcontextprotocol/server-pdf --flag "a b" 'c d'`)
	if err != nil {
		t.Fatal(err)
	}
	want := []string{"npx", "-y", "@modelcontextprotocol/server-pdf", "--flag", "a b", "c d"}
	if len(got) != len(want) {
		t.Fatalf("got %q want %q", got, want)
	}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("arg %d: got %q want %q", i, got[i], want[i])
		}
	}
	if _, err := splitCommand(`echo "unclosed`); err == nil {
		t.Fatal("expected error for unclosed quote")
	}
}

func TestDisplayAddr(t *testing.T) {
	if got := displayAddr("0.0.0.0", 3001); got != "*:3001" {
		t.Fatalf("got %q", got)
	}
	if got := displayAddr("::", 3333); got != "*:3333" {
		t.Fatalf("got %q", got)
	}
	if got := displayAddr("127.0.0.1", 3333); got != "127.0.0.1:3333" {
		t.Fatalf("got %q", got)
	}
}

// TestRunCheckFakeServer runs the whole probe pipeline against a deliberately
// sloppy fake server and asserts the schema + negative findings come back.
func TestRunCheckFakeServer(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("fake server test uses python3; run it on unix CI")
	}
	if _, err := exec.LookPath("python3"); err != nil {
		t.Skip("python3 not available")
	}
	script, err := filepath.Abs("testdata/fake_mcp.py")
	if err != nil {
		t.Fatal(err)
	}
	rep := RunCheck(Options{
		Name:      "fake",
		Command:   "python3 " + script,
		Timeout:   10,
		Transport: false,
	}, nil)
	if rep.Verdict != "findings" {
		t.Fatalf("verdict = %q, want findings (error=%q)", rep.Verdict, rep.Error)
	}
	if rep.Server["name"] != "fake-test-server" {
		t.Fatalf("serverInfo.name = %v", rep.Server["name"])
	}
	if rep.ToolCount != 2 {
		t.Fatalf("tool count = %d, want 2", rep.ToolCount)
	}
	ids := map[string]int{}
	for _, f := range rep.Findings {
		ids[f.ID]++
	}
	for _, want := range []string{"schema.tool_name", "schema.input_schema", "schema.description"} {
		if ids[want] == 0 {
			t.Errorf("missing finding %s (got %v)", want, ids)
		}
	}
	if ids["protocol.unknown_tool_success"] != 0 {
		t.Errorf("unknown tool should be an error, not a success")
	}
	if len(rep.Steps) < 5 {
		t.Errorf("expected at least 5 steps, got %d", len(rep.Steps))
	}
	if !rep.AliveAtEnd {
		t.Errorf("fake server should still be alive at end")
	}
}
