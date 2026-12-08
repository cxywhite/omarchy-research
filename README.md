# Omarchy Research

Source-based research into Omarchy's agent integration and Linux system optimizations, with experiment implementations, inputs, results, and reproduction instructions. The findings inform future work on Lingji OS.

## Start with the reports

| Research question | Overview | Implementation and evidence |
| --- | --- | --- |
| What does Omarchy add for agents and local models? | [Agent integration](research-reports/agent-integration/overview.md) | [Agent implementation and evidence](research-reports/agent-integration/implementation-and-evidence.md) |
| What does Omarchy change in system behavior? | [System optimizations](research-reports/system-optimizations/overview.md) | [System implementation and evidence](research-reports/system-optimizations/implementation-and-evidence.md) |

Reports and detailed analyses are written in Chinese. Repository guides and README files are written in English.

## Browse by research topic

| Directory | Contents |
| --- | --- |
| [research-reports](research-reports/README.md) | Two overview reports and their detailed counterparts |
| [agent-integration-studies](agent-integration-studies/README.md) | Client adapters, system knowledge, session routing, local models, and tool-call evidence |
| [system-optimization-studies](system-optimization-studies/README.md) | CPU scheduling, memory boundaries, GPU reclaim, storage paths, and update recovery |
| [source-snapshots](source-snapshots/README.md) | The actual source files, patches, configurations, and licenses cited in the research |
| [reproduction-guides](reproduction-guides/README.md) | External dependencies, isolated setup, and executable test entry points |
| [repository-validation](repository-validation/README.md) | File inventories, provenance, integrity checks, and validation tools |
| [research-archive](research-archive/README.md) | Superseded explanation drafts and preserved alternate records |

```text
Research question
  -> Overview report
  -> Detailed analysis
  -> Study method + implementation + input + result
  -> Pinned source or patch
```

## Reproduce and verify

Run the read-only repository check from the repository root:

```bash
python -B repository-validation/check-repository.py
```

Then choose [agent and local-model testing](reproduction-guides/agent-model-tests/environment-setup.md) or [system benchmarks](reproduction-guides/system-benchmarks/environment-setup.md). Model weights, runtime packages, and machine images are obtained using the pinned download and checksum instructions in [external dependencies](reproduction-guides/external-dependencies.md). New experiment outputs belong in `reproduction-output/`.

Original source files retain their upstream licenses. See [third-party notices](THIRD_PARTY_NOTICES.md) and [data handling](repository-validation/data-handling.md).

<!-- Citation anchors. -->
<a id="omarchy-research"></a>
<a id="两组报告"></a>
<a id="克隆后怎么使用"></a>
<a id="目录"></a>
