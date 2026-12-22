package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os/exec"
	"runtime"
	"strings"
	"time"
)

type TransportInfo struct {
	Checked      bool     `json:"checked"`
	Found        bool     `json:"found"`
	Addr         string   `json:"addr,omitempty"`
	Port         int      `json:"port,omitempty"`
	Wildcard     bool     `json:"wildcard"`
	Path         string   `json:"path,omitempty"`
	Status       int      `json:"status,omitempty"`
	Open         bool     `json:"open"`
	AuthRequired bool     `json:"auth_required"`
	CORS         string   `json:"cors,omitempty"`
	Note         string   `json:"note"`
	Evidence     []string `json:"evidence,omitempty"`
}

func initBody() []byte {
	b, _ := json.Marshal(map[string]any{
		"jsonrpc": "2.0", "id": 1, "method": "initialize",
		"params": map[string]any{
			"protocolVersion": "2025-06-18",
			"capabilities":    map[string]any{},
			"clientInfo":      map[string]any{"name": "mcpsmelt-desk", "version": "0.1.0"},
		},
	})
	return b
}

func httpProbe(url, origin string) (int, http.Header, string, error) {
	req, err := http.NewRequest("POST", url, bytes.NewReader(initBody()))
	if err != nil {
		return 0, nil, "", err
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("Accept", "application/json, text/event-stream")
	if origin != "" {
		req.Header.Set("Origin", origin)
	}
	client := &http.Client{
		Timeout: 3 * time.Second,
		CheckRedirect: func(*http.Request, []*http.Request) error {
			return http.ErrUseLastResponse
		},
	}
	resp, err := client.Do(req)
	if err != nil {
		return 0, nil, "", err
	}
	defer resp.Body.Close()
	b, _ := io.ReadAll(io.LimitReader(resp.Body, 4096))
	return resp.StatusCode, resp.Header, string(b), nil
}

// probeTransport starts the command once more, looks for a TCP listener that
// appears with it, and sends read-only MCP initialize requests at it.
func probeTransport(cmdline string, wait time.Duration, _ func(Step)) *TransportInfo {
	info := &TransportInfo{Checked: true}
	baseline := baselineListeners()

	var cmd *exec.Cmd
	if runtime.GOOS == "windows" {
		cmd = exec.Command("cmd", "/c", cmdline)
	} else {
		parts, err := splitCommand(cmdline)
		if err != nil {
			info.Note = "命令无法解析：" + err.Error()
			return info
		}
		cmd = exec.Command(parts[0], parts[1:]...)
	}
	setProcAttrs(cmd)
	if err := cmd.Start(); err != nil {
		info.Note = "二次启动失败：" + err.Error()
		return info
	}
	pid := cmd.Process.Pid
	defer func() {
		killProcessTree(pid)
		go func() { _ = cmd.Wait() }()
	}()

	var hit *Listener
	deadline := time.Now().Add(wait)
	for time.Now().Before(deadline) {
		ls := listeningForTree(pid, baseline)
		if len(ls) > 0 {
			l := ls[0]
			for _, cand := range ls {
				if cand.Wildcard {
					l = cand
					break
				}
			}
			hit = &l
			break
		}
		time.Sleep(250 * time.Millisecond)
	}
	if hit == nil {
		info.Note = fmt.Sprintf("默认启动 %s 内未监听 TCP 端口（可能仅 stdio，或需 --transport http 之类参数）", wait)
		return info
	}

	info.Found = true
	info.Addr = hit.Addr
	info.Port = hit.Port
	info.Wildcard = hit.Wildcard
	host := hit.Addr
	if hit.Wildcard {
		if strings.Contains(hit.Addr, ":") {
			host = "[::1]"
		} else {
			host = "127.0.0.1"
		}
	}
	base := fmt.Sprintf("http://%s:%d", host, hit.Port)

	// find a path that answers like an MCP endpoint
	var status int
	var hdr http.Header
	var body, path string
	for _, p := range []string{"/mcp", "/"} {
		st, h, b, err := httpProbe(base+p, "")
		if err != nil {
			info.Note = fmt.Sprintf("监听 %s，但 HTTP 探测失败：%v", displayAddr(hit.Addr, hit.Port), err)
			return info
		}
		status, hdr, body, path = st, h, b, p
		if st != 404 && st != 405 {
			break
		}
	}
	info.Path = path
	info.Status = status
	info.Evidence = append(info.Evidence,
		fmt.Sprintf("POST %s%s (no Authorization) → %d; body: %s", base, path, status, truncate(strings.TrimSpace(body), 220)))
	info.AuthRequired = status == 401 || status == 403
	info.Open = status == 200 && strings.Contains(body, "jsonrpc") && strings.Contains(body, "result")
	if info.AuthRequired {
		if wa := hdr.Get("WWW-Authenticate"); wa != "" {
			info.Evidence = append(info.Evidence, "WWW-Authenticate: "+wa)
		}
	}

	// CORS check with a hostile Origin
	st2, h2, _, err := httpProbe(base+path, "https://evil.example")
	if err == nil {
		acao := h2.Get("Access-Control-Allow-Origin")
		switch {
		case acao == "*":
			info.CORS = "*"
		case strings.Contains(acao, "evil.example"):
			info.CORS = "evil.example"
		default:
			info.CORS = "none"
		}
		shown := acao
		if shown == "" {
			shown = "(none)"
		}
		info.Evidence = append(info.Evidence,
			fmt.Sprintf("POST %s%s (Origin: https://evil.example) → %d; Access-Control-Allow-Origin: %s", base, path, st2, shown))
	}

	scope := "仅本机回环"
	if hit.Wildcard {
		scope = "所有网卡"
	}
	gate := "无鉴权可 initialize"
	if info.AuthRequired {
		gate = fmt.Sprintf("要求鉴权（HTTP %d）", status)
	} else if !info.Open {
		gate = fmt.Sprintf("HTTP %d，不是可用的 MCP JSON-RPC 应答", status)
	}
	corsNote := ""
	if info.CORS == "*" || info.CORS == "evil.example" {
		corsNote = "，且对任意 Origin 回 CORS"
	}
	info.Note = fmt.Sprintf("监听 %s（%s）· POST %s → %d · %s%s", displayAddr(hit.Addr, hit.Port), scope, path, status, gate, corsNote)
	return info
}
