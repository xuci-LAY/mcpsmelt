//go:build windows

package main

import (
	"fmt"
	"net"
	"os/exec"
	"strconv"
	"strings"
)

func setProcAttrs(cmd *execCmd) {}

func killProcessTree(pid int) {
	if pid <= 0 {
		return
	}
	kill := exec.Command("taskkill", "/T", "/F", "/PID", strconv.Itoa(pid))
	_ = kill.Run()
}

type Listener struct {
	Port     int    `json:"port"`
	Addr     string `json:"addr"`
	Wildcard bool   `json:"wildcard"`
	Pid      int    `json:"pid"`
	Proto    string `json:"proto"`
}

func keyOf(l Listener) string { return fmt.Sprintf("%d/%s", l.Port, l.Addr) }

func parseNetstat() []Listener {
	out, err := exec.Command("netstat", "-ano", "-p", "tcp").Output()
	if err != nil {
		return nil
	}
	var ls []Listener
	for _, line := range strings.Split(string(out), "\n") {
		f := strings.Fields(strings.TrimSpace(line))
		// TCP  0.0.0.0:3001  0.0.0.0:0  LISTENING  1234
		if len(f) < 5 || f[0] != "TCP" || f[3] != "LISTENING" {
			continue
		}
		host, portStr, err := net.SplitHostPort(f[1])
		if err != nil {
			continue
		}
		port, _ := strconv.Atoi(portStr)
		pid, _ := strconv.Atoi(f[4])
		ip := net.ParseIP(host)
		ls = append(ls, Listener{
			Port:     port,
			Addr:     host,
			Wildcard: ip != nil && ip.IsUnspecified(),
			Pid:      pid,
			Proto:    "tcp",
		})
	}
	return ls
}

func baselineListeners() map[string]Listener {
	m := map[string]Listener{}
	for _, l := range parseNetstat() {
		m[keyOf(l)] = l
	}
	return m
}

// On Windows we cannot cheaply map sockets to a process tree, so we take the
// ports that appeared after spawn as the target's (best-effort, documented).
func listeningForTree(_ int, baseline map[string]Listener) []Listener {
	var out []Listener
	for _, l := range parseNetstat() {
		if _, existed := baseline[keyOf(l)]; !existed {
			out = append(out, l)
		}
	}
	return out
}
