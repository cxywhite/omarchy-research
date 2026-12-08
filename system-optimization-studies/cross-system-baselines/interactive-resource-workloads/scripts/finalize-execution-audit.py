"""Audit every formal record and publish a new final state without changing prior evidence."""
import datetime
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[1]
OUT = WORKSPACE / 'deliverables/2026-12-04/community-system-results'


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def write_new(path, value):
    with path.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
    assert json.loads(path.read_text(encoding='utf-8')) == value


community = load('analysis/paired-community-final-01/rounds.json')
rows = [row for kind in ['cpu', 'expansion', 'mechanism', 'lifecycle'] for row in community[kind]]
rows += load('analysis/paired-model-final-01/rounds.json')
rows += load('analysis/paired-throughput-final-01/rounds.json')
assert len(rows) == 224 and len({row['source'] for row in rows}) == 224
reference = load('analysis/comparison-parameter-contract-01.json')['hardware_fields']['arch4g']
records = []
for row in rows:
    path = ROOT / 'evidence' / row['source']
    evidence = json.loads(path.read_text(encoding='utf-8'))
    assert evidence['status'] == 'passed' and not evidence['stopped_by_host']
    actual = dict(line.split('=', 1) for line in evidence['hardware'].splitlines() if '=' in line)
    assert {key: actual[key] for key in reference} == reference, row['source']
    assert not any(sample['pressure']['windows_low_memory'] for sample in evidence['host_monitor'])
    records.append({'source': row['source'], 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})

plans = []
for machine in ['arch4g', 'omarchy4g']:
    for phase in ['w1', 'w2', 'aux', 'throughput', 'model']:
        ledger = ROOT / 'evidence' / f'matrix-{machine}-{phase}-a.jsonl'
        entries = [json.loads(line) for line in ledger.read_text(encoding='utf-8').splitlines()]
        plan = entries[0]['plan']
        success = {entry['job']['label'] for entry in entries[1:] if entry['exit_code'] == 0}
        if machine == 'arch4g' and phase == 'model':
            retry = ROOT / 'evidence/matrix-arch4g-model-a-continuation-01.jsonl'
            continuation = [json.loads(line) for line in retry.read_text(encoding='utf-8').splitlines()]
            success.update(entry['job']['original_label'] for entry in continuation[1:] if entry['exit_code'] == 0)
        assert success == {job['label'] for job in plan}
        plans.append({'machine': machine, 'phase': phase, 'jobs': len(plan), 'warmups': sum(job['round'] == 'warm' for job in plan)})
assert sum(plan['jobs'] for plan in plans) == 306
assert sum(plan['warmups'] for plan in plans) == 82

original_reports = load('validation/main-reports-before-supplement-01.json')
for item in original_reports:
    data = (WORKSPACE / item['file']).read_bytes()
    assert len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256']

preservation = load('validation/final-preservation-state-01.json')
assert preservation['passed'] and preservation['running_vm_count'] == 0
validation = {
    'formal_records': len(records), 'same_virtual_hardware_fields': list(reference),
    'all_formal_host_low_memory_samples_zero': True, 'matrix_plans': plans,
    'scheduled_successful_jobs': 306, 'scheduled_warmups': 82,
    'source_records': records, 'main_report_files_unchanged': original_reports,
    'passed': True,
}
write_new(ROOT / 'validation/all-formal-contract-final-01.json', validation)

status = {
    'recorded_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'status': 'completed_with_conditional_graphics_not_run',
    'running_operation': None, 'active_shell_session': None,
    'formal_performance_rounds': 224, 'scheduled_warmups': 82,
    'idle_observations': 6, 'process_path_observations': 21,
    'service_identity_records': 2, 'public_formal_rounds': 84,
    'vm_states': {item['name']: item['state'] for item in preservation['virtual_machines']},
    'protected_backup_bytes': preservation['protected_total_bytes'],
    'protected_backup_sha256_verified': True,
    'original_three_metadata_unchanged': True, 'main_reports_unchanged_during_finalization': True,
    'public_entry': '../../../deliverables/2026-12-04/community-system-results/README.md',
    'handoff': 'final-execution-handoff.md',
    'remaining_workloads': [],
    'conditional_graphics': 'Omarchy surfaceless probe used llvmpipe; Arch lacks EGL/Mesa and a desktop. Prerequisites were assessed; no paired frame benchmark was run.',
    'unresolved_diagnostics': [
        'Blocking-wakeup timing varies. Exact host interrupt delivery versus guest responsibility remains unresolved; periodic timing is retained internally.',
        'The guest restore freeze and the subsequent VBoxVMM.DLL reset crash have distinct evidence; neither was attributed to a specific Omarchy kernel function.',
        'Final selected kernel messages contain boot-time timer-stack lines without full surrounding context. No additional diagnosis was inferred from these filtered lines.',
    ],
    'one_time_restore_authorization_consumed': True,
    'one_time_reset_authorization_consumed': True,
    'future_resume_or_reset_authorized': False,
    'preservation_exception_record': '../validation/recovery-authorizations-used-01.json',
    'notes': [
        'VirtualBox consumed working saved-state files during earlier restores. Complete pre-resume disk/config/state protection is retained.',
        'The authorized reset lost running RAM/tmpfs; persistent experiment copies were verified. Never apply an old saved state alone to later changed disks.',
        'Do not replay completed scripts or overwrite result labels. Existing partial-progress status files are historical.',
    ],
}
write_new(ROOT / 'analysis/execution-status-final-01.json', status)
print(json.dumps({'passed': True, 'formal_rounds': 224, 'warmups': 82, 'main_report_files_preserved': 4, 'vm_states': list(status['vm_states'].values())}))
