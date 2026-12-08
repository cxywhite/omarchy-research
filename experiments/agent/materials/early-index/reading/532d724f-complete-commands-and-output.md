历史实验材料阅读副本：[原文件](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/results/complete-commands-and-output.md)。本副本只调整链接，原始记录和测试结果保持。

# 完整命令与输出

实验日期：2026-12-02。以下按执行顺序保留测试、排障、修正和复测输出。每项链接到对应输入脚本及未经改写的 JSON 记录。终端控制字符显示为转义文本；交互终端的完整原始字节保存在证据目录的 terminal.log 中。

## a01-inventory · 实机版本与安装盘点

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a01-inventory.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a01-inventory.json)

脚本完成状态：True；用时：0.159 秒。

~~~~text
STABLE_RUNTIME omarchy 4.5.0-3
SOURCE_SHA256 omarchy-agent dcf2e705655ece2abc1ebfa53dcf77fcb732418a2fff3d81c78cf0914b9addbe
SOURCE_SHA256 omarchy-default-agent f3001a12767b168877e0093c024d5e1f03b8d37cbb26fafbd1004cff2c08179e
SOURCE_SHA256 omarchy-launch-tui f53f3f4747be5e19df5fc1e2fb91786a93c839cec84449a0fc13489a795577c0
INSTALLED_PACKAGE_METADATA /home/test-user/.local/share/mise/installs/opencode/2.4.3/package.json {'name': 'mise-npm-install', 'version': None, 'bin': None, 'dependencies': {'@opencode/cli': '2.4.3'}}
FIXTURE_EXISTS False

~~~~

## a02-portable-prepare · 原脚本、发布包部署与真实客户端帮助

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a02-portable-prepare.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a02-portable-prepare.json)

脚本完成状态：True；用时：37.581 秒。

~~~~text
$ cat /usr/bin/omarchy-agent
#!/bin/bash

# omarchy:summary=Launch the default coding agent in a terminal
# omarchy:args=[--inline] [--pick]
# omarchy:examples=omarchy agent | omarchy agent --inline

inline=false
pick=false

# Flags only. A bare prompt would shadow the subcommands under this group, so
# prompts go through omarchy-agent-prompt, which passes one here as --prompt.
while (($#)); do
  case "$1" in
    --inline)
      inline=true
      shift
      ;;
    --pick)
      pick=true
      shift
      ;;
    --prompt)
      prompt=${2:?--prompt needs a value}
      shift 2
      ;;
    *)
      echo "Unexpected argument: $1" >&2
      echo "To pass a prompt: omarchy agent prompt \"$*\"" >&2
      exit 1
      ;;
  esac
done

# Agents refuse to remember trust for $HOME, so launches from the keybinding or
# menu start in the work directory instead of re-asking on every session.
[[ $PWD == "$HOME" && -d $HOME/Work ]] && cd "$HOME/Work"

agent=$(omarchy-default-agent)

# Omarchy ships without a default, so there is nothing to launch until one is
# picked. --pick offers the choice instead of the error, which is what the
# keybinding wants: a keypress that opens nothing explains nothing.
if [[ -z $agent ]]; then
  [[ $pick == "true" ]] && exec omarchy-menu summon setup.default.agent
  echo "Choose default agent with: omarchy default agent <name>" >&2
  exit 1
fi

# OpenClaw's launcher sets OpenClaw up when the package became the seed before
# this user's OpenClaw moved, so with the package a missing command is its to fix.
if omarchy-cmd-missing "$agent" && ! { [[ $agent == "openclaw" ]] && omarchy-pkg-present openclaw; }; then
  echo "$agent is not installed. Choose an installed agent with: omarchy default agent <name>" >&2
  exit 1
fi

# Agents launched from the keybinding or menu run unattended, so each one starts
# with its own spelling of "don't stop to ask". Pi and Ori have none to skip.
case "$agent" in
opencode)
  command=(opencode --auto)
  [[ -n ${prompt:-} ]] && command+=(--prompt "$prompt")
  ;;
agy)
  command=(agy --dangerously-skip-permissions)
  [[ -n ${prompt:-} ]] && command+=(--prompt-interactive "$prompt")
  ;;
copilot)
  command=(copilot --allow-all)
  [[ -n ${prompt:-} ]] && command+=(--interactive "$prompt")
  ;;
crush)
  # --yolo belongs to the interactive command only; `crush run` never prompts.
  if [[ -n ${prompt:-} ]]; then
    command=(crush run "$prompt")
  else
    command=(crush --yolo)
  fi
  ;;
claude)
  command=(claude --permission-mode auto)
  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")
  ;;
grok)
  command=(grok --permission-mode bypassPermissions)
  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")
  ;;
openclaw)
  # The launcher owns onboarding and the gateway dance: OpenClaw's terminal UI
  # must attach to the running gateway (the embedded `openclaw chat` refuses to
  # start while the gateway owns the state directory). It has no permission
  # prompts to skip, and --message seeds the session while keeping it
  # interactive.
  command=(omarchy-launch-openclaw --tui)
  [[ -n ${prompt:-} ]] && command+=(--message "$prompt")
  ;;
codex)
  command=(codex --approve-for-me)
  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")
  ;;
cursor-agent)
  # --yolo covers commands only; the workspace trust dialog has its own flag.
  # A one-word prompt naming a subcommand (update, login, help) still runs that
  # subcommand after a bare --, so the agent subcommand is named outright, and
  # -- after it keeps a prompt starting with a dash from being read as an option.
  command=(cursor-agent --yolo --trust)
  [[ -n ${prompt:-} ]] && command+=(agent -- "$prompt")
  ;;
hermes)
  if [[ -n ${prompt:-} ]]; then
    command=(env -u HERMES_SESSION_SOURCE hermes chat --yolo --tui "--query=$prompt")
  else
    command=(hermes --yolo)
  fi
  ;;
muse)
  # --approval-mode never skips the tool prompts but keeps Muse's own sandbox.
  command=(muse --approval-mode never)
  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")
  ;;
omp)
  command=(omp --auto-approve)
  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")
  ;;
ori)
  # Ori is a harness launcher, and `ori code` is the agent it runs itself.
  # A prompt alone means one headless turn there, printed after the turn ends,
  # so --interactive is what seeds the session with it and keeps the window.
  command=(ori code)
  [[ -n ${prompt:-} ]] && command+=(--interactive --prompt "$prompt")
  ;;
pi)
  command=(pi)
  [[ -n ${prompt:-} ]] && command+=("$prompt")
  ;;
kimi)
  # --prompt is non-interactive print mode only; it cannot combine with --yolo.
  if [[ -n ${prompt:-} ]]; then
    command=(kimi --prompt "$prompt")
  else
    command=(kimi --yolo)
  fi
  ;;
qwen)
  # Bind the value so a prompt starting with a dash stays literal.
  command=(qwen --yolo)
  [[ -n ${prompt:-} ]] && command+=("--prompt-interactive=$prompt")
  ;;
dsh)
  # The browser UI has no prompt option, and the headless profile would run the
  # prompt with full access in a window that closes with its answer, so a
  # prompt goes to the clipboard below instead.
  command=(env DSH_PERMISSION_MODE=danger-full-access dsh web)
  prompt_via_clipboard="DeepSeek Harness"
  ;;
mcode)
  # The TUI has no no-approval flag; permission options belong to exec mode.
  command=(mcode)
  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")
  ;;
kiro-cli)
  # A positional input seeds the interactive chat; -- keeps a prompt starting
  # with a dash literal.
  command=(kiro-cli chat --trust-all-tools)
  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")
  ;;
freebuff)
  # Freebuff takes no starting prompt and asks no tool permissions, so a
  # prompt goes to the clipboard below instead.
  command=(freebuff)
  prompt_via_clipboard="Freebuff"
  ;;
kilo)
  # Kilo is built on OpenCode and shares its flags. Bind the prompt so one
  # starting with a dash stays literal.
  command=(kilo --auto)
  [[ -n ${prompt:-} ]] && command+=("--prompt=$prompt")
  ;;
devin)
  # A bare positional is a path that opens Devin Desktop, so the prompt
  # always follows --, which starts an interactive session with it.
  command=(devin --permission-mode dangerous --respect-workspace-trust false)
  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")
  ;;
amp)
  # Amp takes its first interactive message from piped input; a positional
  # message is for --execute, which exits after one turn. The binary rides in
  # as $0 so a user install below can replace it.
  if [[ -n ${prompt:-} ]]; then
    command=(bash -c 'printf "%s\n" "$1" | exec "$0" --dangerously-allow-all' amp "$prompt")
  else
    command=(amp --dangerously-allow-all)
  fi
  ;;
commandcode)
  # --yolo skips permission prompts and implies --trust. A positional prompt
  # seeds the interactive session; -- keeps one starting with a dash literal.
  command=(commandcode --yolo)
  [[ -n ${prompt:-} ]] && command+=(-- "$prompt")
  ;;
*)
  echo "Unsupported default agent: $agent" >&2
  exit 1
  ;;
esac

# An agent with no way to take a starting prompt still opens, with the prompt
# on the clipboard to paste as its first message, so a prompted launch from the
# agents panel or a crash report is not lost.
if [[ -n ${prompt:-} && -n ${prompt_via_clipboard:-} ]]; then
  printf '%s' "$prompt" | wl-copy
  omarchy-notification-send -g 󰅇 "$(omarchy-i18n agents.promptOnClipboard "$prompt_via_clipboard")" \
    "$(omarchy-i18n agents.promptOnClipboardBody)"
fi

# omarchy-mise-install's wrappers run `mise use` and `mise x`, current ones on
# lines of their own and older ones after an inline variable; either way
# running one installs the tool it wraps. A symlink is the user's own install.
mise_wrapper() {
  [[ ! -L $1 ]] && head -c 4096 "$1" | grep -qaE 'mise (use|x) '
}

# The user's own install in ~/.local/bin, which omarchy-default-agent counts as
# installed, still wins over mise's lazy shim earlier on PATH, which would
# install and run mise's copy instead. Once mise has installed its own, a
# terminal runs that one, so the launcher does too. OpenClaw's command runs its
# launcher, so its prompt is the only argument that could match the name.
user_install="$HOME/.local/bin/$agent"
if [[ $agent != "openclaw" && -f $user_install && -x $user_install ]] &&
  ! mise_wrapper "$user_install" && ! MISE_OFFLINE=1 mise which "$agent" &>/dev/null; then
  for i in "${!command[@]}"; do
    if [[ ${command[i]} == "$agent" ]]; then
      command[i]=$user_install
      break
    fi
  done
fi

# A new session uses the current selection rather than its parent's account
# pin. Explicit provider homes still override the selection. Carry the new pin
# in the command, since terminals launched through uwsm don't inherit our env.
case "$agent" in
claude) home_env="CLAUDE_CONFIG_DIR" ;;
codex) home_env="CODEX_HOME" ;;
grok) home_env="GROK_HOME" ;;
*) home_env="" ;;
esac
if [[ -n $home_env ]]; then
  account_pin="OMARCHY_AGENT_${agent^^}_HOME"
  if [[ -v $account_pin && ${!home_env:-} == "${!account_pin}" ]]; then
    unset "$home_env"
  fi
  unset "$account_pin"
  if [[ -z ${!home_env:-} ]]; then
    home=$(omarchy-agent-account-home "$agent")
    account_env=(env -u "$home_env" "$account_pin=$home")
    [[ -n $home ]] && account_env+=("$home_env=$home")
    command=("${account_env[@]}" "${command[@]}")
  fi
fi

if [[ $inline == "true" ]]; then
  exec "${command[@]}"
else
  # A fixed app-id rather than the default org.omarchy.<binary>, so every agent
  # window shares one class for window rules and themes to single out.
  exec omarchy-launch-tui --app-id=org.omarchy.agent "${command[@]}"
fi

$ cat /usr/bin/omarchy-default-agent
#!/bin/bash

# omarchy:summary=Set and launch the default coding agent
# omarchy:args=[pi|omp|opencode|ori|claude|codex|grok|openclaw|agy|hermes|copilot|crush|cursor-agent|muse|kimi|qwen|dsh|mcode|kiro-cli|freebuff|kilo|devin|amp|commandcode]
# omarchy:examples=omarchy default agent | omarchy default agent codex | omarchy default agent claude

installing=false
if [[ ${1:-} == "--install" ]]; then
  installing=true
  shift
