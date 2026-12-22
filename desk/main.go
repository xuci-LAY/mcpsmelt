// mcpsmelt desk — a local, offline "MCP server check-up bench".
//
// One binary, zero dependencies: it serves an embedded web UI on 127.0.0.1 and
// runs the same evidence-first probes as mcpsmelt's check.py, without ever
// calling a tool (0 side effects).
package main

import (
	"crypto/rand"
	_ "embed"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"net"
	"net/http"
	"os/exec"
	"runtime"
	"strings"
	"sync"
	"time"
)

const version = "0.1.0"

//go:embed web/index.html
var indexHTML []byte

type Job struct {
	ID      string  `json:"id"`
	Status  string  `json:"status"` // running | done
	Steps   []Step  `json:"steps"`
	Result  *Report `json:"result,omitempty"`
	Err     string  `json:"error,omitempty"`
	created time.Time
}

var (
	mu   sync.Mutex
	jobs = map[string]*Job{}
)

func newID() string {
	b := make([]byte, 8)
	_, _ = rand.Read(b)
	return hex.EncodeToString(b)
}

func writeJSON(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(v)
}

func main() {
	port := flag.Int("port", 0, "port to listen on (0 = pick a free one)")
	noOpen := flag.Bool("no-open", false, "do not open the browser")
	flag.Parse()

	ln, err := net.Listen("tcp", fmt.Sprintf("127.0.0.1:%d", *port))
	if err != nil {
		log.Fatalf("listen: %v", err)
	}
	addr := ln.Addr().(*net.TCPAddr)
	url := fmt.Sprintf("http://127.0.0.1:%d/", addr.Port)

	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/" {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		_, _ = w.Write(indexHTML)
	})
	mux.HandleFunc("/api/health", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, 200, map[string]any{"ok": true, "version": version})
	})
	mux.HandleFunc("/api/jobs", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" {
			writeJSON(w, 405, map[string]any{"error": "POST only"})
			return
		}
		var o Options
		if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1<<20)).Decode(&o); err != nil {
			writeJSON(w, 400, map[string]any{"error": "bad json: " + err.Error()})
			return
		}
		o.Command = strings.TrimSpace(o.Command)
		if o.Command == "" {
			writeJSON(w, 400, map[string]any{"error": "command is required"})
			return
		}
		if o.Timeout <= 0 || o.Timeout > 300 {
			o.Timeout = 45
		}
		if o.Name == "" {
			o.Name = "target"
		}
		j := &Job{ID: newID(), Status: "running", Steps: []Step{}, created: time.Now()}
		mu.Lock()
		// keep the map small in a long-lived window
		if len(jobs) > 50 {
			for k, v := range jobs {
				if v.Status == "done" {
					delete(jobs, k)
					break
				}
			}
		}
		jobs[j.ID] = j
		mu.Unlock()

		go func() {
			rep := RunCheck(o, func(s Step) {
				mu.Lock()
				j.Steps = append(j.Steps, s)
				mu.Unlock()
			})
			mu.Lock()
			j.Result = rep
			j.Status = "done"
			mu.Unlock()
		}()
		writeJSON(w, 200, map[string]any{"id": j.ID})
	})
	mux.HandleFunc("/api/jobs/", func(w http.ResponseWriter, r *http.Request) {
		id := strings.TrimPrefix(r.URL.Path, "/api/jobs/")
		mu.Lock()
		j, ok := jobs[id]
		var cp Job
		if ok {
			cp = *j
			cp.Steps = append([]Step(nil), j.Steps...)
		}
		mu.Unlock()
		if !ok {
			writeJSON(w, 404, map[string]any{"error": "no such job"})
			return
		}
		writeJSON(w, 200, &cp)
	})

	srv := &http.Server{Handler: mux, ReadHeaderTimeout: 5 * time.Second}
	fmt.Printf("mcpsmelt desk %s\n%s\n", version, url)
	if !*noOpen {
		openBrowser(url)
	}
	if err := srv.Serve(ln); err != nil && err != http.ErrServerClosed {
		log.Fatal(err)
	}
}

func openBrowser(url string) {
	var cmd *exec.Cmd
	switch runtime.GOOS {
	case "windows":
		cmd = exec.Command("rundll32", "url.dll,FileProtocolHandler", url)
	case "darwin":
		cmd = exec.Command("open", url)
	default:
		cmd = exec.Command("xdg-open", url)
	}
	_ = cmd.Start()
}
