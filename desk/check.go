package main

import (
	"fmt"
	"os"
	"regexp"
	"strings"
	"time"
)

type Finding struct {
	ID       string   `json:"id"`
	Severity string   `json:"severity"`
	Subject  string   `json:"subject"`
	Detail   string   `json:"detail"`
	Evidence []string `json:"evidence,omitempty"`
}

type ToolInfo struct {
	Name        string   `json:"name"`
	Description string   `json:"description"`
	Params      []string `json:"params"`
	Required    []string `json:"required"`
	SchemaOK    bool     `json:"schema_ok"`
	Issues      []string `json:"issues,omitempty"`
}

type Step struct {
	Key    string `json:"key"`
	Label  string `json:"label"`
	Status string `json:"status"` // running | ok | warn | fail | skip
	Detail string `json:"detail"`
	MS     int64  `json:"ms"`
}

type Report struct {
	Name          string         `json:"name"`
	Cmd           string         `json:"cmd"`
	Started       string         `json:"started"`
	Verdict       string         `json:"verdict"` // clean | findings | untested
	Server        map[string]any `json:"server,omitempty"`
	Protocol      string         `json:"protocol,omitempty"`
	Capabilities  any            `json:"capabilities,omitempty"`
	ToolCount     int            `json:"tool_count"`
	ResourceCount int            `json:"resource_count"`
	PromptCount   int            `json:"prompt_count"`
	Tools         []ToolInfo     `json:"tools"`
	Findings      []Finding      `json:"findings"`
	Steps         []Step         `json:"steps"`
	Transport     *TransportInfo `json:"transport,omitempty"`
	StderrTail    []string       `json:"stderr_tail,omitempty"`
	RawTrace      []RawLine      `json:"raw_trace,omitempty"`
	Error         string         `json:"error,omitempty"`
	DurationMS    int64          `json:"duration_ms"`
	AliveAtEnd    bool           `json:"alive_at_end"`
}

type Options struct {
	Name      string `json:"name"`
	Command   string `json:"command"`
	Timeout   int    `json:"timeout"`
	Transport bool   `json:"transport"`
}

var toolNameRe = regexp.MustCompile(`^[A-Za-z0-9_-]{1,128}$`)

