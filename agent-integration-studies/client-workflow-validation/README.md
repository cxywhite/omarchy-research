# End-to-End Client Workflow Validation

Trace a task through the Omarchy launcher or generated client configuration, actual tool execution, and session persistence. The records distinguish registered entry points, formal model overlays, and research-added adapters.

| Case | Method and implementation | Recorded result | Acceptance focus |
| --- | --- | --- | --- |
| Skill lifecycle | [job-skill-lifecycle-02.py](scripts/job-skill-lifecycle-02.py) | [Result](results/skill-lifecycle-02.json) | Installation, upgrade, source switching, and preservation of user entries. |
| Codex | [job-codex-omarchy-integration-check-07.py](scripts/job-codex-omarchy-integration-check-07.py) | [Result](results/codex-omarchy-integration-check-11.json) | New sessions, an explicit session, and continuation of the recent session. |
| DSH Web | [job-dsh-omarchy-web-integration-check-21.py](scripts/job-dsh-omarchy-web-integration-check-21.py) | [Result](results/dsh-omarchy-web-integration-check-21.json) | Workspace selection, task submission, local-model requests, and session storage. |
| Pi overlay and tool | [job-pi-formal-path-06.py](scripts/job-pi-formal-path-06.py) | [Result](results/pi-formal-path-06.json) | Formal model configuration and a real file-reading tool. |
| Pi session continuity | [job-pi-session-resume-02.py](scripts/job-pi-session-resume-02.py) | [Result](results/pi-session-resume-02.json) | A second process resumes the context stored by the first. |
| OpenCode | [job-opencode-formal-generator-02.py](scripts/job-opencode-formal-generator-02.py) | [Result](results/opencode-formal-generator-02.json) | Formal generated configuration and the read tool. |
| Qwen Code | [job-qwen-final-answer-11.py](scripts/job-qwen-final-answer-11.py) | [Result](results/qwen-final-answer-11.json) | read_file execution and exact final-answer matching. |
| Cline | [job-cline-research-integration-check-13.py](scripts/job-cline-research-integration-check-13.py) | [Result](results/cline-research-integration-check-13.json) | Research adapter, MCP read/write tasks, and native session recovery. |
| Aider | [job-aider-research-integration-check-06.py](scripts/job-aider-research-integration-check-06.py) | [Result](results/aider-research-integration-check-06.json) | Research adapter, exact file changes, and recovered interaction history. |
| Herdr session hook | [job-herdr-session-hook-integration-check-01.py](scripts/job-herdr-session-hook-integration-check-01.py) | [Result](results/herdr-session-hook-integration-check-01.json) | Event validation and association of client sessions with panes. |
| Login resumption | [job-login-resume-state-machine-integration-check-01.py](scripts/job-login-resume-state-machine-integration-check-01.py) | [Result](results/login-resume-state-machine-integration-check-01.json) | State consumption, argument reconstruction, and failure handling. |

Implementation filenames and result identifiers are retained as traceable experiment identifiers. The Codex launcher procedure was revised in its original script; the result record identifies the successful execution.

[Set up a separate model and client test environment](../../reproduction-guides/agent-model-tests/environment-setup.md)
