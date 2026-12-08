# Agent Integration Studies

The studies explain how Omarchy connects agent clients to system knowledge, system events, local-model services, and session state.

| Research area | What to inspect |
| --- | --- |
| [Client adapters](client-adapters/README.md) | Registered client workflows, research-added clients, and adaptation effort |
| [End-to-end client workflows](client-workflow-validation/README.md) | Actual task submission, file tools, output validation, and session recovery |
| [System knowledge and skills](system-knowledge-and-skills/README.md) | Instruction distribution, skill discovery, upgrades, and source switching |
| [System events and session routing](system-events-and-session-routing/README.md) | Crash notification rules, diagnostic handoff, and login-resumption inputs |
| [Command and tool contracts](command-and-tool-contracts/README.md) | Argument preservation, client capabilities, and per-case evidence |
| [Tool and protocol adapters](tool-and-protocol-adapters/README.md) | API compatibility, MCP tools, timeouts, and corrected execution paths |
| [Local-model services](local-model-services/README.md) | Hardware selection, isolation, overlays, lifecycle, priorities, and usage accounting |

For the main conclusions, read the [agent overview](../research-reports/agent-integration/overview.md) and [detailed report](../research-reports/agent-integration/implementation-and-evidence.md). For a new test environment, use the [agent reproduction guide](../reproduction-guides/agent-model-tests/environment-setup.md).

<!-- Citation anchors. -->
<a id="agent-实验实现输入逐轮结果与复现"></a>
<a id="早期参数通知与skills实验"></a>
<a id="本地模型环境"></a>
