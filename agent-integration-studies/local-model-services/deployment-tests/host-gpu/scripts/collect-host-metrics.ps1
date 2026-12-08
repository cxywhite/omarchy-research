param(
  [Parameter(Mandatory=$true)][string]$OutputDirectory,
  [int]$Samples = 60,
  [int]$IntervalSeconds = 1
)
if (Test-Path -LiteralPath $OutputDirectory) { throw "refusing existing output path: $OutputDirectory" }
New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
$gpuCsv = Join-Path $OutputDirectory 'gpu.csv'
$hostCsv = Join-Path $OutputDirectory 'host.csv'
'captured_at,name,utilization_gpu_percent,memory_used_mib,memory_free_mib,power_w' | Set-Content -LiteralPath $gpuCsv -Encoding utf8NoBOM
'captured_at,available_memory_mib,cpu_total_percent' | Set-Content -LiteralPath $hostCsv -Encoding utf8NoBOM
for ($i=0; $i -lt $Samples; $i++) {
  $timestamp = [DateTime]::UtcNow.ToString('o')
  $gpu = & nvidia-smi --query-gpu=name,utilization.gpu,memory.used,memory.free,power.draw --format=csv,noheader,nounits
  "$timestamp,$gpu" | Add-Content -LiteralPath $gpuCsv -Encoding utf8NoBOM
  $counters = Get-Counter '\Memory\Available MBytes','\Processor(_Total)\% Processor Time'
  $available = ($counters.CounterSamples | Where-Object {$_.Path -like '*memory*available mbytes'} | Select-Object -First 1).CookedValue
  $cpu = ($counters.CounterSamples | Where-Object {$_.Path -like '*processor(_total)*'} | Select-Object -First 1).CookedValue
  "$timestamp,$available,$cpu" | Add-Content -LiteralPath $hostCsv -Encoding utf8NoBOM
  if ($i + 1 -lt $Samples) { Start-Sleep -Seconds $IntervalSeconds }
}
@{
  schema = 1
  samples = $Samples
  interval_seconds = $IntervalSeconds
  gpu_csv = $gpuCsv
  host_csv = $hostCsv
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $OutputDirectory 'complete.json') -Encoding utf8NoBOM