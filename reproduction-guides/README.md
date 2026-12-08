# Reproduction Guides

These guides connect the archived procedures to a new, isolated test environment. Keep downloaded assets under `external/` and new results under `reproduction-output/`.

| Task | Guide or entry point |
| --- | --- |
| Understand the available test paths | [Reproduction workflows](reproduction-workflows.md) |
| Obtain model weights, runtimes, and machine images | [Pinned external dependencies](external-dependencies.md) |
| Start a local model and test a file tool | [Agent and local-model setup](agent-model-tests/environment-setup.md) |
| Run the minimal file-tool check | [verify-file-tool.py](agent-model-tests/verify-file-tool.py) |
| Prepare the CPU benchmark assets | [prepare-cpu-model.py](system-benchmarks/prepare-cpu-model.py) |
| Run a CPU model benchmark | [run-cpu-model.py](system-benchmarks/run-cpu-model.py) |
| Reproduce CPU, memory, and kernel-function fixtures | [System benchmark setup](system-benchmarks/environment-setup.md) |

Before running an experiment, verify the repository:

```bash
python -B repository-validation/check-repository.py
```

The setup documents record the tested versions, download URLs, checksums, resource conditions, invocation, and expected result checks.
