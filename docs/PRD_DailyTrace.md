# DailyTrace — 产品需求文档 (PRD)

版本：0.1  
日期：2026-03-17  
作者：助手（草案）  
说明：轻量级 macOS 后台采集器 + CLI，用于自动收集工作活动并生成日报（MVP：git / window-title / FS watcher，存储 JSONL，远程 LLM 生成摘要）。

---

## 1. 目标（Why）
- 自动、低侵入地收集用户在开发与办公过程中的关键活动（git 操作、前台窗口标题、重要文件变动）。
- 在每天结束或按需时生成结构化工作摘要，并通过远程 LLM 输出为自然语言日报。
- 最小化权限与资源使用，默认不采集敏感内容，便于快速部署与试用。

## 2. 成功指标
- MVP 在 Apple Silicon macOS 上常驻内存空闲 <50 MB，空闲 CPU 使用 <1%。
- 每日采集事件完整率 ≥95%（在已启用的监听目录/仓库下）。
- 生成日报被用户认可“有用” ≥70%（主观反馈）。
- CLI 在本地聚合时响应 <1s（不含远程 LLM 调用时间）。

## 3. 范围（What）
包含：
- 采集渠道：git、window-title、FS watcher（可按需开/关）。
- 存储：每日 JSONL（~/dailytrace/logs/YYYY-MM-DD.jsonl）。
- 后台 agent (守护进程) + CLI（start/stop/export/summarize 等）。
- 聚合器：将事件合并为“工作项”并生成结构化数据供 LLM 使用。
- 远程 LLM 集成用于生成自然语言日报。
- 配置：排除名单（应用/路径）、采样频率、LLM 配置。

不包含（MVP 外）：
- 浏览器扩展（DOM 抓取）、编辑器插件、全面终端命令记录、本地大模型。

## 4. 用户与用例
主要用户：个人开发者 / 知识工作者。  
典型用例：
- 每日结束：`dailyctl summarize` 输出当天要点（commit、文件改动、窗口活动）。
- 审计或调试：`dailyctl export --day YYYY-MM-DD` 导出原始事件日志。
- 配置管理：设置监听目录、排除名单、LLM API key 等。

## 5. 非功能性要求
- 资源占用低（见成功指标）。
- 本地优先：原始数据默认仅保存在本地。
- 可审计：事件以可读 JSONL 存储，便于检查与删除。
- 启动项：提供 macOS LaunchAgent plist 及安装脚本。

## 6. 采集渠道详述（Inputs）

### 6.1 Git 采集
- 触发方式（MVP）：守护进程周期性扫描用户指定的仓库根路径（可选：提供 hook 安装脚本）。
- 采集字段：
  - repo_path, branch, commit_hash, author, author_email, ts (commit time), commit_message, files_changed_count, insertions, deletions, diff_summary(optional)
- 隐私策略：默认仅保存 summary（文件数/行数），不保存完整 diff（除非用户显式开启 deep_git）。

### 6.2 Window-title 采集
- 方式：AppleScript 或 Accessibility API 周期采样（默认 15s），记录前台应用与窗口标题及切换时间戳。
- 采集字段：
  - app_name, window_title, ts (sample), is_active
- 隐私：默认带黑名单（例如 1Password、Keychain 等）；只采集 title 文本，不抓 DOM 或输入内容。

### 6.3 FS watcher（文件系统监听）
- 方式：基于 FSEvents 监听用户指定目录（默认 ~/projects、~/Documents），过滤扩展名（默认 .md, .py, .js, .go, .rs, .txt 等）。
- 采集字段：
  - path, event_type (create/modify/delete), ts, size, checksum(optional)
- 设计：避免全盘监听；节流（1s 聚合多次修改为一条事件）。

## 7. 数据模型与存储
- 存储结构：
  - Base dir: `~/dailytrace`
  - Logs: `~/dailytrace/logs/YYYY-MM-DD.jsonl` （append-only，每行一条 JSON 事件）
  - Config: `~/dailytrace/config.json`
  - State: `~/dailytrace/state.json` 或 `state.db`
- 事件统一 schema（示例）：
```
{
  "id": "<uuid>",
  "ts": "2026-03-17T14:23:01Z",
  "source": "git|window|fs",
  "actor": "xu.huan",
  "payload": { ... }
}
```
- 写入：append-only，按日 rollover，支持 gzip 归档（可配置）。

## 8. 聚合规则（从事件到工作项）
- 聚合窗口：时间连续性 + 上下文相似性（默认 30 分钟）。
- 聚合逻辑：
  - 若两条事件相距 ≤30 分钟，且上下文相关（相同 repo、文件夹或 window title 含关键字），则合并为同一工作项。
  - git commit 优先归入最近的工作项。
  - window-title 连续相同记录计时（示例：“编辑 design.md 30 分钟”）。
- 工作项 schema（简化）：
```
{
  "id": "<uuid>",
  "start_ts": "...",
  "end_ts": "...",
  "sources": ["git","window"],
  "tags": ["repo-A","design.md"],
  "events": ["<event id 1>", ...],
  "short_summary": "...",
  "weight": 7
}
```

