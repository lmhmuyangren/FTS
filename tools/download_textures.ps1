# 并行下载 Poly Haven CC0 PBR 贴图（1k JPG）。用 pwsh 7 运行。
$ErrorActionPreference = 'Continue'
$curl = 'C:\Program Files\Git\mingw64\bin\curl.exe'
$project = 'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game'
$texDir = Join-Path $project 'src/renderer/assets/textures/pbr'
if (-not (Test-Path $texDir)) { New-Item -ItemType Directory -Path $texDir -Force | Out-Null }
$env:NODE_USE_SYSTEM_CA = '1'

$ids = @('dirt','gravel','brown_mud_02','rock_face','brick_wall_10','blue_metal_plate','wood_table')
$channels = @{ diffuse='Diffuse'; nor_gl='nor_gl'; rough='Rough'; ao='AO' }
$tasks = @()
foreach ($id in $ids) {
  try {
    $meta = Invoke-RestMethod -Uri "https://api.polyhaven.com/files/$id" -TimeoutSec 60
    foreach ($ch in @('diffuse','nor_gl','rough','ao')) {
      $apiCh = $channels[$ch]
      $node = $meta.$apiCh.'1k'
      if (-not $node) { continue }
      $url = $node.jpg.url
      if (-not $url) { $url = $node.png.url }
      if (-not $url) { continue }
      $out = Join-Path $texDir "${id}_${ch}.jpg"
      if (Test-Path $out) { if ((Get-Item $out).Length -gt 1000) { continue } }
      $tasks += [pscustomobject]@{ Id=$id; Ch=$ch; Url=$url; Out=$out }
    }
  } catch { Write-Output "META FAIL ${id}: $($_.Exception.Message)" }
}
Write-Output "DOWNLOADING $($tasks.Count) textures in parallel"
$jobs = @()
foreach ($t in $tasks) {
  $jobs += Start-Job -ScriptBlock {
    param($curlExe,$url,$out)
    & $curlExe -L --ssl-no-revoke --retry 5 --retry-delay 2 --retry-all-errors -sS --connect-timeout 15 --max-time 300 -o $out $url 2>$null
    if (Test-Path $out) { (Get-Item $out).Length } else { 0 }
  } -ArgumentList $curl,$t.Url,$t.Out
}
$ok = 0
foreach ($j in $jobs) {
  $len = Receive-Job $j -Wait
  if ($len -gt 1000) { $ok++ }
  Remove-Job $j
}
Write-Output "DONE: $ok / $($tasks.Count) textures downloaded"
Get-ChildItem $texDir -File | Select-Object Name,@{n='KB';e={[math]::Round($_.Length/1KB)}} | Format-Table -AutoSize
