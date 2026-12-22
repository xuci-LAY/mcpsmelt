package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"runtime"
	"strings"
	"sync"
	"time"
)

// McpError is a protocol or transport failure while talking to a server.
type McpError struct{ Msg string }

func (e *McpError) Error() string { return e.Msg }

// splitCommand splits a command line like a POSIX shell would for quotes,
// without expansion. Good enough for `npx -y pkg@1.2 --flag "a b"`.
func splitCommand(s string) ([]string, error) {
	var out []string
	var cur strings.Builder
	var quote rune
	has := false
	esc := false
	for _, r := range s {
		if esc {
			cur.WriteRune(r)
			has = true
			esc = false
			continue
		}
		if r == '\\' && quote != '\'' && runtime.GOOS != "windows" {
			esc = true
			continue
		}
		if quote != 0 {
			if r == quote {
				quote = 0
			} else {
				cur.WriteRune(r)
			}
			continue
		}
		switch r {
		case '\'', '"':
			quote = r
			has = true
		case ' ', '\t', '\n', '\r':
			if has || cur.Len() > 0 {
				out = append(out, cur.String())
				cur.Reset()
				has = false
			}
		default:
			cur.WriteRune(r)
		}
	}
	if quote != 0 {
		return nil, errors.New("unclosed quote in command")
	}
	if has || cur.Len() > 0 {
		out = append(out, cur.String())
	}
	if len(out) == 0 {
		return nil, errors.New("empty command")
	}
	return out, nil
}

// StdioClient is a dependency-free MCP client over newline-delimited stdio.
// Every byte sent or received is kept in Raw so a finding can be replayed.
type StdioClient struct {
	cmdline string
	env     []string
	dir     string
	timeout time.Duration

	cmd    *execCmd
	exited chan struct{}
	stdin  io.WriteCloser
	msgs   chan map[string]any
	done   chan struct{}
	rawMu  sync.Mutex
	raw    []RawLine
	stderr []string
	errMu  sync.Mutex

	nextID int
	closed bool

	InitResult map[string]any
}

type execCmd = exec.Cmd

type RawLine struct {
	Dir  string `json:"dir"`
	Line string `json:"line"`
}

func NewStdioClient(cmdline string, timeout time.Duration, dir string) *StdioClient {
	return &StdioClient{
		exited:  make(chan struct{}),
		cmdline: cmdline,
		env:     os.Environ(),
		dir:     dir,
		timeout: timeout,
		msgs:    make(chan map[string]any, 256),
		done:    make(chan struct{}),
	}
}

func (c *StdioClient) logRaw(dir, line string) {
	c.rawMu.Lock()
	c.raw = append(c.raw, RawLine{Dir: dir, Line: line})
	c.rawMu.Unlock()
}

func (c *StdioClient) Start() error {
	var cmd *exec.Cmd
	if runtime.GOOS == "windows" {
		cmd = exec.Command("cmd", "/c", c.cmdline)
	} else {
		parts, err := splitCommand(c.cmdline)
		if err != nil {
			return err
		}
		cmd = exec.Command(parts[0], parts[1:]...)
	}
	cmd.Env = c.env
	cmd.Dir = c.dir
	setProcAttrs(cmd)
	stdin, err := cmd.StdinPipe()
	if err != nil {
		return err
	}
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		return err
	}
	stderr, err := cmd.StderrPipe()
	if err != nil {
		return err
	}
	if err := cmd.Start(); err != nil {
		return fmt.Errorf("spawn: %w", err)
	}
	c.cmd = cmd
	c.stdin = stdin

	go func() {
		sc := bufio.NewScanner(stdout)
		sc.Buffer(make([]byte, 64*1024), 8*1024*1024)
		for sc.Scan() {
			line := strings.TrimSpace(sc.Text())
			if line == "" {
				continue
			}
			c.logRaw("recv", line)
			var m map[string]any
			if err := json.Unmarshal([]byte(line), &m); err != nil {
				c.msgs <- map[string]any{"__unparsed__": line}
				continue
			}
			select {
			case c.msgs <- m:
			case <-c.done:
				return
			}
		}
	}()
	go func() {
		sc := bufio.NewScanner(stderr)
		sc.Buffer(make([]byte, 64*1024), 2*1024*1024)
		for sc.Scan() {
			line := strings.TrimRight(sc.Text(), " \t\r")
			c.errMu.Lock()
			if len(c.stderr) > 400 {
				c.stderr = c.stderr[len(c.stderr)-400:]
			}
			c.stderr = append(c.stderr, line)
			c.errMu.Unlock()
			c.logRaw("stderr", line)
		}
	}()
	go func() {
		_ = cmd.Wait()
		close(c.exited)
	}()
	return nil
}

func (c *StdioClient) Alive() bool {
	if c.cmd == nil || c.cmd.Process == nil {
		return false
	}
	select {
	case <-c.exited:
		return false
	default:
		return true
	}
}