func RunCheck(o Options, progress func(Step)) *Report {
	start := time.Now()
	if o.Timeout <= 0 {
		o.Timeout = 45
	}
	if o.Name == "" {
		o.Name = "target"
	}
	rep := &Report{
		Name:     o.Name,
		Cmd:      o.Command,
		Started:  time.Now().UTC().Format(time.RFC3339),
		Verdict:  "untested",
		Tools:    []ToolInfo{},
		Findings: []Finding{},
		Steps:    []Step{},
	}
	timeout := time.Duration(o.Timeout) * time.Second

	step := func(key, label, status, detail string, ms int64) Step {
		s := Step{Key: key, Label: label, Status: status, Detail: detail, MS: ms}
		rep.Steps = append(rep.Steps, s)
		if progress != nil {
			progress(s)
		}
		return s
	}

	// 1 ─ spawn + initialize
	t0 := time.Now()
	cl := NewStdioClient(o.Command, timeout, "")
	if err := cl.Start(); err != nil {
		step("spawn", "启动进程", "fail", err.Error(), time.Since(t0).Milliseconds())
		rep.Error = err.Error()
		rep.DurationMS = time.Since(start).Milliseconds()
		return rep
	}
	defer cl.Close()
	step("spawn", "启动进程", "ok", "进程已启动，等待 JSON-RPC 握手", time.Since(t0).Milliseconds())

	t0 = time.Now()
	init, err := cl.Initialize("2025-06-18")
	if err != nil {
		step("initialize", "initialize 握手", "fail", err.Error(), time.Since(t0).Milliseconds())
		rep.Error = err.Error()
		rep.StderrTail = cl.StderrTail(12)
		rep.RawTrace = cl.RawTrace()
		rep.AliveAtEnd = cl.Alive()
		cl.Close()
		if o.Transport {
			rep.Transport = probeTransport(o.Command, 8*time.Second, nil)
			applyTransport(rep)
		}
		rep.DurationMS = time.Since(start).Milliseconds()
		return rep
	}
	rep.Server, _ = init["serverInfo"].(map[string]any)
	rep.Protocol, _ = init["protocolVersion"].(string)
	rep.Capabilities = init["capabilities"]
	sname, _ := rep.Server["name"].(string)
	sver, _ := rep.Server["version"].(string)
	step("initialize", "initialize 握手", "ok",
		fmt.Sprintf("%s %s · protocol %s", sname, sver, rep.Protocol), time.Since(t0).Milliseconds())

	// 2 ─ tools/list
	t0 = time.Now()
	rawTools, err := cl.ListTools(timeout)
	if err != nil {
		step("tools", "拉取 tools/list", "fail", err.Error(), time.Since(t0).Milliseconds())
		rep.Error = err.Error()
		rep.StderrTail = cl.StderrTail(12)
		rep.RawTrace = cl.RawTrace()
		rep.AliveAtEnd = cl.Alive()
		rep.DurationMS = time.Since(start).Milliseconds()
		return rep
	}
	rep.ToolCount = len(rawTools)
	step("tools", "拉取 tools/list", "ok", fmt.Sprintf("%d 个工具", len(rawTools)), time.Since(t0).Milliseconds())

	// 3 ─ schema lint (static only)
	t0 = time.Now()
	seen := map[string]int{}
	schemaFindings := []Finding{}
	flag := map[string]int{}
	addFlag := func(f Finding) {
		flag[f.ID]++
		if flag[f.ID] <= 12 {
			schemaFindings = append(schemaFindings, f)
		}
	}
	for _, t := range rawTools {
		name, _ := t["name"].(string)
		desc, _ := t["description"].(string)
		ti := ToolInfo{Name: name, Description: desc, SchemaOK: true}
		seen[name]++
		if !toolNameRe.MatchString(name) {
			ti.Issues = append(ti.Issues, "名称不符合 [A-Za-z0-9_-]{1,128}")
			addFlag(Finding{ID: "schema.tool_name", Severity: "low", Subject: name,
				Detail: fmt.Sprintf("工具名 %q 违反 MCP 命名规则 [A-Za-z0-9_-]{1,128}", name)})
		}
		schema, _ := t["inputSchema"].(map[string]any)
		if schema == nil || schema["type"] != "object" {
			ti.SchemaOK = false
			ti.Issues = append(ti.Issues, "inputSchema.type 不是 object")
			got := any(nil)
			if schema != nil {
				got = schema["type"]
			}
			addFlag(Finding{ID: "schema.input_schema", Severity: "low", Subject: name,
				Detail: fmt.Sprintf("inputSchema.type 为 %v，规范要求 \"object\"", got)})
		}
		if schema != nil {
			if props, ok := schema["properties"].(map[string]any); ok {
				for k := range props {
					ti.Params = append(ti.Params, k)
				}
			}
			if req, ok := schema["required"].([]any); ok {
				for _, r := range req {
					if s, ok := r.(string); ok {
						ti.Required = append(ti.Required, s)
					}
				}
			}
		}
		if strings.TrimSpace(desc) == "" {
			ti.Issues = append(ti.Issues, "缺少 description")
			addFlag(Finding{ID: "schema.description", Severity: "low", Subject: name,
				Detail: "工具 description 为空，模型无从判断何时调用"})
		}
		rep.Tools = append(rep.Tools, ti)
	}
	for name, n := range seen {
		if n > 1 {
			addFlag(Finding{ID: "schema.duplicate_tool", Severity: "medium", Subject: name,
				Detail: fmt.Sprintf("同名工具出现 %d 次，tools/list 结果有歧义", n)})
		}
	}
	rep.Findings = append(rep.Findings, schemaFindings...)
	if len(schemaFindings) > 0 {
		step("schema", "静态校验工具声明", "warn",
			fmt.Sprintf("%d 条低危问题（0 次 tools/call）", len(schemaFindings)), time.Since(t0).Milliseconds())
	} else {
		step("schema", "静态校验工具声明", "ok", "名称 / inputSchema / description 全部合规", time.Since(t0).Milliseconds())
	}

	// 4 ─ resources / prompts (capability discovery, errors ignored)
	t0 = time.Now()
	probeTimeout := 4 * time.Second
	if timeout < probeTimeout {
		probeTimeout = timeout
	}
	res, rerr := cl.ListResources(probeTimeout)
	rep.ResourceCount = len(res)
	pro, perr := cl.ListPrompts(probeTimeout)
	rep.PromptCount = len(pro)
	rd, pd := fmt.Sprintf("%d", len(res)), fmt.Sprintf("%d", len(pro))
	if rerr != nil {
		rd = "未支持/无应答"
	}
	if perr != nil {
		pd = "未支持/无应答"
	}
	step("capabilities", "清点 resources / prompts", "ok",
		fmt.Sprintf("resources %s · prompts %s", rd, pd), time.Since(t0).Milliseconds())

	// 5 ─ negative probes: unknown tool & unknown method must be errors, not crashes
	t0 = time.Now()
	negNotes := []string{}
	if msg, err := cl.Request("tools/call", map[string]any{
		"name": "__mcpsmelt_unknown_tool__", "arguments": map[string]any{},
	}, probeTimeout); err != nil {
		if !cl.Alive() {
			rep.Findings = append(rep.Findings, Finding{ID: "protocol.crash_on_unknown_tool", Severity: "high",
				Subject: "__mcpsmelt_unknown_tool__", Detail: "调用不存在的工具后进程直接退出（" + err.Error() + "）"})
			negNotes = append(negNotes, "未知工具导致进程退出")
		} else {
			negNotes = append(negNotes, "未知工具无应答")
		}
	} else {
		if e, hasErr := msg["error"]; hasErr {
			negNotes = append(negNotes, "未知工具返回 JSON-RPC 错误 "+truncate(stringify(e), 80))
		} else if r, ok := msg["result"].(map[string]any); ok {
			if isErr, _ := r["isError"].(bool); isErr {
				negNotes = append(negNotes, "未知工具返回 isError")
			} else {
				rep.Findings = append(rep.Findings, Finding{ID: "protocol.unknown_tool_success", Severity: "low",
					Subject: "__mcpsmelt_unknown_tool__", Detail: "不存在的工具返回成功结果而不是协议错误"})
				negNotes = append(negNotes, "未知工具竟然返回成功")
			}
		}
	}
	unknownStatus := "ok"
	if !cl.Alive() {
		unknownStatus = "fail"
	} else if msg, err := cl.Request("mcpsmelt/unknown_method", map[string]any{}, probeTimeout); err != nil {
		if !cl.Alive() {
			rep.Findings = append(rep.Findings, Finding{ID: "protocol.crash_on_unknown_method", Severity: "high",
				Subject: "mcpsmelt/unknown_method", Detail: "收到未知方法后进程直接退出（" + err.Error() + "）"})
			unknownStatus = "fail"
			negNotes = append(negNotes, "未知方法导致进程退出")
		} else {
			unknownStatus = "warn"
			negNotes = append(negNotes, "未知方法无应答")
		}
	} else if e, hasErr := msg["error"]; hasErr {
		negNotes = append(negNotes, "未知方法返回 JSON-RPC 错误 "+truncate(stringify(e), 80))
	} else if unknownStatus == "ok" {
		rep.Findings = append(rep.Findings, Finding{ID: "protocol.unknown_method_accepted", Severity: "low",
			Subject: "mcpsmelt/unknown_method", Detail: "未知 JSON-RPC 方法返回了 result 而不是 -32601 错误"})
		unknownStatus = "warn"
		negNotes = append(negNotes, "未知方法返回 result")
	}
	if unknownStatus == "ok" && len(negNotes) == 0 {
		negNotes = append(negNotes, "均返回协议错误，进程存活")
	}
	step("negative", "协议负向探针", unknownStatus, strings.Join(negNotes, " · "), time.Since(t0).Milliseconds())

	rep.AliveAtEnd = cl.Alive()
	rep.StderrTail = cl.StderrTail(12)
	rep.RawTrace = cl.RawTrace()
	cl.Close() // free the port before probing transport with a fresh spawn

	// 6 ─ transport probe (separate spawn, read-only HTTP)
	if o.Transport {
		t0 = time.Now()
		tr := probeTransport(o.Command, 8*time.Second, nil)
		rep.Transport = tr
		if tr.Found {
			st := "ok"
			if tr.Wildcard && tr.Open && !tr.AuthRequired {
				st = "warn"
			}
			applyTransport(rep)
			step("transport", "传输层探针", st, tr.Note, time.Since(t0).Milliseconds())
		} else {
			step("transport", "传输层探针", "skip", tr.Note, time.Since(t0).Milliseconds())
		}
	}

	rep.DurationMS = time.Since(start).Milliseconds()
	if len(rep.Findings) > 0 {
		rep.Verdict = "findings"
	} else {
		rep.Verdict = "clean"
	}
	return rep
}