fi

agent_file="$HOME/.config/omarchy/defaults/agent"

if (($# == 0)); then
  if [[ -f $agent_file ]]; then
    read -r agent <"$agent_file"
  fi

  # Silent when unset rather than defaulting: Omarchy picks no agent for you, so
  # the menu leaves every entry unchecked until one is chosen.
  [[ -n ${agent:-} ]] && echo "$agent"
  exit 0
fi

case "$1" in
pi) agent="pi"; name="Pi" ;;
omp | oh-my-pi) agent="omp"; name="Oh My Pi"; agent_package="oh-my-pi" ;;
opencode | open-code) agent="opencode"; name="OpenCode" ;;
ori | openrouter) agent="ori"; name="Ori"; agent_package="ori" ;;
claude | claude-code) agent="claude"; name="Claude Code" ;;
codex) agent="codex"; name="Codex" ;;
crush) agent="crush"; name="Crush" ;;
grok) agent="grok"; name="Grok" ;;
openclaw) agent="openclaw"; name="OpenClaw"; agent_installer="omarchy-install-openclaw-cli" ;;
agy | antigravity | antigravity-cli | gemini | gemini-cli) agent="agy"; name="Antigravity"; agent_package="antigravity-cli" ;;
hermes) agent="hermes"; name="Hermes"; agent_installer="omarchy-install-hermes-cli" ;;
copilot | github-copilot) agent="copilot"; name="GitHub Copilot" ;;
muse | muse-code | musecode) agent="muse"; name="Muse Code" ;;
cursor | cursor-agent) agent="cursor-agent"; name="Cursor CLI" ;;
kimi | kimi-code) agent="kimi"; name="Kimi"; agent_package="npm:@moonshot-ai/kimi-code" ;;
qwen | qwen-code) agent="qwen"; name="Qwen Code" ;;
dsh | deepseek | deepseek-harness)
  agent="dsh"; name="DeepSeek Harness"; agent_package="npm:@deepseek-ai/dsh"
  # Every DSH release so far is a prerelease. A declared "latest" follows the
  # npm latest tag, but `mise use` lists only stable versions unless told to
  # include prereleases.
  agent_prereleases=true
  ;;
mcode | minimax-code | minimax) agent="mcode"; name="MiniMax Code"; agent_tool="npm:@minimax-ai/code"; agent_package="$agent_tool[allow_builds=better-sqlite3]" ;;
kiro-cli | kiro)
  agent="kiro-cli"; name="Kiro CLI"
  # Kiro publishes per-platform archives behind a manifest of the stable release.
  agent_tool="http:kiro-cli"
  agent_package="$agent_tool[platforms_linux_x64_url=https://prod.download.cli.kiro.dev/stable/{{version}}/kirocli-x86_64-linux.tar.gz,platforms_linux_arm64_url=https://prod.download.cli.kiro.dev/stable/{{version}}/kirocli-aarch64-linux.tar.gz,version_list_url=https://prod.download.cli.kiro.dev/stable/latest/manifest.json,version_json_path=.version]"
  ;;
freebuff) agent="freebuff"; name="Freebuff"; agent_package="npm:freebuff" ;;
kilo | kilocode | kilo-code) agent="kilo"; name="Kilo"; agent_package="npm:@kilocode/cli" ;;
devin | devin-cli)
  agent="devin"; name="Devin CLI"
  # Cognition publishes per-platform archives behind a manifest of the current release.
  agent_tool="http:devin"
  agent_package="$agent_tool[platforms_linux_x64_url=https://static.devin.ai/cli/{{ version }}/devin-{{ version }}-x86_64-unknown-linux.tar.gz,platforms_linux_arm64_url=https://static.devin.ai/cli/{{ version }}/devin-{{ version }}-aarch64-unknown-linux.tar.gz,bin_path=bin,version_list_url=https://static.devin.ai/cli/current/manifest.json,version_json_path=.version]"
  ;;
amp | ampcode) agent="amp"; name="Amp" ;;
commandcode | command-code | cmdc) agent="commandcode"; name="Command Code"; agent_package="npm:command-code" ;;
*)
  echo "Usage: omarchy-default-agent <pi|omp|opencode|ori|claude|codex|grok|openclaw|agy|hermes|copilot|crush|cursor-agent|muse|kimi|qwen|dsh|mcode|kiro-cli|freebuff|kilo|devin|amp|commandcode>"
  exit 1
  ;;
esac

agent_package=${agent_package:-$agent}
# Omarchy declares a tool that takes backend options under its bare name, with
# the options inside the declaration's table, because mise drops bracket options
# from a table-valued key. The bracketed package is only for the user's config.
agent_tool=${agent_tool:-$agent_package}

# Hermes and OpenClaw are not mise tools: each is a self-updating runtime in
# the user's home, Hermes the desktop app's and OpenClaw the one its Control
# UI updates. Each has its own installer with the same --check/--now contract
# mise-backed agents get from mise; see omarchy-install-hermes-cli and
# omarchy-install-openclaw-cli.
if [[ -n ${agent_installer:-} ]]; then
  # Not omarchy-cmd-present: a command on PATH says nothing about whether the
  # install behind it finished or runs the sessions omarchy-agent starts.
  # Treating it as installed would skip the floating terminal and run a
  # minutes-long install inside the menu action instead.
  agent_present() { "$agent_installer" --check; }
  agent_install() { "$agent_installer" --now; }
else
  # omarchy-mise-install's wrappers run `mise use` and `mise x`, current ones on
  # lines of their own and older ones after an inline variable; either way
  # running one installs the tool it wraps. A symlink is the user's own install.
  mise_wrapper() {
    [[ ! -L $1 ]] && head -c 4096 "$1" | grep -qaE 'mise (use|x) '
  }

  # Anything at the wrapper's path other than the wrapper is the user's own
  # install, such as the symlink Cursor's installer leaves. A mise copy would
  # only shadow it, since the mise shims precede ~/.local/bin on PATH.
  user_install() {
    [[ -x $HOME/.local/bin/$agent ]] && ! mise_wrapper "$HOME/.local/bin/$agent"
  }
  agent_present() { user_install || mise where "$agent_tool" &>/dev/null; }
  # Omarchy declares the default agents as mise tools, so installing one is
  # enough and leaves the user's config alone. A user who removed the
  # preinstalls, like one without Omarchy's declarations, selects it instead.
  # An npm-backed agent needs node, itself a lazy tool where Omarchy declares
  # it, and mise won't install it as the agent's dependency while it's missing.
  npm_backed() {
    [[ $1 == npm:* || $(mise tool "${1%%\[*}" --backend 2>/dev/null) == npm:* ]]
  }
  agent_install() {
    user_install && return
    if omarchy-mise-default-tools declares "$agent_tool"; then
      if npm_backed "$agent_tool"; then
        mise install node "$agent_tool"
      else
        mise install "$agent_tool"
      fi
    else
      if npm_backed "$agent_package" && ! mise where node &>/dev/null; then
        mise install node || return 1
      fi
      if [[ ${agent_prereleases:-} == "true" ]]; then
        MISE_PRERELEASES=true mise use -g "$agent_package"
      else
        mise use -g "$agent_package"
      fi
    fi
  }
fi

if [[ $installing == "false" ]] && ! agent_present; then
  exec omarchy-launch-floating-terminal-with-presentation omarchy-default-agent --install "$agent"
fi

if ! agent_install; then
  if [[ $installing == "true" && -n ${agent_installer:-} ]]; then
    echo "Could not install $name" >&2
  elif [[ $installing == "true" ]]; then
    echo "Could not install $name with mise" >&2
  else
    echo "Could not set $name as the default coding agent" >&2
  fi
  exit 1
fi

if [[ $agent == "claude" ]]; then
  omarchy-install-chromium-claude 2>/dev/null || true
fi

mkdir -p "$(dirname "$agent_file")"
printf '%s\n' "$agent" >"$agent_file"

if [[ $installing == "true" ]]; then
  printf '\033[2J\033[3J\033[H'
  exec omarchy-agent --inline
else
  exec omarchy-agent
fi

$ cat /usr/bin/omarchy-launch-tui
#!/bin/bash

# omarchy:summary=Launch a TUI command in the default terminal with Omarchy styling
# omarchy:args=[--app-id=<app-id>] <command> [args...]

if [[ ${1:-} == --app-id=* ]]; then
  APP_ID="${1#--app-id=}"
  shift
else
  APP_ID="org.omarchy.$(basename $1)"
fi

exec setsid uwsm-app -- xdg-terminal-exec --app-id=$APP_ID -e "$1" "${@:2}"

INSTALLED_METADATA_PATH /home/test-user/.local/share/mise/installs/opencode/2.4.3/node_modules/@opencode/cli/package.json exists False
ARCHIVE opencode [('package/package.json', 146, '0'), ('package/bin/opencode', 215845040, '0')]
$ /tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode --version
STDOUT:
1.19.6

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS 4.933
$ /tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode --help
STDOUT:

STDERR:
⠀                                ▄     
█▀▀█ █▀▀█ █▀▀█ █▀▀▄ █▀▀▀ █▀▀█ █▀▀█ █▀▀█
█  █ █  █ █▀▀▀ █  █ █    █  █ █  █ █▀▀▀
▀▀▀▀ █▀▀▀ ▀▀▀▀ ▀  ▀ ▀▀▀▀ ▀▀▀▀ ▀▀▀▀ ▀▀▀▀

Commands:
  opencode completion          generate shell completion script
  opencode acp                 start ACP (Agent Client Protocol) server
  opencode mcp                 manage MCP (Model Context Protocol) servers
  opencode [project]           start opencode tui                                          [default]
  opencode attach <url>        attach to a running opencode server
  opencode run [message..]     run opencode with a message
  opencode debug               debugging and troubleshooting tools
  opencode providers           manage AI providers and credentials                   [aliases: auth]
  opencode agent               manage agents
  opencode upgrade [target]    upgrade opencode to the latest or a specific version
  opencode uninstall           uninstall opencode and remove all related files
  opencode serve               starts a headless opencode server
  opencode web                 start opencode server and open web interface
  opencode models [provider]   list all available models
  opencode stats               show token usage and cost statistics
  opencode export [sessionID]  export session data as JSON
  opencode import <file>       import session data from JSON file
  opencode github              manage GitHub agent
  opencode pr <number>         fetch and checkout a GitHub PR branch, then run opencode
  opencode session             manage sessions
  opencode plugin <module>     install plugin and update config                      [aliases: plug]
  opencode db                  database tools

Positionals:
  project  path to start opencode in                                                        [string]

Options:
  -h, --help          show help                                                            [boolean]
  -v, --version       show version number                                                  [boolean]
      --print-logs    print logs to stderr                                                 [boolean]
      --log-level     log level                 [string] [choices: "DEBUG", "INFO", "WARN", "ERROR"]
      --pure          run without external plugins                                         [boolean]
      --port          port to listen on                                        [number] [default: 0]
      --hostname      hostname to listen on                          [string] [default: "127.0.0.1"]
      --mdns          enable mDNS service discovery (defaults hostname to 0.0.0.0)
                                                                          [boolean] [default: false]
      --mdns-domain   custom domain name for mDNS service (default: opencode.local)
                                                                [string] [default: "opencode.local"]
      --cors          additional domains to allow for CORS                     [array] [default: []]
  -m, --model         model to use in the format of provider/model                          [string]
  -c, --continue      continue the last session                                            [boolean]
  -s, --session       session id to continue                                                [string]
      --fork          fork the session when continuing (use with --continue or --session)  [boolean]
      --prompt        prompt to use                                                         [string]
      --agent         agent to use                                                          [string]
      --auto          auto-approve permissions that are not explicitly denied (dangerous!)
                                                                          [boolean] [default: false]
      --mini          start the minimal interactive interface             [boolean] [default: false]
      --no-replay     disable mini session history replay on resume and after resize       [boolean]
      --replay-limit  cap visible mini replay to the newest N messages                      [number]

EXIT_CODE: 0
ELAPSED_SECONDS 4.608
ARCHIVE goose [('.', 0, '5'), ('./goose', 208612352, '0')]
$ /tmp/omarchy-agent-integration-20261202-01/portable/goose/goose --version
STDOUT:
 1.59.0

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS 0.112
$ /tmp/omarchy-agent-integration-20261202-01/portable/goose/goose --help
STDOUT:
An AI agent