func (c *StdioClient) StderrTail(n int) []string {
	c.errMu.Lock()
	defer c.errMu.Unlock()
	if len(c.stderr) <= n {
		out := make([]string, len(c.stderr))
		copy(out, c.stderr)
		return out
	}
	out := make([]string, n)
	copy(out, c.stderr[len(c.stderr)-n:])
	return out
}

func (c *StdioClient) RawTrace() []RawLine {
	c.rawMu.Lock()
	defer c.rawMu.Unlock()
	out := make([]RawLine, len(c.raw))
	copy(out, c.raw)
	return out
}

func (c *StdioClient) send(obj map[string]any) error {
	b, err := json.Marshal(obj)
	if err != nil {
		return err
	}
	line := string(b)
	c.logRaw("send", line)
	if _, err := io.WriteString(c.stdin, line+"\n"); err != nil {
		return fmt.Errorf("write: %w", err)
	}
	return nil
}

// Request sends a JSON-RPC request and waits for its reply.
func (c *StdioClient) Request(method string, params map[string]any, timeout time.Duration) (map[string]any, error) {
	if params == nil {
		params = map[string]any{}
	}
	c.nextID++
	id := c.nextID
	if err := c.send(map[string]any{"jsonrpc": "2.0", "id": id, "method": method, "params": params}); err != nil {
		return nil, &McpError{Msg: err.Error()}
	}
	if timeout <= 0 {
		timeout = c.timeout
	}
	deadline := time.NewTimer(timeout)
	defer deadline.Stop()
	for {
		select {
		case msg := <-c.msgs:
			if fid, ok := numID(msg["id"]); ok && int(fid) == id {
				if _, hasResult := msg["result"]; hasResult {
					return msg, nil
				}
				if _, hasError := msg["error"]; hasError {
					return msg, nil
				}
			}
			// notification or unrelated reply: keep draining
		case <-deadline.C:
			return nil, &McpError{Msg: fmt.Sprintf("timed out after %s waiting for %s", timeout, method)}
		}
	}
}

func numID(v any) (float64, bool) {
	switch t := v.(type) {
	case float64:
		return t, true
	case json.Number:
		f, err := t.Float64()
		return f, err == nil
	}
	return 0, false
}

func (c *StdioClient) Notify(method string, params map[string]any) {
	if params == nil {
		params = map[string]any{}
	}
	_ = c.send(map[string]any{"jsonrpc": "2.0", "method": method, "params": params})
}

func (c *StdioClient) Initialize(protocol string) (map[string]any, error) {
	msg, err := c.Request("initialize", map[string]any{
		"protocolVersion": protocol,
		"capabilities":    map[string]any{},
		"clientInfo":      map[string]any{"name": "mcpsmelt-desk", "version": "0.1.0"},
	}, c.timeout)
	if err != nil {
		return nil, err
	}
	if e, ok := msg["error"]; ok {
		return nil, &McpError{Msg: "initialize error: " + stringify(e)}
	}
	res, _ := msg["result"].(map[string]any)
	if res == nil {
		res = map[string]any{}
	}
	c.InitResult = res
	c.Notify("notifications/initialized", nil)
	return res, nil
}

func (c *StdioClient) listPaged(method, key string, timeout time.Duration) ([]map[string]any, map[string]any, error) {
	var out []map[string]any
	var last map[string]any
	cursor := ""
	for i := 0; i < 20; i++ {
		params := map[string]any{}
		if cursor != "" {
			params["cursor"] = cursor
		}
		msg, err := c.Request(method, params, timeout)
		if err != nil {
			return out, last, err
		}
		if e, ok := msg["error"]; ok {
			return out, msg, &McpError{Msg: fmt.Sprintf("%s error: %s", method, stringify(e))}
		}
		res, _ := msg["result"].(map[string]any)
		last = res
		if arr, ok := res[key].([]any); ok {
			for _, it := range arr {
				if m, ok := it.(map[string]any); ok {
					out = append(out, m)
				}
			}
		}
		next, _ := res["nextCursor"].(string)
		if next == "" {
			break
		}
		cursor = next
	}
	return out, last, nil
}

func (c *StdioClient) ListTools(timeout time.Duration) ([]map[string]any, error) {
	t, _, err := c.listPaged("tools/list", "tools", timeout)
	return t, err
}

func (c *StdioClient) ListResources(timeout time.Duration) ([]map[string]any, error) {
	r, _, err := c.listPaged("resources/list", "resources", timeout)
	return r, err
}

func (c *StdioClient) ListPrompts(timeout time.Duration) ([]map[string]any, error) {
	p, _, err := c.listPaged("prompts/list", "prompts", timeout)
	return p, err
}

func (c *StdioClient) Close() {
	if c.closed {
		return
	}
	c.closed = true
	close(c.done)
	if c.cmd != nil && c.cmd.Process != nil {
		killProcessTree(c.cmd.Process.Pid)
	}
}

func stringify(v any) string {
	b, err := json.Marshal(v)
	if err != nil {
		return fmt.Sprint(v)
	}
	return string(b)
}
