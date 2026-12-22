//go:build !windows

package main

import (
	"encoding/hex"
	"fmt"
	"net"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"time"
)

func setProcAttrs(cmd *execCmd) {
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
}

func killProcessTree(pid int) {
	if pid <= 0 {
		return
	}
	_ = syscall.Kill(-pid, syscall.SIGTERM)
	_ = syscall.Kill(pid, syscall.SIGTERM)
	for i := 0; i < 30; i++ {
		if err := syscall.Kill(-pid, 0); err != nil {
			return
		}
		time.Sleep(50 * time.Millisecond)
	}
	_ = syscall.Kill(-pid, syscall.SIGKILL)
	_ = syscall.Kill(pid, syscall.SIGKILL)
}

// Listener is one listening TCP socket found in the target's process tree.
type Listener struct {
	Port     int    `json:"port"`
	Addr     string `json:"addr"`
	Wildcard bool   `json:"wildcard"`
	Pid      int    `json:"pid"`
	Proto    string `json:"proto"`
}

func baselineListeners() map[string]Listener { return map[string]Listener{} }

func keyOf(l Listener) string { return fmt.Sprintf("%d/%s", l.Port, l.Addr) }

func descendants(root int) map[int]bool {
	out := map[int]bool{root: true}
	children := map[int][]int{}
	entries, err := os.ReadDir("/proc")
	if err != nil {
		return out
	}
	for _, e := range entries {
		pid, err := strconv.Atoi(e.Name())
		if err != nil {
			continue
		}
		b, err := os.ReadFile(filepath.Join("/proc", e.Name(), "stat"))
		if err != nil {
			continue
		}
		s := string(b)
		idx := strings.LastIndex(s, ")")
		if idx < 0 || idx+2 >= len(s) {
			continue
		}
		fields := strings.Fields(s[idx+2:])
		if len(fields) < 2 {
			continue
		}
		ppid, _ := strconv.Atoi(fields[1])
		children[ppid] = append(children[ppid], pid)
	}
	queue := []int{root}
	for len(queue) > 0 {
		p := queue[0]
		queue = queue[1:]
		for _, c := range children[p] {
			if !out[c] {
				out[c] = true
				queue = append(queue, c)
			}
		}
	}
	return out
}

func socketsOf(pids map[int]bool) map[string]int {
	inodes := map[string]int{}
	for pid := range pids {
		fdDir := fmt.Sprintf("/proc/%d/fd", pid)
		fds, err := os.ReadDir(fdDir)
		if err != nil {
			continue
		}
		for _, fd := range fds {
			link, err := os.Readlink(filepath.Join(fdDir, fd.Name()))
			if err != nil {
				continue
			}
			if strings.HasPrefix(link, "socket:[") && strings.HasSuffix(link, "]") {
				inodes[link[8:len(link)-1]] = pid
			}
		}
	}
	return inodes
}

func hexAddrToIP(h string, v6 bool) net.IP {
	raw, err := hex.DecodeString(h)
	if err != nil {
		return nil
	}
	if !v6 {
		if len(raw) != 4 {
			return nil
		}
		// /proc stores IPv4 in host (little-endian) order
		return net.IPv4(raw[3], raw[2], raw[1], raw[0]).To4()
	}
	if len(raw) != 16 {
		return nil
	}
	out := make(net.IP, 16)
	for w := 0; w < 4; w++ {
		out[w*4+0] = raw[w*4+3]
		out[w*4+1] = raw[w*4+2]
		out[w*4+2] = raw[w*4+1]
		out[w*4+3] = raw[w*4+0]
	}
	return out
}

func listeningForTree(root int, _ map[string]Listener) []Listener {
	pids := descendants(root)
	inodes := socketsOf(pids)
	var out []Listener
	for _, fn := range []struct {
		path string
		v6   bool
	}{
		{"/proc/net/tcp", false}, {"/proc/net/tcp6", true},
	} {
		b, err := os.ReadFile(fn.path)
		if err != nil {
			continue
		}
		lines := strings.Split(string(b), "\n")
		for _, line := range lines[1:] {
			f := strings.Fields(line)
			if len(f) < 10 || f[3] != "0A" {
				continue
			}
			ipHex, portHex, ok := strings.Cut(f[1], ":")
			if !ok {
				continue
			}
			port, _ := strconv.ParseInt(portHex, 16, 32)
			if port <= 0 {
				continue
			}
			ip := hexAddrToIP(ipHex, fn.v6)
			if ip == nil {
				continue
			}
			pid, owned := inodes[f[9]]
			if !owned {
				continue
			}
			out = append(out, Listener{
				Port:     int(port),
				Addr:     ip.String(),
				Wildcard: ip.IsUnspecified(),
				Pid:      pid,
				Proto:    map[bool]string{true: "tcp6", false: "tcp"}[fn.v6],
			})
		}
	}
	return out
}
