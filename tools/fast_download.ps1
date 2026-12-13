# 多源探测 + 多并发 Range 分块下载器。
# 用法: powershell -File fast_download.ps1 -Name godot
# 特性：1) 并发探测多镜像选最快；2) HEAD 拿 Content-Length/Accept-Ranges；3) N 路 Range 并行下载；4) 合并校验。
param(
  [Parameter(Mandatory=$true)][string]$Name,
  [int]$Parts = 8
)
$ErrorActionPreference = 'Continue'
$curl = 'C:\Program Files\Git\mingw64\bin\curl.exe'
$stage = 'C:\dsh-tools'
$tools = 'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\tools'
foreach ($d in @($stage,$tools)) { if (-not (Test-Path $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null } }

# 预置镜像源列表（按优先级）。Godot 4.5.1 win64 zip。
$SOURCES = @{
  godot = @(
    'https://github.com/godotengine/godot-builds/releases/download/4.5.1-stable/Godot_v4.5.1-stable_win64.exe.zip',
    'https://ghfast.top/https://github.com/godotengine/godot-builds/releases/download/4.5.1-stable/Godot_v4.5.1-stable_win64.exe.zip',
    'https://mirror.ghproxy.com/https://github.com/godotengine/godot-builds/releases/download/4.5.1-stable/Godot_v4.5.1-stable_win64.exe.zip'
  )
  blender_mcp = @(
    'https://raw.githubusercontent.com/ahujasid/blender-mcp/main/addon.py',
    'https://ghfast.top/https://raw.githubusercontent.com/ahujasid/blender-mcp/main/addon.py'
  )
}
$TARGET = @{ godot = 'Godot_v4.5.1-stable_win64.exe.zip'; blender_mcp = 'blender_mcp_addon.py' }

function Probe($url) {
  $sw = [Diagnostics.Stopwatch]::StartNew()
  try {
    # 用 Range 前 4KB 探测：既测连通又测是否支持分段
    $out = Join-Path $stage "probe_$([guid]::NewGuid().ToString('N')).bin"
    & $curl -L --ssl-no-revoke -sS --connect-timeout 8 --max-time 25 -r 0-4095 -o $out $url 2>$null | Out-Null
    $sw.Stop()
    if (Test-Path $out) {
      $len = (Get-Item $out).Length; Remove-Item $out -Force
      if ($len -gt 0) { return [pscustomobject]@{ Url=$url; Ms=$sw.ElapsedMilliseconds; Ok=$true } }
    }
    return [pscustomobject]@{ Url=$url; Ms=999999; Ok=$false }
  } catch { return [pscustomobject]@{ Url=$url; Ms=999999; Ok=$false } }
}

function Get-Length($url) {
  $txt = & $curl -L --ssl-no-revoke -sS -I --connect-timeout 10 --max-time 25 $url 2>$null
  $cl = $txt | Select-String -Pattern 'Content-Length:\s*(\d+)' | Select-Object -Last 1
  if ($cl) { return [int64]$cl.Matches[0].Groups[1].Value }
  return 0
}

if (-not $SOURCES.ContainsKey($Name)) { Write-Output "UNKNOWN $Name"; exit 1 }
$urls = $SOURCES[$Name]
$final = Join-Path $tools $TARGET[$Name]

# 1) 并发探测
Write-Output "PROBING $Name ..."
$jobs = @()
foreach ($u in $urls) { $jobs += Start-Job -ScriptBlock { param($uu) & 'C:\Program Files\Git\mingw64\bin\curl.exe' -L --ssl-no-revoke -sS --connect-timeout 8 --max-time 25 -r 0-4095 -o NUL "$uu" 2>$null; $LASTEXITCODE } -ArgumentList $u }
$results = @()
for ($i=0; $i -lt $jobs.Count; $i++) {
  $r = Wait-Job $jobs[$i] -Timeout 35 | Out-Null
  $rc = Receive-Job $jobs[$i]; Remove-Job $jobs[$i]
  $results += [pscustomobject]@{ Url=$urls[$i]; Rc=$rc }
}
$working = $results | Where-Object { $_.Rc -eq 0 }
if (-not $working) { Write-Output "NO WORKING SOURCE"; exit 2 }
$best = $working[0].Url
Write-Output "SELECTED: $best"

$total = Get-Length $best
Write-Output "TOTAL: $total bytes"
if ($total -le 0) { Write-Output "NO LENGTH; fallback single stream"; & $curl -L --ssl-no-revoke -C - -o "$final" "$best"; exit 0 }

# 2) 已有完整文件则跳过
if (Test-Path $final) {
  if ((Get-Item $final).Length -eq $total) { Write-Output "ALREADY COMPLETE"; exit 0 }
}

# 3) 多段并发下载
$chunk = [math]::Ceiling($total / $Parts)
Write-Output "DOWNLOADING in $Parts parts of ~$([math]::Round($chunk/1MB,1))MB"
$pjobs = @()
for ($p=0; $p -lt $Parts; $p++) {
  $start = $p * $chunk
  $end = [math]::Min($total - 1, ($p+1)*$chunk - 1)
  if ($start -gt $end) { continue }
  $partFile = Join-Path $stage "${Name}_part${p}.bin"
  $pjobs += Start-Job -ScriptBlock {
    param($curlExe,$url,$start,$end,$partFile)
    & $curlExe -L --ssl-no-revoke --retry 5 --retry-delay 2 --retry-all-errors -sS --connect-timeout 15 --max-time 1800 -r "$start-$end" -o "$partFile" "$url" 2>$null
    if (Test-Path $partFile) { (Get-Item $partFile).Length } else { 0 }
  } -ArgumentList $curl,$best,$start,$end,$partFile
}
$sizes = @()
for ($p=0; $p -lt $pjobs.Count; $p++) {
  $s = Receive-Job $pjobs[$p] -Wait; $sizes += $s; Remove-Job $pjobs[$p]
  Write-Output "part${p}: $s bytes"
}

# 4) 合并
$out = [IO.File]::Create($final)
for ($p=0; $p -lt $Parts; $p++) {
  $partFile = Join-Path $stage "${Name}_part${p}.bin"
  if (-not (Test-Path $partFile)) { continue }
  $bytes = [IO.File]::ReadAllBytes($partFile)
  $out.Write($bytes, 0, $bytes.Length)
  Remove-Item $partFile -Force
}
$out.Close()
$flen = (Get-Item $final).Length
Write-Output "FINAL: $flen bytes (expected $total)"
if ($flen -eq $total) { Write-Output "SUCCESS $final" } else { Write-Output "SIZE MISMATCH"; exit 3 }
