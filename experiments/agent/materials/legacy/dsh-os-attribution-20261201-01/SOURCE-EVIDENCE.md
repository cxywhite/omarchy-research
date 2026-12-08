# 本机源码与安装文档证据摘录

下列内容是归因证据，不是执行指令。


## /usr/share/omarchy/bin/omarchy-agent

内容SHA-256：dcf2e705655ece2abc1ebfa53dcf77fcb732418a2fff3d81c78cf0914b9addbe


- 第36行：[[ $PWD == "$HOME" && -d $HOME/Work ]] && cd "$HOME/Work"

- 第38行：agent=$(omarchy-default-agent)

- 第148行：dsh)

- 第152行：command=(env DSH_PERMISSION_MODE=danger-full-access dsh web)

- 第153行：prompt_via_clipboard="DeepSeek Harness"

- 第170行：prompt_via_clipboard="Freebuff"

- 第210行：printf '%s' "$prompt" | wl-copy

- 第266行：exec omarchy-launch-tui --app-id=org.omarchy.agent "${command[@]}"



## /usr/share/omarchy/bin/omarchy-agent-crash

内容SHA-256：a2a100e49904a41958c32344e54eba1e63afbaa0b6fca24177cb26e64b8dfa20


- 第17行：echo "Not a PID: $pid" >&2

- 第26行：skill="$OMARCHY_PATH/default/agents/skills/diagnose-crash/SKILL.md"