Usage: goose [COMMAND]

Commands:
  configure     Configure goose settings
  info          Display goose information
  doctor        Check that your Goose setup is working
  mcp           Run one of the mcp servers bundled with goose
  acp           Run goose as an ACP agent server on stdio
  serve         Start ACP server over HTTP and WebSocket
  session       Start or resume interactive chat sessions [alias: s]
  run           Execute commands from an instruction file or stdin
  recipe        Recipe utilities for validation and deeplinking
  skills        Skill utilities
  plugin        Manage plugins
  schedule      Manage scheduled jobs [alias: sched]
  gateway       Manage gateways for external platform integrations [alias: gw]
  update        Update the goose CLI version
  term          Terminal-integrated goose session
  local-models  Manage local inference models [alias: lm]
  completion    Generate the autocompletion script or Nushell module for the specified shell
  review        Review the current diff using goose
  help          Print this message or the help of the given subcommand(s)

Options:
  -h, --help     Print help
  -V, --version  Print version

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS 0.074
$ /tmp/omarchy-agent-integration-20261202-01/portable/goose/goose run --help
STDOUT:
Execute commands from an instruction file or stdin

Usage: goose run [OPTIONS]

Options:
  -i, --instructions <FILE>
          Path to instruction file containing commands. Use - for stdin.

  -t, --text <TEXT>
          Input text containing commands for goose. Use this in lieu of the instructions argument.

      --recipe <RECIPE_NAME or FULL_PATH_TO_RECIPE_FILE>
          Recipe name to get recipe file or the full path of the recipe file that defines a custom agent configuration. Use --explain to see the recipe's title, description, and parameters.

      --system <TEXT>
          Provide additional system instructions to customize the agent's behavior

      --params <KEY=VALUE>
          Key-value parameters to pass to the recipe file. Can be specified multiple times.

      --sub-recipe <RECIPE>
          Specify sub-recipes to include alongside the main recipe. Can be:
            - Recipe names from GitHub (if GOOSE_RECIPE_GITHUB_REPO is configured)
            - Local file paths to YAML files
          Can be specified multiple times to include multiple sub-recipes.

      --explain
          Show the recipe title, description, and parameters

      --render-recipe
          Print the rendered recipe instead of running it.

  -n, --name <NAME>
          Specify a name for your chat session. When used with --resume, will resume this specific session if it exists.

      --session-id <SESSION_ID>
          Specify a session ID to resume. Requires --resume.

      --path <PATH>
          Legacy parameter for backward compatibility. Extracts session ID from the file path (e.g., '/path/to/20250325_200615.
          jsonl' -> '20250325_200615').

  -s, --interactive
          Continue in interactive mode after processing initial input

      --no-session
          Execute commands without creating or using a session file. Useful for automated runs.

  -r, --resume
          Continue from a previous run, maintaining the execution state and context.

      --stats
          Print generation statistics after the run completes

      --debug
          When enabled, shows complete tool responses without truncation and full paths.

      --max-tool-repetitions <NUMBER>
          Set a limit on how many times the same tool can be called consecutively with identical parameters. Helps prevent infinite loops.

      --max-turns <NUMBER>
          Set a limit on how many turns (iterations) the agent can take without asking for user input to continue.

      --container <CONTAINER_ID>
          Run extensions (stdio and built-in) inside the specified container. The extension must exist in the container. For built-in extensions, goose must be installed inside the container.

      --with-extension <COMMAND>
          Add stdio extensions from full commands with environment variables. Can be specified multiple times. Format: '[name:]ENV1=val1 ENV2=val2 command args...'. Without the optional name, the extension is named after the command, which is the launcher for anything started through one ('npx', 'python', 'uvx', ...); extensions that would end up sharing a name are instead named after their full command line.

      --with-streamable-http-extension <URL>
          Add streamable HTTP extensions from a URL. Can be specified multiple times. Format: 'url...' or 'url... timeout=100' to set up timeout other than default

      --with-builtin <NAME>
          Add one or more builtin extensions that are bundled with goose by specifying their names, comma-separated

      --no-profile
          Don't load your default extensions, only use CLI-specified extensions

  -q, --quiet
          Quiet mode. Suppress non-response output, printing only the model response to stdout

      --output-format <FORMAT>
          Output format (text, json, stream-json)
          
          [default: text]
          [possible values: text, json, stream-json]

      --provider <PROVIDER>
          Override the GOOSE_PROVIDER environment variable for this run. Available providers include openai, anthropic, ollama, databricks, gemini-cli, claude-code, and others.

      --model <MODEL>
          Override the GOOSE_MODEL environment variable for this run. The model must be supported by the specified provider.

  -h, --help
          Print help (see a summary with '-h')

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS 0.072
$ /tmp/omarchy-agent-integration-20261202-01/portable/goose/goose session --help
STDOUT:
Start or resume interactive chat sessions

Usage: goose session [OPTIONS] [COMMAND]

Commands:
  list         List all available sessions
  remove       Remove sessions. Runs interactively if no ID, name, or regex is provided.
  export       Export a session
  import       Import a session from JSON or a Claude Code / Codex / Pi .jsonl
  diagnostics  
  rename       Rename a session
  help         Print this message or the help of the given subcommand(s)

Options:
  -n, --name <NAME>
          Specify a name for your chat session. When used with --resume, will resume this specific session if it exists.

      --session-id <SESSION_ID>
          Specify a session ID to resume. Requires --resume.

      --path <PATH>
          Legacy parameter for backward compatibility. Extracts session ID from the file path (e.g., '/path/to/20250325_200615.
          jsonl' -> '20250325_200615').

  -r, --resume
          Continue from a previous session. If --name or --session-id is provided, resumes that specific session. Otherwise, resumes the most recently used session.

      --fork
          Create a new session by copying all messages from a previous session. Must be used with --resume. If --name or --session-id is provided, forks that specific session. Otherwise, forks the most recently used session.

      --edit
          Open the session's conversation in your editor ($VISUAL / $EDITOR / vi) for modification before resuming. When combined with --fork, creates a new session from the edited result.

      --history
          Show previous messages when resuming a session

      --system <TEXT>
          Provide additional system instructions to customize the agent's behavior

      --debug
          When enabled, shows complete tool responses without truncation and full paths.

      --max-tool-repetitions <NUMBER>
          Set a limit on how many times the same tool can be called consecutively with identical parameters. Helps prevent infinite loops.

      --max-turns <NUMBER>
          Set a limit on how many turns (iterations) the agent can take without asking for user input to continue.

      --container <CONTAINER_ID>
          Run extensions (stdio and built-in) inside the specified container. The extension must exist in the container. For built-in extensions, goose must be installed inside the container.

      --with-extension <COMMAND>
          Add stdio extensions from full commands with environment variables. Can be specified multiple times. Format: '[name:]ENV1=val1 ENV2=val2 command args...'. Without the optional name, the extension is named after the command, which is the launcher for anything started through one ('npx', 'python', 'uvx', ...); extensions that would end up sharing a name are instead named after their full command line.

      --with-streamable-http-extension <URL>
          Add streamable HTTP extensions from a URL. Can be specified multiple times. Format: 'url...' or 'url... timeout=100' to set up timeout other than default

      --with-builtin <NAME>
          Add one or more builtin extensions that are bundled with goose by specifying their names, comma-separated

      --no-profile
          Don't load your default extensions, only use CLI-specified extensions

      --provider <PROVIDER>
          Override the GOOSE_PROVIDER environment variable for this run. Available providers include openai, anthropic, ollama, databricks, gemini-cli, claude-code, and others.

      --model <MODEL>
          Override the GOOSE_MODEL environment variable for this run. The model must be supported by the specified provider.

  -h, --help
          Print help (see a summary with '-h')

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS 0.082

~~~~

## a03-protocol · 两种客户端的完整接口请求与输出

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a03-protocol.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a03-protocol.json)

脚本完成状态：True；用时：43.793 秒。

~~~~text
GOOSE_CONFIG_SYMBOLS ["GOOSE_ADDITIONAL_CONFIG_FILES", "GOOSE_DATABRICKS_CLIENT_REQUEST_IDDATABRICKS_HOSTOPENROUTER_PARAME", "GOOSE_DISABLE_KEYRING", "GOOSE_DISABLE_KEYRINGN", "GOOSE_LOCAL_ENABLE_THINKINGGOOSE_LOCAL_DRAFT_MODEL", "GOOSE_LOCAL_MODEL_SETTINGS", "GOOSE_MODE", "GOOSE_MODEL", "GOOSE_MODELGOOSE_PROVIDERSELECT", "GOOSE_MODELLOCAL_WHISPER_MODELO", "GOOSE_MODES", "GOOSE_PROVIDER", "GOOSE_PROVIDERGOOSE_MODEL", "GOOSE_PROVIDER_SKIP_BACKOFF", "GOOSE_PROVIDER_SKIP_BACKOFFR", "GOOSE_PROVIDER_SKIP_BACKOFFS", "GOOSE_SEARCH_PATHSGOOSE_MODEGOOSE_PROMPT_EDITORGOOSE_PROMPT_EDITOR", "GOOSE_SUBAGENT_MAX_TURNSGOOSE_SUBAGENT_MODELA", "GOOSE_SUBAGENT_MODEL", "GOOSE_SUBAGENT_PROVIDERN", "GOOSE_SYSTEM_PROMPT_FILE_PATHGOOSE_MODEL", "GOOSE_TOOLSHIMGOOSE_TOOLSHIM_OLLAMA_MODELW", "GOOSE_TOOLSHIM_MODELLOCAL_LLM_MODEL", "GOOSE_TOOLSHIM_OLLAMA_MODEL", "OPENAI_API_KEYOPENAI_BASE_URL", "OPENAI_BASE_PATH", "OPENAI_BASE_URL", "OPENAI_BASE_URLM", "OPENAI_HOST", "OPENAI_HOSTOPENAI_BASE_URL", "OPENAI_HOSTOPENAI_ORGANIZATIONOPENAI_PROJECTOPENAI_CUSTOM_HEADERS", "OPENAI_HOSTS", "OPENAI_TRANSCRIPTION_MODELELEVENLABS_TRANSCRIPTION_MODELGROQ_TRANSC"]
TEST_ENVIRONMENT {"ALL_PROXY": "http://127.0.0.1:36875", "COLORTERM": "truecolor", "DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1000/bus", "DISABLE_TELEMETRY": "1", "DISPLAY": ":0", "GOOSE_CONFIG_DIR": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/goose-config", "GOOSE_DISABLE_KEYRING": "1", "HOME": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/home", "HTTPS_PROXY": "http://127.0.0.1:36875", "HTTP_PROXY": "http://127.0.0.1:36875", "HYPRLAND_INSTANCE_SIGNATURE": "efb50993780079460b0cbed1363e2166a2de1d9f_1796175882_820092075", "LANG": "C.UTF-8", "MISE_CACHE_DIR": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/mise-cache", "MISE_CONFIG_DIR": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/mise-config", "MISE_DATA_DIR": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/mise-data", "NO_COLOR": "1", "NO_PROXY": "127.0.0.1,localhost", "OPENCODE_CONFIG_CONTENT": "{\"$schema\": \"https://opencode.ai/config.json\", \"autoupdate\": false, \"share\": \"disabled\", \"permission\": {\"*\": \"deny\"}, \"provider\": {\"fixture\": {\"npm\": \"@ai-sdk/openai-compatible\", \"name\": \"Synthetic fixture\", \"options\": {\"baseURL\": \"http://127.0.0.1:36875/v1\", \"apiKey\": \"synthetic-fixture-not-a-real-key\"}, \"models\": {\"fixture-model\": {\"name\": \"fixture-model\", \"limit\": {\"context\": 32768, \"output\": 2048}}}}}, \"model\": \"fixture/fixture-model\"}", "OPENCODE_DISABLE_AUTOUPDATE": "true", "OPENCODE_DISABLE_CLAUDE_CODE": "true", "OPENCODE_DISABLE_DEFAULT_PLUGINS": "true", "OPENCODE_DISABLE_MODELS_FETCH": "true", "OPENCODE_DISABLE_PROJECT_CONFIG": "true", "PATH": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/home/test-user/bin:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "TERM": "xterm-256color", "TMPDIR": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/tmp", "WAYLAND_DISPLAY": "wayland-1", "XDG_CACHE_HOME": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/cache", "XDG_CONFIG_HOME": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/home/test-user", "XDG_DATA_HOME": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/data", "XDG_RUNTIME_DIR": "/run/user/1000", "XDG_SESSION_TYPE": "wayland", "XDG_STATE_HOME": "/tmp/omarchy-agent-integration-20261202-01/opencode-protocol/state", "http_proxy": "http://127.0.0.1:36875", "https_proxy": "http://127.0.0.1:36875", "no_proxy": "127.0.0.1,localhost"}
$ /tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode --pure run --format json --model fixture/fixture-model --title 'Omarchy integration fixture' 'OMARCHY_PROTOCOL_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools.'
STDOUT:
{"type":"step_start","timestamp":1796199807246,"sessionID":"ses_dca265156ffeWLBgOj6ZLiTh47","part":{"id":"prt_235d9f7890017gHDmVF51i9SA2","messageID":"msg_235d9d93a001iydK2VHAAtPxSW","sessionID":"ses_dca265156ffeWLBgOj6ZLiTh47","type":"step-start"}}
{"type":"text","timestamp":1796199807293,"sessionID":"ses_dca265156ffeWLBgOj6ZLiTh47","part":{"id":"prt_235d9f7db001w4xV5xwq2b5VR1","messageID":"msg_235d9d93a001iydK2VHAAtPxSW","sessionID":"ses_dca265156ffeWLBgOj6ZLiTh47","type":"text","text":"OMARCHY_PROTOCOL_OK","time":{"start":1796199806941,"end":1796199806980}}}
{"type":"step_finish","timestamp":1796199807293,"sessionID":"ses_dca265156ffeWLBgOj6ZLiTh47","part":{"id":"prt_235d9f82b0014TJbWWjni7Ci6Q","reason":"stop","messageID":"msg_235d9d93a001iydK2VHAAtPxSW","sessionID":"ses_dca265156ffeWLBgOj6ZLiTh47","type":"step-finish","tokens":{"total":15,"input":10,"output":5,"reasoning":0,"cache":{"write":0,"read":0}},"cost":0}}

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS: 31.883
PROVIDER_EVENTS [{"action": "external_connect_denied", "host": "registry.npmjs.org"}, {"request": 1, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "fixture-model", "tool_count": 0, "status": 200}]
TEST_ENVIRONMENT {"ALL_PROXY": "http://127.0.0.1:36299", "COLORTERM": "truecolor", "DBUS_SESSION_BUS_ADDRESS": "unix:path=/run/user/1000/bus", "DISABLE_TELEMETRY": "1", "DISPLAY": ":0", "GOOSE_CONFIG_DIR": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/goose-config", "GOOSE_DISABLE_KEYRING": "1", "GOOSE_MODE": "chat", "GOOSE_MODEL": "gpt-4o", "GOOSE_PROVIDER": "openai", "HOME": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/home", "HTTPS_PROXY": "http://127.0.0.1:36299", "HTTP_PROXY": "http://127.0.0.1:36299", "HYPRLAND_INSTANCE_SIGNATURE": "efb50993780079460b0cbed1363e2166a2de1d9f_1796175882_820092075", "LANG": "C.UTF-8", "MISE_CACHE_DIR": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/mise-cache", "MISE_CONFIG_DIR": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/mise-config", "MISE_DATA_DIR": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/mise-data", "NO_COLOR": "1", "NO_PROXY": "127.0.0.1,localhost", "OPENAI_API_KEY": "synthetic-fixture-not-a-real-key", "OPENAI_BASE_URL": "http://127.0.0.1:36299/v1", "OPENAI_HOST": "http://127.0.0.1:36299", "OPENCODE_DISABLE_AUTOUPDATE": "true", "OPENCODE_DISABLE_CLAUDE_CODE": "true", "OPENCODE_DISABLE_DEFAULT_PLUGINS": "true", "OPENCODE_DISABLE_MODELS_FETCH": "true", "OPENCODE_DISABLE_PROJECT_CONFIG": "true", "PATH": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/home/test-user/bin:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "TERM": "xterm-256color", "TMPDIR": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/tmp", "WAYLAND_DISPLAY": "wayland-1", "XDG_CACHE_HOME": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/cache", "XDG_CONFIG_HOME": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/home/test-user", "XDG_DATA_HOME": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/data", "XDG_RUNTIME_DIR": "/run/user/1000", "XDG_SESSION_TYPE": "wayland", "XDG_STATE_HOME": "/tmp/omarchy-agent-integration-20261202-01/goose-protocol/state", "http_proxy": "http://127.0.0.1:36299", "https_proxy": "http://127.0.0.1:36299", "no_proxy": "127.0.0.1,localhost"}
$ /tmp/omarchy-agent-integration-20261202-01/portable/goose/goose run --no-profile --no-session --output-format json --provider openai --model gpt-4o --text 'OMARCHY_PROTOCOL_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools.'
STDOUT:

    __( O)>  ● new session · openai gpt-4o
   \____)    20261202_1 · /tmp/omarchy-agent-integration-20261202-01/goose-protocol/work
     L L     goose is ready
{
  "messages": [
    {
      "id": null,
      "role": "user",
      "created": 1796199809,
      "content": [
        {
          "type": "text",
          "text": "OMARCHY_PROTOCOL_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."
        }
      ],
      "metadata": {
        "userVisible": true,
        "agentVisible": true
      }
    },
    {
      "id": "chatcmpl_fixture",
      "role": "assistant",
      "created": 1796199809,
      "content": [
        {
          "type": "text",
          "text": "OMARCHY_PROTOCOL_OK"
        }
      ],
      "metadata": {
        "userVisible": true,
        "agentVisible": true,
        "inference": {
          "provider": "openai",
          "requestedModel": "gpt-4o"
        },
        "operations": {
          "llm": {
            "advertised_tools": [
              "load_skill"
            ]
          }
        }
      }
    }
  ],
  "metadata": {
    "total_tokens": 15,
    "input_tokens": 10,
    "output_tokens": 5,
    "cache_read_input_tokens": 0,
    "cache_write_input_tokens": 0,
    "cost_usd": 0.000075,
    "status": "completed"
  }
}

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS: 1.831
PROVIDER_EVENTS [{"action": "external_connect_denied", "host": "models.dev"}, {"request": 1, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "gpt-4o", "tool_count": 0, "status": 200}, {"action": "get_denied", "path": "/v1/models"}, {"request": 2, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "gpt-4o", "tool_count": 1, "status": 200}]

~~~~

## a04-native-integration · 原版拒绝结果、Goose 补丁与工作区命令首轮

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a04-native-integration.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a04-native-integration.json)

脚本完成状态：False；用时：0.835 秒。

~~~~text
DESKTOP_FIXTURE_PROVIDER {"pid": 42983, "url": "http://127.0.0.1:34015"}
$ /usr/bin/omarchy-default-agent goose
STDOUT:
Usage: omarchy-default-agent <pi|omp|opencode|ori|claude|codex|grok|openclaw|agy|hermes|copilot|crush|cursor-agent|muse|kimi|qwen|dsh|mcode|kiro-cli|freebuff|kilo|devin|amp|commandcode>

STDERR:

EXIT_CODE: 1
ELAPSED_SECONDS: 0.058
$ /usr/bin/omarchy-agent --inline
STDOUT:

STDERR:
Unsupported default agent: goose

EXIT_CODE: 1
ELAPSED_SECONDS: 0.063
ADAPTATION_DIFF
--- original/omarchy-default-agent
+++ adapted/omarchy-default-agent
@@ -1,7 +1,7 @@
 #!/bin/bash
 
 # omarchy:summary=Set and launch the default coding agent
-# omarchy:args=[pi|omp|opencode|ori|claude|codex|grok|openclaw|agy|hermes|copilot|crush|cursor-agent|muse|kimi|qwen|dsh|mcode|kiro-cli|freebuff|kilo|devin|amp|commandcode]
+# omarchy:args=[pi|omp|opencode|goose|ori|claude|codex|grok|openclaw|agy|hermes|copilot|crush|cursor-agent|muse|kimi|qwen|dsh|mcode|kiro-cli|freebuff|kilo|devin|amp|commandcode]
 # omarchy:examples=omarchy default agent | omarchy default agent codex | omarchy default agent claude
 
 installing=false
@@ -27,6 +27,7 @@
 pi) agent="pi"; name="Pi" ;;
 omp | oh-my-pi) agent="omp"; name="Oh My Pi"; agent_package="oh-my-pi" ;;
 opencode | open-code) agent="opencode"; name="OpenCode" ;;
