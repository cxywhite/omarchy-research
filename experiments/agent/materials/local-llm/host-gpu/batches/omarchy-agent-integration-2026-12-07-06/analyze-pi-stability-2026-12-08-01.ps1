param(
  [Parameter(Mandatory)] [string]$ExtractedRunRoot,
  [Parameter(Mandatory)] [string]$PayloadPath,
  [Parameter(Mandatory)] [string]$HostResourcePath,
  [Parameter(Mandatory)] [string]$OutputPath
)

$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $OutputPath) { throw "Refusing to overwrite: $OutputPath" }

function Get-Stats([double[]]$Values) {
  $valid = @($Values | Where-Object { $null -ne $_ })
  if ($valid.Count -eq 0) { return $null }
  $sorted = @($valid | Sort-Object)
  $p95Index = [math]::Max(0, [math]::Ceiling($sorted.Count * 0.95) - 1)
  return [ordered]@{
    n = $valid.Count
    average = [math]::Round(($valid | Measure-Object -Average).Average, 3)
    minimum = [math]::Round(($valid | Measure-Object -Minimum).Minimum, 3)
    maximum = [math]::Round(($valid | Measure-Object -Maximum).Maximum, 3)
    p95 = [math]::Round($sorted[$p95Index], 3)
  }
}

function Read-Case([System.IO.DirectoryInfo]$Directory) {
  $analysisPath = Join-Path $Directory.FullName 'analysis.json'
  $statusPath = Join-Path $Directory.FullName 'status.txt'
  if (-not (Test-Path -LiteralPath $analysisPath) -or -not (Test-Path -LiteralPath $statusPath)) { return $null }
  $analysis = Get-Content -LiteralPath $analysisPath -Raw | ConvertFrom-Json
  $status = @{}
  Get-Content -LiteralPath $statusPath | ForEach-Object {
    if ($_ -match '^([^=]+)=(.*)$') { $status[$matches[1]] = $matches[2] }
  }
  $turnDuration = [double](($analysis.turns.duration_ms | Measure-Object -Sum).Sum)
  $outputTokens = [double](($analysis.turns.usage.output | Measure-Object -Sum).Sum)
  $toolText = @($analysis.tool_results | ForEach-Object { $_.content } | ForEach-Object { $_.text }) -join ''
  $kind = if ($Directory.Name -like 'simple-*') { 'simple' } elseif ($Directory.Name -like 'tool-*') { 'tool' } elseif ($Directory.Name -like 'long-*') { 'long' } elseif ($Directory.Name -like 'pressure-*') { 'pressure' } else { 'other' }
  return [pscustomobject]@{
    name = $Directory.Name
    kind = $kind
    rc = [int]$status.rc
    elapsed_ms = [double]$status.elapsed_ms
    started_epoch = [long]$status.started_epoch
    turn_duration_ms = $turnDuration
    output_tokens = $outputTokens
    output_tokens_per_second = if ($turnDuration -gt 0) { [math]::Round($outputTokens / ($turnDuration / 1000), 3) } else { $null }
    assistant_text = @($analysis.assistant_texts) -join ''
    stop_reasons = @($analysis.turns.stop_reason)
    tool_call_count = [int]$analysis.tool_call_count
    tool_result_count = [int]$analysis.tool_result_count
    tool_error_count = @($analysis.tool_results | Where-Object isError).Count
    fixture_observed = $toolText.Contains('PI_STABILITY_TOOL_FIXTURE_2026_12_08')
    errors = @($analysis.errors)
  }
}

$caseRoot = Join-Path $ExtractedRunRoot 'cases'
if (-not (Test-Path -LiteralPath $caseRoot)) { throw "Cases directory not found: $caseRoot" }
$cases = @(Get-ChildItem -LiteralPath $caseRoot -Directory | ForEach-Object { Read-Case $_ } | Where-Object { $null -ne $_ })
$simple = @($cases | Where-Object kind -eq 'simple')
$tools = @($cases | Where-Object kind -eq 'tool')
$long = @($cases | Where-Object kind -eq 'long')
$pressure = @($cases | Where-Object kind -eq 'pressure')