## 9. LLM 集成（远程）与 Prompt 策略
- 使用远程 LLM（例如 OpenAI）。
- 隐私预处理：
  - 仅上传抽象化结构化数据（工作项、时间、commit messages、file paths、tags），严格排除 file contents、DOM、敏感路径，除非用户显式开启。
- Prompt（MVP 模板）：
  - System: 说明“简洁日报助手”，指定语言（默认中文），输出结构（短摘要、关键操作、未完成事项、时间拆分）。
  - User: 附上序列化的工作项（按 weight 取 top N，避免超 token）。
- Post-processing：在 CLI 中高亮关键 commit（本地路径 + commit hash）、附带原始事件定位信息（文件名/行号或 id）。

## 10. CLI / UX（命令）
- dailyctl install          # 创建 config、LaunchAgent
- dailyctl start            # 启动 agent
- dailyctl stop
- dailyctl status
- dailyctl export --day YYYY-MM-DD --format json|jsonl|md --out <path>
- dailyctl summarize --day YYYY-MM-DD [--model MODEL] [--lang zh|en] [--preview] [--max-items N]
- dailyctl inspect --tail N
- dailyctl config set <key> <value>
- dailyctl plugin enable/disable <git|window|fs>
- dailyctl clear --day YYYY-MM-DD
- LLM 配置：`dailyctl config set openai_api_key <key>` 或使用环境变量 `DAILYTRACE_OPENAI_KEY`

## 11. 配置示例（config.json）
```
{
  "log_dir": "~/dailytrace/logs",
  "watch_dirs": ["~/projects","~/Documents"],
  "watch_extensions": [".md",".py",".js",".go",".rs",".txt"],
  "repos": ["/Users/xu/projects"],
  "window_sample_interval_s": 15,
  "aggregate_window_minutes": 30,
  "exclude_apps": ["1Password","Keychain Access"],
  "exclude_paths": ["/Users/xu/Private"],
  "llm": {
    "provider": "openai",
    "model": "gpt-4o-mini",
    "api_key_env": "DAILYTRACE_OPENAI_KEY",
    "upload_raw": false
  }
}
```

## 12. 安全、隐私与合规
- 默认不上传原始文件内容或 diff。
- 默认排除敏感应用/paths；支持用户自定义黑名单。
- 本地日志支持可选 AES-256 加密（用户提供密码）。
- 支持 one-click purge：`dailyctl clear --all`。
- 权限提示：Window sampling 需要 Accessibility 权限（首次运行引导）。
- 法律提示：如为公司设备，用户需确认合规。

## 13. 开发里程碑与时间估计（单人）
- 文档与 config（1 天）
- 骨架实现（CLI + config + LaunchAgent + logging）（2–3 天）
- 信道实现（git scanner / window sampler / fs watcher）（2–3 天）
- 聚合器（1 天）
- Summarize mock（0.5 天）
- 远程 LLM 集成（0.5–1 天）
- 打磨、文档（1 天）  
估计 MVP 总计：6–10 工作日（可根据优先级压缩）

## 14. 交付清单（MVP）
- 工程（README、安装脚本、LaunchAgent plist、CLI、agent、config 模板）
- 示例输出（示例 1–3 天日志生成的日报）
- 测试说明与安装/授权步骤

## 15. 风险与未决项
- macOS Accessibility / AppleScript 在不同版本间行为差异（需在 Sonoma/Ventura/Monterey 上测试）。
- 高频事件可能导致日志膨胀 -> 需节流、采样策略。
- Git 采集：轮询 vs hook（MVP 采用轮询，提供 hook 脚本作为可选）。
- 是否对 window_title 做自动模糊/隐私清洗（未决）。

## 16. 示例日报输出（MVP 示例）
Short summary (3–5 行)
- 今日主要工作：完善 repo-x 的用户认证模块（提交 3 次），修复登录回退 bug；更新产品文档并整理设计稿。

Key actions
- repo-x — commit 9f1a2b: "fix: fallback on login" — 文件改动 3 个，+45/−12  
- repo-x — commit 7b3c4d: "feat: add retry logic for auth"  
- 编辑 ~/projects/repo-x/docs/设计.md（保存 14:23–14:46）

Open items / TODOs
- 把 auth 重试逻辑 refactor 并补单元测试（TODO）

Time breakdown
- 09:00–10:15 — 代码实现（repo-x）  
- 14:20–15:00 — 文档编辑与 review

---

## 17. 下一步（建议）
请选择下一步：
- A）我生成更详细的实现规格（文件列表、关键接口、代码片段）并在 workspace 创建工程 skeleton；或
- B）我先输出 3 个风格化的日报模板与 3 个示例（短要点 / 详细时间线 / 含行动项），供你选最终样式。  

另外请确认是否要在 PRD 中调整任何参数（例如聚合窗口、日志路径、默认黑名单、LLM 模型偏好等）。
