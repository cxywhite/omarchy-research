# Repository Validation

This directory contains the inventories, source provenance, integrity tools, and checks for the published research materials.

## Read-only checks

From the repository root:

```bash
python -B repository-validation/check-repository.py
python -B repository-validation/verify-agent-records.py
```

The checks validate file coverage, SHA-256 values, structured result files, research navigation, and cited source-line ranges. They do not start a model or run a system benchmark.

## Inventories and evidence

- [Repository file inventory](file-inventory/repository-files.json)
- [Agent study inventory](file-inventory/agent-study-files.json)
- [System study inventory](file-inventory/system-study-files.json)
- [Source provenance](source-provenance/source-file-map.json)
- [Source snapshot verification](check-results/source-snapshot-verification.json)
- [Experimental value preservation](check-results/result-value-preservation.json)
- [Helper safety tests](check-results/helper-safety-tests.json)
- [Topic organization and preservation checks](check-results/topic-organization.json)
- [Data handling](data-handling.md)

The source inventories use repository-relative paths and public upstream references. Machine-specific working-directory mappings are kept outside the publication repository.

<!-- Citation anchors. -->
<a id="原始结果与发布结果"></a>
<a id="发布核验记录"></a>
<a id="复现帮助脚本"></a>
<a id="引用与材料"></a>
<a id="隐私与来源"></a>