+goose) agent="goose"; name="Goose" ;;
 ori | openrouter) agent="ori"; name="Ori"; agent_package="ori" ;;
 claude | claude-code) agent="claude"; name="Claude Code" ;;
 codex) agent="codex"; name="Codex" ;;
@@ -65,7 +66,7 @@
 amp | ampcode) agent="amp"; name="Amp" ;;
 commandcode | command-code | cmdc) agent="commandcode"; name="Command Code"; agent_package="npm:command-code" ;;
 *)
-  echo "Usage: omarchy-default-agent <pi|omp|opencode|ori|claude|codex|grok|openclaw|agy|hermes|copilot|crush|cursor-agent|muse|kimi|qwen|dsh|mcode|kiro-cli|freebuff|kilo|devin|amp|commandcode>"
+  echo "Usage: omarchy-default-agent <pi|omp|opencode|goose|ori|claude|codex|grok|openclaw|agy|hermes|copilot|crush|cursor-agent|muse|kimi|qwen|dsh|mcode|kiro-cli|freebuff|kilo|devin|amp|commandcode>"
   exit 1
   ;;
 esac

$ /bin/bash -n /tmp/omarchy-agent-integration-20261202-01/adapted-bin/omarchy-default-agent
STDOUT:

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS: 0.008
ADAPTATION_DIFF
--- original/omarchy-agent
+++ adapted/omarchy-agent
@@ -56,6 +56,13 @@
 # Agents launched from the keybinding or menu run unattended, so each one starts
 # with its own spelling of "don't stop to ask". Pi and Ori have none to skip.
 case "$agent" in
+goose)
+  if [[ -n ${prompt:-} ]]; then
+    command=(goose run --interactive --text "$prompt")
+  else
+    command=(goose session)
+  fi
+  ;;
 opencode)
   command=(opencode --auto)
   [[ -n ${prompt:-} ]] && command+=(--prompt "$prompt")

$ /bin/bash -n /tmp/omarchy-agent-integration-20261202-01/adapted-bin/omarchy-agent
STDOUT:

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS: 0.014
$ hyprctl dispatch workspace 90
error: [string "return hl.dispatch(workspace 90)"]:1: ')' expected near '90'

 → Note: dispatch in lua is a shorthand for hl.dispatch(...), your syntax might need to be updated.

EXIT_CODE 7
Traceback (most recent call last):
  File "<string>", line 36, in <module>
  File "<walkthrough:a04-native-integration>", line 115, in <module>
AssertionError

~~~~

## a05-desktop-diagnosis · 桌面状态只读诊断

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a05-desktop-diagnosis.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a05-desktop-diagnosis.json)

脚本完成状态：True；用时：0.251 秒。

~~~~text
$ hyprctl --help
usage: hyprctl [flags] <command> [args...|--help]