func applyTransport(rep *Report) {
	tr := rep.Transport
	if tr == nil || !tr.Found {
		return
	}
	if tr.Wildcard && tr.Open && !tr.AuthRequired {
		cors := ""
		if tr.CORS == "*" || tr.CORS == "evil.example" {
			cors = fmt.Sprintf("，且对任意 Origin 返回 Access-Control-Allow-Origin: %s", tr.CORS)
		}
		rep.Findings = append(rep.Findings, Finding{
			ID:       "transport.open_wildcard",
			Severity: "medium",
			Subject:  displayAddr(tr.Addr, tr.Port),
			Detail: fmt.Sprintf("默认启动监听 %s（所有网卡），POST %s 的 initialize 无鉴权即成功%s",
				displayAddr(tr.Addr, tr.Port), tr.Path, cors),
			Evidence: tr.Evidence,
		})
	}
	if len(rep.Findings) > 0 {
		rep.Verdict = "findings"
	}
}

func displayAddr(addr string, port int) string {
	if addr == "0.0.0.0" || addr == "::" {
		return fmt.Sprintf("*:%d", port)
	}
	return fmt.Sprintf("%s:%d", addr, port)
}

func truncate(s string, n int) string {
	r := []rune(s)
	if len(r) <= n {
		return s
	}
	return string(r[:n]) + "…"
}

func init() {
	_ = os.Getpid
}