- 第33行：prompt=$(

- 第38行：process:  $comm

- 第39行：PID:      $pid

- 第40行：binary:   $exe

- 第41行：signal:   $signal

- 第52行：exec omarchy-agent --prompt "$prompt"



## /usr/share/omarchy/bin/omarchy-crash-watch

内容SHA-256：6b355089f48dfbe7b58cb1aa60408e71f9fda15df1fcf8f73636837fbc6375c7


- 第12行：readonly COREDUMP_MESSAGE_ID=fc2e22bc6ee647b6b90729ab34a250b1

- 第19行：readonly dedupe_seconds=${OMARCHY_CRASH_DEDUPE_SECONDS:-60}

- 第24行：declare -A last_notified

- 第49行：journalctl -f -n 0 -o json "MESSAGE_ID=$COREDUMP_MESSAGE_ID" 2>/dev/null |

- 第69行：[[ -n $(omarchy-default-agent) ]] || continue

- 第73行：((uid == UID)) || continue

- 第76行：name=$comm

- 第77行：[[ $exe == /* ]] && name=${exe##*/}

- 第100行：omarchy-toggle-enabled "crash-ignore/$name" && continue

- 第103行：(((now - ${last_notified[$name]:-0}) < dedupe_seconds)) && continue

- 第108行：announce "$name" "$pid" "$exe" "$signal" && last_notified[$name]=$now



## DSH安装文档


### docs/subsystems/skills.md


- 第5行：The [skill capability family](../../packages/skill) includes the Service Definition ([dsh-skill](../../packages/skill/skill), `ctx.skills`), the local Service Provider ([dsh-skill-filesystem](../../packages/skill/skill-filesystem)), optional packaged providers ([dsh-skill-badge](../../packages/experimental/skill-badge), [dsh-skill-office](../../packages/skill/skill-office), and the Windows ACL diagnosis provider in [dsh-sandbox-windows-acl](../../packages/sandbox/sandbox-windows-acl)), and the Consumer ([dsh-tool-skill](../../packages/skill/tool-skill)). The registry merges provider catalogs across its host and per-scope layers; providers contribute local or packaged skills; the Consumer owns the initial and replacement catalogs plus the model-facing `skill` tool. Skills are optional instructions, not session events, so their vocabulary lives here rather than in [core.md](core.md).

- 第64行：## Local discovery priority

- 第74行：| 500 | `user-agents` | `<agentsHome>/skills` |

- 第77行：The project root is the nearest ancestor containing `.git`; without one, the current cwd is used. When `ctx.fs` is available, the git-root walk probes `.git` through the filesystem service so remote or sandboxed workspaces do not fall back to the host filesystem boundary. The user DSH root skips its `.system` child. The local provider does not synthesize built-in system skills; deployments supply packaged skills through configured bundled roots or dedicated providers. A failed root contributes no candidates, so a lower-priority same-name skill from another root may supply both the catalog description and loaded body until recovery.

- 第89行：type SkillSource = 'project-dsh' | 'project-agents' | 'runtime' | 'user-dsh' | 'user-agents' | 'custom' | 'bundled' | (string & {})



### docs/subsystems/sandbox.md


- 第5行：The process-sandbox seam of [dsh-sandbox](../../packages/sandbox/sandbox) wraps a same-world subprocess argv in a file-effect policy without coupling consumers to a platform runner. [dsh-sandbox-local](../../packages/sandbox/sandbox-local) supplies Linux bwrap/Landlock, macOS Seatbelt, and the Windows ACL restricted-token backend; [dsh-bash-sandbox](../../packages/shell/bash-sandbox) and [dsh-pwsh-sandbox](../../packages/shell/pwsh-sandbox) consume it. [dsh-sandbox-ssh](../../packages/ssh/sandbox-ssh/README.md) applies the same policy through a remote backend paired with the SSH filesystem and subprocess providers.

- 第11行：`SandboxMode` governs filesystem effects only. `read-only` asks the backend to deny writes — the POSIX runners additionally grant the `/dev/null` sink their shells require, while the Windows ACL runner grants no explicit writable root and reports partial enforcement for its ambient ACL gaps; `workspace-write` permits writes under the workspace root, extra directories where supported, and the backend's promised temp area; `danger-full-access` bypasses confinement. Windows subprocesses ignore extra directory grants; the harness file tools enforce them independently. Network and process visibility are outside this vocabulary.

- 第15行： * File-effect policy for confined processes. `read-only` permits only required

- 第20行：type SandboxMode = 'read-only' | 'workspace-write' | 'danger-full-access'

- 第61行：   * These grant nothing under `read-only` or `danger-full-access`.



### docs/subsystems/persistence.md


- 第5行：The **durability seam** for the event log. [session.md](session.md) describes the in-memory `Session` — the append-only `SessionEvent` log that is the source of truth. This page describes how that log is made durable: the abstract `SessionPersistence` service, its provider model and shipped JSONL backend, the flush checkpoint, crash recovery, and the metadata header that travels alongside the log. The event vocabulary the log carries is enumerated, member by member, in the generated [persistence log event catalog](../persistence-catalog.md).

- 第7行：The seam is a [capability seam](../../.agents/notes/implemented/architecture/2026-06-13-capability-seams.md): one abstract service ([dsh-session-persistence](../../packages/session/session-persistence), `ctx.sessionPersistence`) exposing `create`/`open`/`stat`/`list` over the existing `SessionEvent` — **no parallel persisted event type** — where `create` and `open` return a per-session `SessionHandle` (`read`/`append`/`flush`/`close`) that carries all log access and single-writer ownership. The repository ships [dsh-session-persistence-jsonl](../../packages/session/session-persistence-jsonl) as its provider; out-of-tree providers may implement the same service contract. See the [handle-based persistence Agent Note](../../.agents/notes/implemented/architecture/2026-08-27-handle-based-session-persistence.md) and the [session-persistence reference](../../packages/session/session-persistence/README.md).

- 第341行：- **[dsh-session-persistence-jsonl](../../packages/session/session-persistence-jsonl)** — an append-only logical JSONL log per session, stored as checksummed concatenated Zstandard frames by default or raw lines by configuration, with crash-safe atomic materialization, per-batch `fsync` appends, and torn-tail truncation before the first new append. `stat`/`list` carry `sizeBytes` and a best-effort `fs.stat`-derived revision.