commands:
    activewindow        → Gets the active window name and its properties
    activeworkspace     → Gets the active workspace and its properties
    animations          → Gets the current config'd info about animations
                          and beziers
    binds               → Lists all registered binds
    clients             → Lists all windows with their properties
    configerrors        → Lists all current config parsing errors
    cursorpos           → Gets the current cursor position in global layout
                          coordinates
    decorations <window_regex> → Lists all decorations and their info
    devices             → Lists all connected keyboards and mice
    dismissnotify [amount] → Dismisses all or up to AMOUNT notifications
    dispatch <dispatcher> [args] → Issue a dispatch to call a keybind
                          dispatcher with arguments
    eval <code>         → Issue a Lua string to execute
    getoption <option>  → Gets the config option status (values)
    globalshortcuts     → Lists all global shortcuts
    hyprpaper ...       → Issue a hyprpaper request
    hyprsunset ...      → Issue a hyprsunset request
    instances           → Lists all running instances of Hyprland with
                          their info
    keyword <name> <value> → Issue a keyword to call a config keyword
                          dynamically
    kill                → Issue a kill to get into a kill mode, where you can
                          kill an app by clicking on it. You can exit it
                          with ESCAPE
    layers              → Lists all the surface layers
    layouts             → Lists all layouts available (including plugin'd ones)
    monitors            → Lists active outputs with their properties,
                          'monitors all' lists active and inactive outputs
    notify ...          → Sends a notification using the built-in Hyprland
                          notification system
    output ...          → Allows you to add and remove fake outputs to your
                          preferred backend
    plugin ...          → Issue a plugin request
    reload [config-only] → Issue a reload to force reload the config. Pass
                          'config-only' to disable monitor reload
    repl [code]         → Enter interactive Lua REPL mode (^D to exit)
                          or issue a Lua string and print the result
    rollinglog          → Prints tail of the log. Also supports -f/--follow
                          option
    setcursor <theme> <size> → Sets the cursor theme and reloads the cursor
                          manager
    seterror <color> <message...> → Sets the hyprctl error string. Color has
                          the same format as in colors in config. Will reset
                          when Hyprland's config is reloaded
    setprop ...         → Sets a window property
    getprop ...         → Gets a window property
    splash              → Get the current splash
    status              → Get internal status information
    switchxkblayout ... → Sets the xkb layout index for a keyboard
    systeminfo          → Get system info
    version             → Prints the hyprland version, meaning flags, commit
                          and branch of build.
    workspacerules      → Lists all workspace rules
    workspaces          → Lists all workspaces with their properties

flags:
    -j                  → Output in JSON
    -r                  → Refresh state after issuing command (e.g. for
                          updating variables)
    --batch             → Execute a batch of commands, separated by ';'
    --instance (-i)     → use a specific instance. Can be either signature or
                          index in hyprctl instances (0, 1, etc)
    --quiet (-q)        → Disable the output of hyprctl

--help:
    Can be used to print command's arguments that did not fit into this page
    (three dots)

STDERR

EXIT_CODE 1
$ hyprctl version
Hyprland 0.56.2 built from branch v0.56.2 at commit efb50993780079460b0cbed1363e2166a2de1d9f clean ([gha] Nix: update inputs).
Date: Wed Aug 5 14:13:21 2026
Tag: v0.56.2, commits: 7661

Libraries:
Hyprgraphics: built against 0.5.1, system has 0.5.1
Hyprutils: built against 0.14.2, system has 0.14.2
Hyprcursor: built against 0.1.13, system has 0.1.13
Hyprlang: built against 0.6.8, system has 0.6.8
Aquamarine: built against 0.15.1, system has 0.15.1

Version ABI string: efb50993780079460b0cbed1363e2166a2de1d9f_aq_0.15_hu_0.14_hg_0.5_hc_0.1_hlg_0.6
no flags were set


STDERR

EXIT_CODE 0
$ hyprctl activeworkspace -j
{
    "id": 11,
    "name": "11",
    "monitor": "VGA-1",
    "monitorID": 0,
    "windows": 8,
    "hasfullscreen": false,
    "lastwindow": "0x559524c00290",
    "lastwindowtitle": "test-user@test-host:~",
    "ispersistent": false,
    "tiledLayout": "dwindle"
}

STDERR

EXIT_CODE 0
CASE_STATE opencode-native default_exists False launches []
CASE_STATE goose-adapted default_exists False launches []
PROVIDER_STATE {"pid": 42983, "url": "http://127.0.0.1:34015"}
PROVIDER_LOG 
PACKAGE_PATH omarchy /usr/bin/omarchy-hyprland-workspace-layout-current
PACKAGE_PATH omarchy /usr/bin/omarchy-hyprland-workspace-layout-default
PACKAGE_PATH omarchy /usr/bin/omarchy-hyprland-workspace-layout-toggle
PACKAGE_PATH omarchy /usr/share/omarchy/bin/omarchy-hyprland-workspace-layout-current
PACKAGE_PATH omarchy /usr/share/omarchy/bin/omarchy-hyprland-workspace-layout-default
PACKAGE_PATH omarchy /usr/share/omarchy/bin/omarchy-hyprland-workspace-layout-toggle
PACKAGE_PATH omarchy /usr/share/omarchy/install/user/first-run/setup-agent.hook
MENU_EXECUTABLE /usr/bin/omarchy-menu size 1507
#!/bin/bash

# omarchy:summary=Control the Omarchy menu (toggle / summon / close / refresh)
# omarchy:args=[toggle|summon|close|refresh|ping] [route]
# omarchy:examples=omarchy menu | omarchy menu toggle system | omarchy menu summon appearance.theme | omarchy menu refresh

# Thin wrapper around the standard plugin IPC surface. The menu is the
# first-party `omarchy.menu` plugin; routes are passed as JSON payload.

set -euo pipefail

verb="${1-toggle}"
route="${2-root}"

menu_payload() {
  jq -nc --arg menu "$1" '{ menu: $menu }'
}

case "$verb" in
  toggle)
    exec omarchy-shell shell toggle omarchy.menu "$(menu_payload "$route")"
    ;;
  summon)
    exec omarchy-shell shell summon omarchy.menu "$(menu_payload "$route")"
    ;;
  close)
    exec omarchy-shell shell hide omarchy.menu
    ;;
  refresh | ping)
    exec omarchy-shell shell call omarchy.menu "$verb" "{}"
    ;;
  -h | --help | help)
    cat <<USAGE
Usage: omarchy menu [verb] [route]

Verbs:
  toggle [route]   Open the menu at <route>, or close it if already open. Default verb.
  summon [route]   Always open the menu (no close-if-visible toggle).
  close            Close the menu if it is visible.
  refresh          Re-parse the menu JSONC files.
  ping             Health check.

Route is an item id (e.g. setup.power) or alias (e.g. power). Defaults to
"root", which opens the top-level menu.
USAGE
    exit 0
    ;;
  *)
    echo "omarchy-menu: unknown verb '$verb'. Try 'omarchy menu --help'." >&2
    exit 2
    ;;
esac


~~~~

## a06-desktop-reference · 已安装配置查找

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a06-desktop-reference.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a06-desktop-reference.json)

脚本完成状态：True；用时：0.18 秒。

~~~~text

~~~~

## a07-settings-reference · 当前 Hyprland Lua 调度依据

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a07-settings-reference.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a07-settings-reference.json)

脚本完成状态：True；用时：0.228 秒。

~~~~text
PACKAGE_CONFIG_PATHS omarchy-settings ["/etc/skel/.config/hypr/autostart.lua", "/etc/skel/.config/hypr/bindings.lua", "/etc/skel/.config/hypr/hyprland.lua", "/etc/skel/.config/hypr/input.lua", "/etc/skel/.config/hypr/looknfeel.lua", "/etc/skel/.config/hypr/monitors.lua", "/etc/skel/.config/omarchy/extensions/omarchy-menu.jsonc", "/etc/skel/.local/state/omarchy/toggles/hypr/flags.lua", "/usr/share/omarchy/config/hypr/autostart.lua", "/usr/share/omarchy/config/hypr/bindings.lua", "/usr/share/omarchy/config/hypr/hyprland.lua", "/usr/share/omarchy/config/hypr/input.lua", "/usr/share/omarchy/config/hypr/looknfeel.lua", "/usr/share/omarchy/config/hypr/monitors.lua", "/usr/share/omarchy/config/omarchy/extensions/omarchy-menu.jsonc", "/usr/share/omarchy/default/hypr/apps.lua", "/usr/share/omarchy/default/hypr/apps/1password.lua", "/usr/share/omarchy/default/hypr/apps/battlenet.lua", "/usr/share/omarchy/default/hypr/apps/bitwarden.lua", "/usr/share/omarchy/default/hypr/apps/browser.lua", "/usr/share/omarchy/default/hypr/apps/captive-portal.lua", "/usr/share/omarchy/default/hypr/apps/davinci-resolve.lua", "/usr/share/omarchy/default/hypr/apps/geforce.lua", "/usr/share/omarchy/default/hypr/apps/hermes.lua", "/usr/share/omarchy/default/hypr/apps/inkscape.lua", "/usr/share/omarchy/default/hypr/apps/jetbrains.lua", "/usr/share/omarchy/default/hypr/apps/localsend.lua", "/usr/share/omarchy/default/hypr/apps/moonlight.lua", "/usr/share/omarchy/default/hypr/apps/omarchy-shell.lua", "/usr/share/omarchy/default/hypr/apps/pip.lua", "/usr/share/omarchy/default/hypr/apps/retroarch.lua", "/usr/share/omarchy/default/hypr/apps/screenshot-selection.lua", "/usr/share/omarchy/default/hypr/apps/steam.lua", "/usr/share/omarchy/default/hypr/apps/system.lua", "/usr/share/omarchy/default/hypr/apps/telegram.lua", "/usr/share/omarchy/default/hypr/apps/terminals.lua", "/usr/share/omarchy/default/hypr/apps/webcam-overlay.lua", "/usr/share/omarchy/default/hypr/autostart.lua", "/usr/share/omarchy/default/hypr/bindings.lua", "/usr/share/omarchy/default/hypr/bindings/applications.lua", "/usr/share/omarchy/default/hypr/bindings/clipboard.lua", "/usr/share/omarchy/default/hypr/bindings/dictation.lua", "/usr/share/omarchy/default/hypr/bindings/input-method.lua", "/usr/share/omarchy/default/hypr/bindings/jis.lua", "/usr/share/omarchy/default/hypr/bindings/media.lua", "/usr/share/omarchy/default/hypr/bindings/tiling.lua", "/usr/share/omarchy/default/hypr/bindings/utilities.lua", "/usr/share/omarchy/default/hypr/bootstrap.lua", "/usr/share/omarchy/default/hypr/dictation-backend.lua", "/usr/share/omarchy/default/hypr/disabled-input-device.lua"]
CONFIG_REFERENCE /etc/skel/.config/hypr/input.lua 54 
-- See https://wiki.hypr.land/Configuring/Advanced-and-Cool/Gestures/
-- hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })

-- Enable touchpad gestures for moving focus (helpful on scrolling layout).
CONFIG_REFERENCE /usr/share/omarchy/config/hypr/input.lua 54 
-- See https://wiki.hypr.land/Configuring/Advanced-and-Cool/Gestures/
-- hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })

-- Enable touchpad gestures for moving focus (helpful on scrolling layout).
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/bindings/tiling.lua 30 

o.bind("SUPER + S", "Toggle scratchpad", hl.dsp.workspace.toggle_special("scratchpad"))
o.bind("SUPER + ALT + S", "Move window to scratchpad", hl.dsp.window.move({ workspace = "special:scratchpad", follow = false }))
o.bind("SUPER + grave", "Toggle Quake console", hl.dsp.workspace.toggle_special("qconsole"))
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/bindings/tiling.lua 31 
o.bind("SUPER + S", "Toggle scratchpad", hl.dsp.workspace.toggle_special("scratchpad"))
o.bind("SUPER + ALT + S", "Move window to scratchpad", hl.dsp.window.move({ workspace = "special:scratchpad", follow = false }))
o.bind("SUPER + grave", "Toggle Quake console", hl.dsp.workspace.toggle_special("qconsole"))
o.bind("SUPER + M", "Minimize window to the dock", "omarchy-hyprland-window-minimize")
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/bindings/tiling.lua 32 
o.bind("SUPER + ALT + S", "Move window to scratchpad", hl.dsp.window.move({ workspace = "special:scratchpad", follow = false }))
o.bind("SUPER + grave", "Toggle Quake console", hl.dsp.workspace.toggle_special("qconsole"))
o.bind("SUPER + M", "Minimize window to the dock", "omarchy-hyprland-window-minimize")
o.bind("SUPER + SHIFT + grave", "Move window to Quake console", hl.dsp.window.move({ workspace = "special:qconsole", follow = false }))
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/bindings/tiling.lua 34 
o.bind("SUPER + M", "Minimize window to the dock", "omarchy-hyprland-window-minimize")
o.bind("SUPER + SHIFT + grave", "Move window to Quake console", hl.dsp.window.move({ workspace = "special:qconsole", follow = false }))

o.bind("SUPER + TAB", "Next workspace", hl.dsp.focus({ workspace = "m+1" }))
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/bindings/tiling.lua 36 

