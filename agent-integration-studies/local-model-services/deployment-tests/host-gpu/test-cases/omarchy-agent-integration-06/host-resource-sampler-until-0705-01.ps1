param(
  [Parameter(Mandatory)] [string]$OutputPath,
  [Parameter(Mandatory)] [string]$ReadyPath,
  [Parameter(Mandatory)] [string]$CompletePath
)

$ErrorActionPreference = 'Stop'
foreach ($path in @($OutputPath, $ReadyPath, $CompletePath)) {
  if (Test-Path -LiteralPath $path) { throw "Refusing to overwrite: $path" }
}

$endTime = [datetimeoffset]::Parse('2026-12-08T07:05:00+08:00')
$writer = [System.IO.StreamWriter]::new($OutputPath, $false, [System.Text.UTF8Encoding]::new($false))
$cpuCounter = [System.Diagnostics.PerformanceCounter]::new('Processor', '% Processor Time', '_Total')
$memoryCounter = [System.Diagnostics.PerformanceCounter]::new('Memory', 'Available MBytes')
[void]$cpuCounter.NextValue()

try {
  [System.IO.File]::WriteAllText($ReadyPath, "ready_at=$((Get-Date).ToString('o'))`nend_at=$($endTime.ToString('o'))`n", [System.Text.UTF8Encoding]::new($false))
  while ([datetimeoffset]::Now -lt $endTime) {
    $server = Get-Process -Id 2608 -ErrorAction Stop
    $vbox = Get-Process -Name VBoxHeadless -ErrorAction SilentlyContinue |
      Sort-Object WorkingSet64 -Descending |
      Select-Object -First 1
    $gpuParts = @()
    try {
      $gpu = & nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,power.draw,temperature.gpu --format=csv,noheader,nounits
      $gpuParts = $gpu -split ',' | ForEach-Object { $_.Trim() }
    } catch {
      $gpuParts = @($null, $null, $null, $null, $null)
    }
    $sample = [ordered]@{
      timestamp = (Get-Date).ToUniversalTime().ToString('o')
      host_cpu_percent = [math]::Round($cpuCounter.NextValue(), 3)
      host_available_memory_mib = [math]::Round($memoryCounter.NextValue(), 3)
      server_cpu_seconds = [math]::Round($server.CPU, 6)
      server_working_set_bytes = $server.WorkingSet64
      server_threads = $server.Threads.Count
      server_handles = $server.HandleCount
      vbox_pid = if ($vbox) { $vbox.Id } else { $null }
      vbox_cpu_seconds = if ($vbox) { [math]::Round($vbox.CPU, 6) } else { $null }
      vbox_working_set_bytes = if ($vbox) { $vbox.WorkingSet64 } else { $null }
      gpu_utilization_percent = if ($gpuParts.Count -ge 5) { [double]$gpuParts[0] } else { $null }
      gpu_memory_used_mib = if ($gpuParts.Count -ge 5) { [double]$gpuParts[1] } else { $null }
      gpu_memory_total_mib = if ($gpuParts.Count -ge 5) { [double]$gpuParts[2] } else { $null }
      gpu_power_w = if ($gpuParts.Count -ge 5) { [double]$gpuParts[3] } else { $null }
      gpu_temperature_c = if ($gpuParts.Count -ge 5) { [double]$gpuParts[4] } else { $null }
    }
    $writer.WriteLine(($sample | ConvertTo-Json -Compress))
    $writer.Flush()
    Start-Sleep -Seconds 5
  }
  [System.IO.File]::WriteAllText($CompletePath, "completed_at=$((Get-Date).ToString('o'))`n", [System.Text.UTF8Encoding]::new($false))
} finally {
  $cpuCounter.Dispose()
  $memoryCounter.Dispose()
  $writer.Dispose()
}