$payloadRows = @(Get-Content -LiteralPath $PayloadPath | ForEach-Object { $_ | ConvertFrom-Json })
$requests = @($payloadRows | Where-Object { $_.method -eq 'POST' })
$responses = @($payloadRows | Where-Object { $null -ne $_.response_status })
$hostSamples = @(Get-Content -LiteralPath $HostResourcePath | ForEach-Object { $_ | ConvertFrom-Json })
$guestResourcePath = Join-Path $ExtractedRunRoot 'evidence\guest-resource-samples.jsonl'
$guestSamples = if (Test-Path -LiteralPath $guestResourcePath) { @(Get-Content -LiteralPath $guestResourcePath | ForEach-Object { $_ | ConvertFrom-Json }) } else { @() }

$simpleSuccess = @($simple | Where-Object { $_.rc -eq 0 -and $_.assistant_text -match '^PI_STABILITY_OK_[0-9]+$' -and $_.errors.Count -eq 0 })
$toolSuccess = @($tools | Where-Object { $_.rc -eq 0 -and $_.tool_call_count -eq 1 -and $_.tool_result_count -eq 1 -and $_.tool_error_count -eq 0 -and $_.fixture_observed -and $_.errors.Count -eq 0 })
$longComplete = @($long | Where-Object { $_.rc -eq 0 -and $_.assistant_text.TrimEnd().EndsWith('80') -and $_.errors.Count -eq 0 })

$hourBuckets = @($simple | Group-Object { [DateTimeOffset]::FromUnixTimeSeconds($_.started_epoch).ToOffset([TimeSpan]::FromHours(8)).ToString('yyyy-MM-dd HH') } | ForEach-Object {
  [ordered]@{
    hour = $_.Name
    runs = $_.Count
    successes = @($_.Group | Where-Object { $_.rc -eq 0 -and $_.assistant_text -match '^PI_STABILITY_OK_[0-9]+$' }).Count
    elapsed_ms = Get-Stats ([double[]]$_.Group.elapsed_ms)
    turn_duration_ms = Get-Stats ([double[]]$_.Group.turn_duration_ms)
  }
})