o.bind("SUPER + TAB", "Next workspace", hl.dsp.focus({ workspace = "m+1" }))
o.bind("SUPER + SHIFT + TAB", "Previous workspace", hl.dsp.focus({ workspace = "m-1" }))
o.bind("SUPER + CTRL + TAB", "Former workspace", hl.dsp.focus({ workspace = "previous_per_monitor" }))
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/bindings/tiling.lua 37 
o.bind("SUPER + TAB", "Next workspace", hl.dsp.focus({ workspace = "m+1" }))
o.bind("SUPER + SHIFT + TAB", "Previous workspace", hl.dsp.focus({ workspace = "m-1" }))
o.bind("SUPER + CTRL + TAB", "Former workspace", hl.dsp.focus({ workspace = "previous_per_monitor" }))

CONFIG_REFERENCE /usr/share/omarchy/default/hypr/bindings/tiling.lua 38 
o.bind("SUPER + SHIFT + TAB", "Previous workspace", hl.dsp.focus({ workspace = "m-1" }))
o.bind("SUPER + CTRL + TAB", "Former workspace", hl.dsp.focus({ workspace = "previous_per_monitor" }))

o.bind("SUPER + SHIFT + ALT + LEFT", "Move workspace to left monitor", o.workspaces.move_to_monitor("l"))
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/bindings/tiling.lua 80 

o.bind("SUPER + mouse_down", "Scroll active workspace forward", hl.dsp.focus({ workspace = "m+1" }))
o.bind("SUPER + mouse_up", "Scroll active workspace backward", hl.dsp.focus({ workspace = "m-1" }))

CONFIG_REFERENCE /usr/share/omarchy/default/hypr/bindings/tiling.lua 81 
o.bind("SUPER + mouse_down", "Scroll active workspace forward", hl.dsp.focus({ workspace = "m+1" }))
o.bind("SUPER + mouse_up", "Scroll active workspace backward", hl.dsp.focus({ workspace = "m-1" }))

o.bind("SUPER + mouse:272", "Move window", hl.dsp.window.drag(), { mouse = true })
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/looknfeel.lua 90 
hl.animation({ leaf = "fadeLayersOut", enabled = true, speed = 1.39, bezier = "almostLinear" })
hl.animation({ leaf = "workspaces", enabled = false })

hl.config({
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/monitor-workspaces.lua 269 
  local old = workspace.id
  hl.dispatch(hl.dsp.workspace.change_id({ workspace = tostring(old), id = id }))

  -- A record left under the new id belonged to a workspace that has gone.
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/monitor-workspaces.lua 308 

  for _, workspace in ipairs(hl.get_workspaces()) do
    if regular(workspace) and block_of_id(workspace.id) == block and workspace.monitor
      and workspace.monitor.name == monitor.name and (not best or workspace.id < best) then
CONFIG_REFERENCE /usr/share/omarchy/default/hypr/monitor-workspaces.lua 322 
local function show(monitor, id)
  local workspace = hl.get_workspace(id)

  if workspace and workspace.monitor and workspace.monitor.name ~= monitor.name then
PACKAGE_CONFIG_PATHS hyprland ["/usr/share/hypr/hyprland.lua", "/usr/share/hypr/stubs/hl.meta.lua"]
CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 158 
hl.animation({ leaf = "fadeLayersOut", enabled = true,  speed = 1.39, bezier = "almostLinear" })
hl.animation({ leaf = "workspaces",    enabled = true,  speed = 1.94, bezier = "almostLinear", style = "fade" })
hl.animation({ leaf = "workspacesIn",  enabled = true,  speed = 1.21, bezier = "almostLinear", style = "fade" })
hl.animation({ leaf = "workspacesOut", enabled = true,  speed = 1.94, bezier = "almostLinear", style = "fade" })
CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 159 
hl.animation({ leaf = "workspaces",    enabled = true,  speed = 1.94, bezier = "almostLinear", style = "fade" })
hl.animation({ leaf = "workspacesIn",  enabled = true,  speed = 1.21, bezier = "almostLinear", style = "fade" })
hl.animation({ leaf = "workspacesOut", enabled = true,  speed = 1.94, bezier = "almostLinear", style = "fade" })
hl.animation({ leaf = "zoomFactor",    enabled = true,  speed = 7,    bezier = "quick" })
CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 160 
hl.animation({ leaf = "workspacesIn",  enabled = true,  speed = 1.21, bezier = "almostLinear", style = "fade" })
hl.animation({ leaf = "workspacesOut", enabled = true,  speed = 1.94, bezier = "almostLinear", style = "fade" })
hl.animation({ leaf = "zoomFactor",    enabled = true,  speed = 7,    bezier = "quick" })

CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 166 
-- uncomment all if you wish to use that.
-- hl.workspace_rule({ workspace = "w[tv1]", gaps_out = 0, gaps_in = 0 })
-- hl.workspace_rule({ workspace = "f[1]",   gaps_out = 0, gaps_in = 0 })
-- hl.window_rule({
CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 167 
-- hl.workspace_rule({ workspace = "w[tv1]", gaps_out = 0, gaps_in = 0 })
-- hl.workspace_rule({ workspace = "f[1]",   gaps_out = 0, gaps_in = 0 })
-- hl.window_rule({
--     name  = "no-gaps-wtv1",
CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 277 
    local key = i % 10 -- 10 maps to key 0
    hl.bind(mainMod .. " + " .. key,             hl.dsp.focus({ workspace = i}))
    hl.bind(mainMod .. " + SHIFT + " .. key,     hl.dsp.window.move({ workspace = i }))
end
CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 278 
    hl.bind(mainMod .. " + " .. key,             hl.dsp.focus({ workspace = i}))
    hl.bind(mainMod .. " + SHIFT + " .. key,     hl.dsp.window.move({ workspace = i }))
end

CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 282 
-- Example special workspace (scratchpad)
hl.bind(mainMod .. " + S",         hl.dsp.workspace.toggle_special("magic"))
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.window.move({ workspace = "special:magic" }))

CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 283 
hl.bind(mainMod .. " + S",         hl.dsp.workspace.toggle_special("magic"))
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.window.move({ workspace = "special:magic" }))

-- Scroll through existing workspaces with mainMod + scroll
CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 286 
-- Scroll through existing workspaces with mainMod + scroll
hl.bind(mainMod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mainMod .. " + mouse_up",   hl.dsp.focus({ workspace = "e-1" }))

CONFIG_REFERENCE /usr/share/hypr/hyprland.lua 287 
hl.bind(mainMod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mainMod .. " + mouse_up",   hl.dsp.focus({ workspace = "e-1" }))

-- Move/resize windows with mainMod + LMB/RMB and dragging
DISPATCH_HELP
usage: hyprctl [flags] <command> [args...|--help]

commands:
    activewindow        → Gets the active window name and its properties
    activeworkspace     → Gets the active workspace and its properties
    animations          → Gets the current config'd info about animations
                          and beziers
    binds               → Lists all registered binds
    clients             → Lists all windows with their properties
    configerrors        → Lists all current config parsing errors
    cursorpos           → Gets the current cursor position in global layout
                          coordinates
    decorations <window_regex> → Lists all decorations and their info
    devices             → Lists all connected keyboards and mice
    dismissnotify [amount] → Dismisses all or up to AMOUNT notifications
    dispatch <dispatcher> [args] → Issue a dispatch to call a keybind
                          dispatcher with arguments
    eval <code>         → Issue a Lua string to execute
    getoption <option>  → Gets the config option status (values)
    globalshortcuts     → Lists all global shortcuts
    hyprpaper ...       → Issue a hyprpaper request
    hyprsunset ...      → Issue a hyprsunset request
    instances           → Lists all running instances of Hyprland with
                          their info
    keyword <name> <value> → Issue a keyword to call a config keyword
                          dynamically
    kill                → Issue a kill to get into a kill mode, where you can
                          kill an app by clicking on it. You can exit it
                          with ESCAPE
    layers              → Lists all the surface layers
    layouts             → Lists all layouts available (including plugin'd ones)
    monitors            → Lists active outputs with their properties,
                          'monitors all' lists active and inactive outputs
    notify ...          → Sends a notification using the built-in Hyprland
                          notification system
    output ...          → Allows you to add and remove fake outputs to your
                          preferred backend
    plugin ...          → Issue a plugin request
    reload [config-only] → Issue a reload to force reload the config. Pass
                          'config-only' to disable monitor reload
    repl [code]         → Enter interactive Lua REPL mode (^D to exit)
                          or issue a Lua string and print the result
    rollinglog          → Prints tail of the log. Also supports -f/--follow
                          option
    setcursor <theme> <size> → Sets the cursor theme and reloads the cursor
                          manager
    seterror <color> <message...> → Sets the hyprctl error string. Color has
                          the same format as in colors in config. Will reset
                          when Hyprland's config is reloaded
    setprop ...         → Sets a window property
    getprop ...         → Gets a window property
    splash              → Get the current splash
    status              → Get internal status information
    switchxkblayout ... → Sets the xkb layout index for a keyboard
    systeminfo          → Get system info
    version             → Prints the hyprland version, meaning flags, commit
                          and branch of build.
    workspacerules      → Lists all workspace rules
    workspaces          → Lists all workspaces with their properties

flags:
    -j                  → Output in JSON
    -r                  → Refresh state after issuing command (e.g. for
                          updating variables)
    --batch             → Execute a batch of commands, separated by ';'
    --instance (-i)     → use a specific instance. Can be either signature or
                          index in hyprctl instances (0, 1, etc)
    --quiet (-q)        → Disable the output of hyprctl

--help:
    Can be used to print command's arguments that did not fit into this page
    (three dots)



~~~~

## a08-native-launch · 首轮终端启动与采集超时

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a08-native-launch.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a08-native-launch.json)

脚本完成状态：False；用时：25.262 秒。

~~~~text
$ hyprctl eval 'hl.dispatch(hl.dsp.focus({workspace=12}))'
ok


EXIT_CODE 0
ACTIVE_WORKSPACE {
    "id": 12,
    "name": "12",
    "monitor": "VGA-1",
    "monitorID": 0,
    "windows": 0,
    "hasfullscreen": false,
    "lastwindow": "0x0",
    "lastwindowtitle": "",
    "ispersistent": false,
    "tiledLayout": "dwindle"
}

$ /usr/bin/omarchy-default-agent opencode
STDOUT:

STDERR:
warn: wayland.c:1888: compositor does not implement the xdg-toplevel-icon protocol
warn: osc.c:1191: OSC-66: unsupported: 's' parameter, ignoring

EXIT_CODE: None
ELAPSED_SECONDS: 25.045
Traceback (most recent call last):
  File "<string>", line 36, in <module>
  File "<walkthrough:a08-native-launch>", line 17, in <module>
AssertionError

~~~~

## a09-launch-state · 首轮启动后的状态核对

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a09-launch-state.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a09-launch-state.json)

脚本完成状态：True；用时：0.057 秒。

~~~~text
DEFAULT_STATE opencode-native opencode

LAUNCH_RECORD opencode-native {
  "wrapper_pid": 43281,
  "inherited_cwd": "/tmp/omarchy-agent-integration-20261202-01/opencode-native/work",
  "fixture_cwd": "/tmp/omarchy-agent-integration-20261202-01/opencode-native/work",
  "argv": [
    "/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode",
    "--auto"
  ]
}
TERMINAL_LOG_LENGTH 48202 TAIL                                                                                                                                                                                 \x1b[51;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[52;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[53;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[54;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[55;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[56;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[57;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[58;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[59;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[60;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[61;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[62;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[63;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[64;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[65;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[66;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[67;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[68;1H\x1b[38;2;255;255;255m\x1b[49m                                                                                                                                                                                                                                                                                                                            \x1b[0m\x1b[?2026l
Script done on 2026-12-02 16:28:21+08:00 [COMMAND_EXIT_CODE="0"]

DEFAULT_STATE goose-adapted absent
NEW_WINDOWS []
FIXTURE_PROCESS 42983 /usr/bin/python3 -B /tmp/omarchy-agent-integration-20261202-01/desktop-provider.py 
PROVIDER_LOG 

~~~~

## a10-desktop-async · 调整采集方式后的真实桌面启动

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a10-desktop-async.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a10-desktop-async.json)

脚本完成状态：True；用时：11.28 秒。

~~~~text
$ /usr/bin/omarchy-agent --prompt 'OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools.'
START_STATUS opencode-prompt pid 43426 poll 0
DEFAULT opencode-prompt opencode
$ /tmp/omarchy-agent-integration-20261202-01/adapted-bin/omarchy-default-agent goose
START_STATUS goose-default pid 43529 poll 0
DEFAULT goose-default goose
NEW_WINDOWS [{"address": "0x5595251590a0", "class": "foot", "pid": 43440, "title": "foot", "workspace": {"id": 12, "name": "12"}, "at": [12, 38], "size": [941, 1030]}, {"address": "0x55952582dcc0", "class": "foot", "pid": 43549, "title": "foot", "workspace": {"id": 12, "name": "12"}, "at": [967, 38], "size": [941, 1030]}]
LAUNCH_RECORD opencode-native {
  "wrapper_pid": 43454,
  "inherited_cwd": "/tmp/omarchy-agent-integration-20261202-01/opencode-native/work",
  "fixture_cwd": "/tmp/omarchy-agent-integration-20261202-01/opencode-native/work",
  "argv": [
    "/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode",
    "--auto",
    "--prompt",
    "OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."
  ]
}
LAUNCH_RECORD opencode-native {
  "wrapper_pid": 43281,
  "inherited_cwd": "/tmp/omarchy-agent-integration-20261202-01/opencode-native/work",
  "fixture_cwd": "/tmp/omarchy-agent-integration-20261202-01/opencode-native/work",
  "argv": [
    "/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode",
    "--auto"
  ]
}
LAUNCH_RECORD goose-adapted {
  "wrapper_pid": 43642,
  "inherited_cwd": "/tmp/omarchy-agent-integration-20261202-01/goose-adapted/work",
  "fixture_cwd": "/tmp/omarchy-agent-integration-20261202-01/goose-adapted/work",
  "argv": [
    "/tmp/omarchy-agent-integration-20261202-01/portable/goose/goose",
    "session"
  ]
}

~~~~

## a11-goose-prompt · Goose 初始任务回包及实际参数

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a11-goose-prompt.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a11-goose-prompt.json)

脚本完成状态：True；用时：7.016 秒。

~~~~text
DEFAULT_SESSION_EXIT 0/128k
\x1b]7501;state=idle:app=goose\x1b\\x1b[?2004h\x1b[?2026h
\x1b[K> Enter to send · Ctrl+J newline
\x1b[2C\x1b[?2026l\x1b[?2026h
\x1b[K> 
\x1b[2C\x1b[?2026l\x1b[?2004l
  ✓ extensions ready
  ╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌ 0% 0/128k
\x1b]7501;state=idle:app=goose\x1b\\x1b[?2004h\x1b[?2026h
\x1b[K> Enter to send · Ctrl+J newline
\x1b[2C\x1b[?2026l\x1b[?2026h
\x1b[K> 
\x1b[2C\x1b[?2026l\x1b[?2004l
\x1b]7501;state=clear:app=goose\x1b\
  ● session closed · 20261202_1

Script done on 2026-12-02 16:33:34+08:00 [COMMAND_EXIT_CODE="0"]

$ /tmp/omarchy-agent-integration-20261202-01/adapted-bin/omarchy-agent --prompt 'OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools.'
START_STATUS 0
LAUNCH_RECORD {"wrapper_pid": 44172, "inherited_cwd": "/tmp/omarchy-agent-integration-20261202-01/goose-adapted/work", "fixture_cwd": "/tmp/omarchy-agent-integration-20261202-01/goose-adapted/work", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/goose/goose", "run", "--interactive", "--text", "OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."]}
TERMINAL_OUTPUT Script started on 2026-12-02 16:35:19+08:00 [COMMAND="exec /tmp/omarchy-agent-integration-20261202-01/portable/goose/goose run --interactive --text 'OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools.'" TERM="foot" TTY="/dev/pts/10" COLUMNS="156" LINES="68"]
\x1b]0;🪿 work\x07
    __( O)>  ● new session · openai gpt-4o
   \____)    20261202_2 · /tmp/omarchy-agent-integration-20261202-01/goose-adapted/work
     L L     goose is ready
  ⏳ waiting for extensions to finish loading...
  ✓ extensions ready
\x1b]7501;state=working:app=goose\x1b\OMARCHY_PROTOCOL_OK
\x1b]7501;state=done:app=goose\x1b\  ╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌ 0% 15/128k
\x1b[?2004h\x1b[?2026h
\x1b[K> Enter to send · Ctrl+J newline
\x1b[2C\x1b[?2026l
PROVIDER_EVENTS {"action": "external_connect_denied", "host": "models.dev"}
{"action": "external_connect_denied", "host": "registry.npmjs.org"}
{"request": 1, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "fixture-model", "tool_count": 0, "status": 200}
{"request": 2, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "fixture-model", "tool_count": 0, "status": 200}
{"action": "get_denied", "path": "/v1/models"}
{"action": "external_connect_denied", "host": "models.dev"}
{"request": 3, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "gpt-4o", "tool_count": 0, "status": 200}
{"action": "get_denied", "path": "/v1/models"}
{"request": 4, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "gpt-4o", "tool_count": 17, "status": 200}

TERMINAL_SELECTION /home/test-user/.config/xdg-terminals.list absent
TERMINAL_SELECTION /home/test-user/.config/omarchy/defaults/terminal absent
FOOT_DESKTOP_ENTRY Exec=foot

~~~~

## a12-final-verification · 首次退出状态检查

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a12-final-verification.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a12-final-verification.json)

脚本完成状态：False；用时：0.01 秒。

~~~~text
NATIVE_EXIT_SUMMARY [{"case": "opencode-native", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode", "--auto", "--prompt", "OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."], "normal_exit": false}, {"case": "opencode-native", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode", "--auto"], "normal_exit": true}, {"case": "goose-adapted", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/goose/goose", "run", "--interactive", "--text", "OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."], "normal_exit": true}, {"case": "goose-adapted", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/goose/goose", "session"], "normal_exit": true}]
Traceback (most recent call last):
  File "<string>", line 36, in <module>
  File "<walkthrough:a12-final-verification>", line 14, in <module>
AssertionError: Inspect remaining interactive session before stopping provider

~~~~

## a13-exit-state · OpenCode 会话状态只读核对

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a13-exit-state.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a13-exit-state.json)

脚本完成状态：True；用时：0.1 秒。

~~~~text
REMAINING_WINDOWS [{"address": "0x5595251590a0", "class": "foot", "pid": 43440, "workspace": {"id": 12, "name": "12"}, "title": "OC | OMARCHY_PROTOCOL_OK"}]
LOG_STATE ['/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode', '--auto', '--prompt', 'OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools.'] bytes 224828 ended False
LOG_TEXT_TAIL  ┃ ┃ ┃ /tmp/omarchy-agent-integration- ┃ Build auto fixture-model Synthetic fixture 20261202-01/opencode-native/work ╹▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀ /tmp/omarchy-agent-integration-20261202-01/opencode-native/work 15 (0%) ctrl+p commands OpenCode 1.19.6 
LOG_STATE ['/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode', '--auto'] bytes 48202 ended True
LOG_TEXT_TAIL  
Script done on 2026-12-02 16:28:21+08:00 [COMMAND_EXIT_CODE="0"]

CLOSE_API_REFERENCE ---| "hyprland.start"
---| "input.keyboard.key"
---| "keybinds.submap"
---| "layer.closed"
---| "layer.opened"
---| "monitor.added"
---| "monitor.focused"
---| "monitor.layout_changed"
---| "monitor.removed"
---| "screenshare.state"
---| "window.active"
---| "window.class"
---| "window.close"
---| "window.destroy"
---| "window.fullscreen"
---| "window.kill"
---| "window.move_to_workspace"
---| "window.open"
FAILED_PHASE_OUTPUTS_PRESENT [('final-integrity.json', False), ('native-exits.json', False), ('replay-cli-tests.py', False)]

~~~~

## a14-close-reference · 原生窗口关闭接口依据

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a14-close-reference.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a14-close-reference.json)

脚本完成状态：True；用时：0.066 秒。

~~~~text
TILING_REFERENCE o.bind("SUPER + W", "Close window", hl.dsp.window.close())
o.bind("SUPER + Q", "Close window", hl.dsp.window.close())
o.bind("CTRL + ALT + DELETE", "Close all windows", "omarchy-hyprland-window-close-all")

o.bind("SUPER + J", "Toggle window split", hl.dsp.layout("togglesplit"))
o.bind("SUPER + P", "Pseudo window", hl.dsp.window.pseudo())
o.bind("SUPER + T", "Toggle window floating/tiling", hl.dsp.window.float({ action = "toggle" }))
o.bind("SUPER + F", "Full screen", hl.dsp.window.fullscreen({ mode = "fullscreen" }))
o.bind("SUPER + CTRL + F", "Tiled full screen", "omarchy-hyprland-window-tiled-fullscreen-toggle")
o.bind("SUPER + ALT + F", "Full width", hl.dsp.window.fullscreen({ mode = "maximized" }))
o.bind("SUPER + O", "Pop window out (float & pin)", "omarchy-hyprland-window-pop")
o.bind("SUPER + ALT + Home", "Save window width", "omarchy-hyprland-window-width save")
o.bind("SUPER + Home", "Restore window width", "omarchy-hyprland-window-width restore")
o.bind("SUPER + L", "Cycle workspace layout", "omarchy-hyprland-workspace-layout-toggle")
o.bind("SUPER + ALT + L", "Cycle workspace layout back", "omarchy-hyprland-workspace-layout-toggle back")

o.bind("SUPER + LEFT", "Focus on left window", hl.dsp.focus({ direction = "l" }))
o.bind("SUPER + RIGHT", "Focus on right window", hl.dsp.focus({ direction = "r" }))
o.bind("SUPER + UP", "Focus on above window", hl.dsp.focus({ direction = "u" }))
o.bind("SUPER + DOWN", "Focus on below window", hl.dsp.focus({ direction = "d" }))

-- Each monitor has workspaces 1-10 of its own; see default/hypr/monitor-workspaces.lua.
for workspace = 1, 10 do
  local key = "code:" .. tostring(workspace + 9)
  o.bind("SUPER + " .. key, "Switch to workspace " .. workspace, o.workspaces.focus(workspace))
  o.bind("SUPER + SHIFT + " .. key, "Move window to workspace " .. workspace, o.workspaces.move_window(workspace))
  o.bind("SUPER + SHIFT + ALT + " .. key, "Move window silently to workspace " .. workspace, o.workspaces.move_window(workspace, false))
end

o.bind("SUPER + S", "Toggle scratchpad", hl.dsp.workspace.toggle_special("scratchpad"))
CLOSE_REFERENCE ---@field toggle fun(...): HL.Dispatcher
local __HL_DspGroupNamespace = {}

---@class HL.DspWindowNamespace
---@field alter_zorder fun(...): HL.Dispatcher
---@field bring_to_top fun(...): HL.Dispatcher
---@field center fun(...): HL.Dispatcher
---@field clear_tags fun(...): HL.Dispatcher
---@field close fun(...): HL.Dispatcher
---@field cycle_next fun(...): HL.Dispatcher
---@field deny_from_group fun(...): HL.Dispatcher
---@field drag fun(...): HL.Dispatcher
---@field float fun(...): HL.Dispatcher
---@field fullscreen fun(...): HL.Dispatcher
REMAINING_WINDOWS [{"address": "0x5595251590a0", "class": "foot", "pid": 43440, "workspace": {"id": 12, "name": "12"}, "title": "OC | OMARCHY_PROTOCOL_OK"}]

~~~~

## a15-final-replay · 原生窗口关闭与记录检查

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a15-final-replay.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a15-final-replay.json)

脚本完成状态：False；用时：3.288 秒。

~~~~text
NATIVE_WINDOW_CLOSE {"address": "0x5595251590a0", "pid": 43440, "command": ["hyprctl", "eval", "hl.dispatch(hl.dsp.window.close())"], "stdout": "ok\n", "stderr": "", "exit_code": 0}
NATIVE_EXIT_SUMMARY [{"case": "opencode-native", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode", "--auto", "--prompt", "OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."], "exit_code": null, "log_closed": false}, {"case": "opencode-native", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode", "--auto"], "exit_code": 0, "log_closed": true}, {"case": "goose-adapted", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/goose/goose", "run", "--interactive", "--text", "OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."], "exit_code": 0, "log_closed": true}, {"case": "goose-adapted", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/goose/goose", "session"], "exit_code": 0, "log_closed": true}]
Traceback (most recent call last):
  File "<string>", line 36, in <module>
  File "<walkthrough:a15-final-replay>", line 25, in <module>
AssertionError: Inspect remaining interactive session before stopping provider

~~~~

## a16-verify-and-replay · 进程核对、完整性验证与独立复跑

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a16-verify-and-replay.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a16-verify-and-replay.json)

脚本完成状态：True；用时：33.197 秒。

~~~~text
LIVE_FIXTURE_CLIENT_PROCESSES []
FINAL_OUTPUTS_BEFORE_WRITE [('final-integrity.json', False), ('native-exits.json', False), ('replay-cli-tests.py', False)]
NATIVE_EXIT_SUMMARY [{"case": "opencode-native", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode", "--auto", "--prompt", "OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."], "exit_code": null, "log_closed": false, "closure": "native terminal window close; client process absent"}, {"case": "opencode-native", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode", "--auto"], "exit_code": 0, "log_closed": true, "closure": "CLI exit"}, {"case": "goose-adapted", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/goose/goose", "run", "--interactive", "--text", "OMARCHY_INTEGRATION_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."], "exit_code": 0, "log_closed": true, "closure": "CLI exit"}, {"case": "goose-adapted", "argv": ["/tmp/omarchy-agent-integration-20261202-01/portable/goose/goose", "session"], "exit_code": 0, "log_closed": true, "closure": "CLI exit"}]
REMAINING_TEST_WINDOWS []
OWNED_PROVIDER_STOPPED 42983
RESTORE_WORKSPACE 11 ok
 0
SYSTEM_INTEGRITY [{"path": "/usr/bin/omarchy-agent", "before": "dcf2e705655ece2abc1ebfa53dcf77fcb732418a2fff3d81c78cf0914b9addbe", "after": "dcf2e705655ece2abc1ebfa53dcf77fcb732418a2fff3d81c78cf0914b9addbe", "unchanged": true}, {"path": "/usr/bin/omarchy-default-agent", "before": "f3001a12767b168877e0093c024d5e1f03b8d37cbb26fafbd1004cff2c08179e", "after": "f3001a12767b168877e0093c024d5e1f03b8d37cbb26fafbd1004cff2c08179e", "unchanged": true}, {"path": "/usr/bin/omarchy-launch-tui", "before": "f53f3f4747be5e19df5fc1e2fb91786a93c839cec84449a0fc13489a795577c0", "after": "f53f3f4747be5e19df5fc1e2fb91786a93c839cec84449a0fc13489a795577c0", "unchanged": true}, {"path": "/home/test-user/.config/omarchy/defaults/agent", "before": "b2d076433612c2ee7f40d95fcfaf3747b79b23b7303860b4c9435f20fe3490da", "after": "b2d076433612c2ee7f40d95fcfaf3747b79b23b7303860b4c9435f20fe3490da", "unchanged": true}]
$ /usr/bin/python3 -B /tmp/omarchy-agent-integration-20261202-01/replay-cli-tests.py
STDOUT:
TEST_ENVIRONMENT {"ALL_PROXY": "http://127.0.0.1:44199", "DISABLE_TELEMETRY": "1", "GOOSE_CONFIG_DIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/goose-config", "GOOSE_DISABLE_KEYRING": "1", "HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/home", "HTTPS_PROXY": "http://127.0.0.1:44199", "HTTP_PROXY": "http://127.0.0.1:44199", "LANG": "C.UTF-8", "MISE_CACHE_DIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/mise-cache", "MISE_CONFIG_DIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/mise-config", "MISE_DATA_DIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/mise-data", "NO_COLOR": "1", "NO_PROXY": "127.0.0.1,localhost", "OPENCODE_CONFIG_CONTENT": "{\"$schema\": \"https://opencode.ai/config.json\", \"autoupdate\": false, \"share\": \"disabled\", \"permission\": {\"*\": \"deny\"}, \"provider\": {\"fixture\": {\"npm\": \"@ai-sdk/openai-compatible\", \"name\": \"Synthetic fixture\", \"options\": {\"baseURL\": \"http://127.0.0.1:44199/v1\", \"apiKey\": \"synthetic-fixture-not-a-real-key\"}, \"models\": {\"fixture-model\": {\"name\": \"fixture-model\", \"limit\": {\"context\": 32768, \"output\": 2048}}}}}, \"model\": \"fixture/fixture-model\"}", "OPENCODE_DISABLE_AUTOUPDATE": "true", "OPENCODE_DISABLE_CLAUDE_CODE": "true", "OPENCODE_DISABLE_DEFAULT_PLUGINS": "true", "OPENCODE_DISABLE_MODELS_FETCH": "true", "OPENCODE_DISABLE_PROJECT_CONFIG": "true", "PATH": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/home/test-user/bin:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/tmp", "XDG_CACHE_HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/cache", "XDG_CONFIG_HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/home/test-user", "XDG_DATA_HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/data", "XDG_STATE_HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/state", "http_proxy": "http://127.0.0.1:44199", "https_proxy": "http://127.0.0.1:44199", "no_proxy": "127.0.0.1,localhost"}
$ /tmp/omarchy-agent-integration-20261202-01/portable/opencode/opencode --pure run --format json --model fixture/fixture-model --title 'Omarchy integration replay' 'OMARCHY_PROTOCOL_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools.'
STDOUT:
{"type":"step_start","timestamp":1796201255485,"sessionID":"ses_dca103450ffeunseKfUt5tU4F0","part":{"id":"prt_235f01172001oiuJswwtuanoKf","messageID":"msg_235efe7a1001jGUjZfFQKssm63","sessionID":"ses_dca103450ffeunseKfUt5tU4F0","type":"step-start"}}
{"type":"text","timestamp":1796201255487,"sessionID":"ses_dca103450ffeunseKfUt5tU4F0","part":{"id":"prt_235f01187001a5ZJfIblkuxC2j","messageID":"msg_235efe7a1001jGUjZfFQKssm63","sessionID":"ses_dca103450ffeunseKfUt5tU4F0","type":"text","text":"OMARCHY_PROTOCOL_OK","time":{"start":1796201255303,"end":1796201255325}}}
{"type":"step_finish","timestamp":1796201255488,"sessionID":"ses_dca103450ffeunseKfUt5tU4F0","part":{"id":"prt_235f011bc0015KuGtVsb0bd6bH","reason":"stop","messageID":"msg_235efe7a1001jGUjZfFQKssm63","sessionID":"ses_dca103450ffeunseKfUt5tU4F0","type":"step-finish","tokens":{"total":15,"input":10,"output":5,"reasoning":0,"cache":{"write":0,"read":0}},"cost":0}}

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS: 30.132
PROVIDER_EVENTS [{"action": "external_connect_denied", "host": "registry.npmjs.org"}, {"request": 1, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "fixture-model", "tool_count": 0, "status": 200}]
RESULT opencode PASS /tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/result.json
TEST_ENVIRONMENT {"ALL_PROXY": "http://127.0.0.1:39005", "DISABLE_TELEMETRY": "1", "GOOSE_CONFIG_DIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/goose-config", "GOOSE_DISABLE_KEYRING": "1", "GOOSE_MODE": "chat", "GOOSE_MODEL": "gpt-4o", "GOOSE_PROVIDER": "openai", "HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/home", "HTTPS_PROXY": "http://127.0.0.1:39005", "HTTP_PROXY": "http://127.0.0.1:39005", "LANG": "C.UTF-8", "MISE_CACHE_DIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/mise-cache", "MISE_CONFIG_DIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/mise-config", "MISE_DATA_DIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/mise-data", "NO_COLOR": "1", "NO_PROXY": "127.0.0.1,localhost", "OPENAI_API_KEY": "synthetic-fixture-not-a-real-key", "OPENAI_BASE_URL": "http://127.0.0.1:39005/v1", "OPENAI_HOST": "http://127.0.0.1:39005", "OPENCODE_DISABLE_AUTOUPDATE": "true", "OPENCODE_DISABLE_CLAUDE_CODE": "true", "OPENCODE_DISABLE_DEFAULT_PLUGINS": "true", "OPENCODE_DISABLE_MODELS_FETCH": "true", "OPENCODE_DISABLE_PROJECT_CONFIG": "true", "PATH": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/home/test-user/bin:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/tmp", "XDG_CACHE_HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/cache", "XDG_CONFIG_HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/home/test-user", "XDG_DATA_HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/data", "XDG_STATE_HOME": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/state", "http_proxy": "http://127.0.0.1:39005", "https_proxy": "http://127.0.0.1:39005", "no_proxy": "127.0.0.1,localhost"}
$ /tmp/omarchy-agent-integration-20261202-01/portable/goose/goose run --no-profile --no-session --output-format json --provider openai --model gpt-4o --text 'OMARCHY_PROTOCOL_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools.'
STDOUT:

    __( O)>  ● new session · openai gpt-4o
   \____)    20261202_1 · /tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/work
     L L     goose is ready
{
  "messages": [
    {
      "id": null,
      "role": "user",
      "created": 1796201256,
      "content": [
        {
          "type": "text",
          "text": "OMARCHY_PROTOCOL_CHECK: Reply only OMARCHY_PROTOCOL_OK. Do not use any tools."
        }
      ],
      "metadata": {
        "userVisible": true,
        "agentVisible": true
      }
    },
    {
      "id": "chatcmpl_fixture",
      "role": "assistant",
      "created": 1796201257,
      "content": [
        {
          "type": "text",
          "text": "OMARCHY_PROTOCOL_OK"
        }
      ],
      "metadata": {
        "userVisible": true,
        "agentVisible": true,
        "inference": {
          "provider": "openai",
          "requestedModel": "gpt-4o"
        },
        "operations": {
          "llm": {
            "advertised_tools": [
              "load_skill"
            ]
          }
        }
      }
    }
  ],
  "metadata": {
    "total_tokens": 15,
    "input_tokens": 10,
    "output_tokens": 5,
    "cache_read_input_tokens": 0,
    "cache_write_input_tokens": 0,
    "cost_usd": 0.000075,
    "status": "completed"
  }
}

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS: 1.326
PROVIDER_EVENTS [{"action": "external_connect_denied", "host": "models.dev"}, {"request": 1, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "gpt-4o", "tool_count": 0, "status": 200}, {"action": "get_denied", "path": "/v1/models"}, {"request": 2, "path": "/v1/chat/completions", "synthetic_auth": true, "stream": true, "model": "gpt-4o", "tool_count": 1, "status": 200}]
RESULT goose PASS /tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/result.json
REPLAY_SUMMARY [{"agent": "opencode", "passed": true, "path": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-opencode/result.json"}, {"agent": "goose", "passed": true, "path": "/tmp/omarchy-agent-integration-20261202-01/replay-b3511ebfff8b-goose/result.json"}]

STDERR:

EXIT_CODE: 0
ELAPSED_SECONDS: 32.794

~~~~

## a17-export-evidence · 完整证据导出与最终版本

[输入脚本](../../legacy/agent-integration-walkthrough-20261202-01/stable-run-01/a17-export-evidence.py) · [原始输出 JSON](../../../../../evidence/referenced/experiments/agent-integration-walkthrough-20261202-01/stable-run-01/a17-export-evidence.json)

脚本完成状态：True；用时：0.199 秒。
二进制归档已保存为 [guest-evidence.zip](../../../../../docs/assets/stable-run-01-expanded-evidence.md)，原始传输记录见本项 JSON。


~~~~text
EXPORT_META {"archive_bytes": 50923, "sha256": "a05ba80217bb7d7724a3a75b74d9cbd47abfee0d2a57fdee3d94df73b4fc5bf0", "file_count": 49}
FINAL_VERSION omarchy 4.5.0-3
REMAINING_OWNED_PROCESSES []

~~~~

## 桌面交互记录

1. Goose 首次遥测选项选择 No，界面显示 Telemetry disabled。
2. OpenCode 的 --prompt 文本已填入输入框，按 Enter 后显示固定回包。
3. Goose session 和带任务的交互会话通过 EOF 退出，日志退出码均为 0。
4. OpenCode 的带任务测试通过原生窗口关闭操作结束，随后核对测试进程与窗口均已退出。

[首次交互截图](../../../../../evidence/reviewed-images/case-07.png) · [提交后截图](../../../../../evidence/reviewed-images/case-08.png) · [两组回包截图](../../../../../evidence/reviewed-images/case-09.png)