$summary = [ordered]@{
  generated_at = (Get-Date).ToString('o')
  cases = $cases
  simple = [ordered]@{
    runs = $simple.Count
    successes = $simpleSuccess.Count
    success_rate = if ($simple.Count) { [math]::Round($simpleSuccess.Count / $simple.Count, 6) } else { $null }
    elapsed_ms = Get-Stats ([double[]]$simple.elapsed_ms)
    turn_duration_ms = Get-Stats ([double[]]$simple.turn_duration_ms)
    output_tokens = Get-Stats ([double[]]$simple.output_tokens)
    output_tokens_per_second = Get-Stats ([double[]]$simple.output_tokens_per_second)
    hourly = $hourBuckets
  }
  tool = [ordered]@{
    runs = $tools.Count
    structured_successes = $toolSuccess.Count
    success_rate = if ($tools.Count) { [math]::Round($toolSuccess.Count / $tools.Count, 6) } else { $null }
    elapsed_ms = Get-Stats ([double[]]$tools.elapsed_ms)
    turn_duration_ms = Get-Stats ([double[]]$tools.turn_duration_ms)
    output_tokens = Get-Stats ([double[]]$tools.output_tokens)
  }
  long_output = [ordered]@{
    runs = $long.Count
    completed_1_through_80 = $longComplete.Count
    completion_rate = if ($long.Count) { [math]::Round($longComplete.Count / $long.Count, 6) } else { $null }
    elapsed_ms = Get-Stats ([double[]]$long.elapsed_ms)
    output_tokens = Get-Stats ([double[]]$long.output_tokens)
  }
  pressure = $pressure
  request_transport = [ordered]@{
    requests = $requests.Count
    responses = $responses.Count
    http_200 = @($responses | Where-Object response_status -eq 200).Count
    http_other = @($responses | Where-Object response_status -ne 200).Count
    max_tokens_256 = @($requests | Where-Object max_tokens -eq 256).Count
    max_tokens_1 = @($requests | Where-Object max_tokens -eq 1).Count
    max_completion_tokens_present = @($requests | Where-Object { $null -ne $_.max_completion_tokens }).Count
    tool_requests = @($requests | Where-Object tools_count -gt 0).Count
    response_headers_ms = Get-Stats ([double[]]$responses.response_headers_ms)
    first_response_chunk_ms = Get-Stats ([double[]]$responses.first_response_chunk_ms)
    response_complete_ms = Get-Stats ([double[]]$responses.response_complete_ms)
  }
  host_resources = [ordered]@{
    samples = $hostSamples.Count
    host_cpu_percent = Get-Stats ([double[]]$hostSamples.host_cpu_percent)
    available_memory_mib_min = ($hostSamples.host_available_memory_mib | Measure-Object -Minimum).Minimum
    server_working_set_mib = Get-Stats ([double[]]@($hostSamples | ForEach-Object { $_.server_working_set_bytes / 1MB }))
    server_threads = Get-Stats ([double[]]$hostSamples.server_threads)
    server_handles = Get-Stats ([double[]]$hostSamples.server_handles)
    vbox_working_set_mib = Get-Stats ([double[]]@($hostSamples | ForEach-Object { $_.vbox_working_set_bytes / 1MB }))
    gpu_utilization_percent = Get-Stats ([double[]]$hostSamples.gpu_utilization_percent)
    gpu_memory_used_mib = Get-Stats ([double[]]$hostSamples.gpu_memory_used_mib)
    gpu_power_w = Get-Stats ([double[]]$hostSamples.gpu_power_w)
    gpu_temperature_c = Get-Stats ([double[]]$hostSamples.gpu_temperature_c)
    llama_cpu_seconds_delta = if ($hostSamples.Count -gt 1) { [math]::Round($hostSamples[-1].server_cpu_seconds - $hostSamples[0].server_cpu_seconds, 3) } else { $null }
    vbox_cpu_seconds_delta = if ($hostSamples.Count -gt 1) { [math]::Round($hostSamples[-1].vbox_cpu_seconds - $hostSamples[0].vbox_cpu_seconds, 3) } else { $null }
  }
  guest_resources = [ordered]@{
    samples = $guestSamples.Count
    loadavg_1m = Get-Stats ([double[]]$guestSamples.loadavg_1m)
    mem_available_mib_min = if ($guestSamples.Count) { [math]::Round((($guestSamples.mem_available_kib | Measure-Object -Minimum).Minimum / 1024), 3) } else { $null }
    pids_current = if ($guestSamples.Count) { Get-Stats ([double[]]$guestSamples.pids_current) } else { $null }
    pids_max_values = @($guestSamples.pids_max | Sort-Object -Unique)
    nofile_soft_values = @($guestSamples.nofile_soft | Sort-Object -Unique)
    nproc_soft_values = @($guestSamples.nproc_soft | Sort-Object -Unique)
  }
  long_term_comparison = if (Test-Path -LiteralPath (Join-Path $ExtractedRunRoot 'evidence\long-term-comparison.txt')) { @(Get-Content -LiteralPath (Join-Path $ExtractedRunRoot 'evidence\long-term-comparison.txt')) } else { @() }
}

$json = $summary | ConvertTo-Json -Depth 12
$stream = [System.IO.File]::Open($OutputPath, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::Read)
try {
  $writer = [System.IO.StreamWriter]::new($stream, [System.Text.UTF8Encoding]::new($false))
  try { $writer.WriteLine($json) } finally { $writer.Dispose() }
} finally {
  if ($stream) { $stream.Dispose() }
}
