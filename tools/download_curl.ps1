# 下载引擎与 CC0 贴图。注意：curl 输出目标使用无空格路径 C:\dsh-tools，完成后移动到项目。
$ErrorActionPreference = 'Continue'
$project = 'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game'
$stage = 'C:\dsh-tools'
$tools = 'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\tools'
$curl = 'C:\Program Files\Git\mingw64\bin\curl.exe'
foreach ($d in @($stage, $tools)) { if (-not (Test-Path $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null } }

function DL($url, $stagedName, $finalName, $expected = 0) {
  $out = Join-Path $stage $stagedName
  $final = Join-Path $tools $finalName
  if (Test-Path $final) {
    $f = Get-Item $final
    if ($expected -gt 0 -and $f.Length -ge $expected) { Write-Output "SKIP $finalName (complete)"; return }
  }
  Write-Output "GET $url"
  & $curl -L --ssl-no-revoke --retry 8 --retry-delay 3 --retry-all-errors -C - -o $out --connect-timeout 20 --max-time 3600 $url 2>&1 | Select-Object -Last 2
  if (Test-Path $out) {
    Copy-Item -Force $out $final
    Write-Output "OK $finalName ($([math]::Round((Get-Item $final).Length/1MB,2))MB)"
  }
}

DL 'https://mirrors.dotsrc.org/mirrors/blender/blender-release/Blender4.5/blender-4.5.5-windows-x64.zip' 'blender.zip' 'blender-4.5.5-windows-x64.zip' 398872872
DL 'https://github.com/godotengine/godot-builds/releases/download/4.5.1-stable/Godot_v4.5.1-stable_win64.exe.zip' 'godot.zip' 'Godot_v4.5.1-stable_win64.exe.zip'
DL 'https://raw.githubusercontent.com/ahujasid/blender-mcp/main/addon.py' 'addon.py' 'blender_mcp_addon.py'

$texDir = Join-Path $project 'src/renderer/assets/textures/pbr'
if (-not (Test-Path $texDir)) { New-Item -ItemType Directory -Path $texDir -Force | Out-Null }
$assets = @('dirt','gravel','brown_mud_02','rock_face','brick_wall_10','blue_metal_plate','wood_table')
$env:NODE_USE_SYSTEM_CA='1'
foreach ($id in $assets) {
  try {
    $meta = Invoke-RestMethod -Uri "https://api.polyhaven.com/files/$id" -TimeoutSec 60
    foreach ($ch in @('diffuse','nor_gl','rough','ao')) {
      $url = $meta.'1k'.$ch.jpg.url
      if (-not $url) { $url = $meta.'1k'.$ch.png.url }
      if (-not $url) { continue }
      $out = Join-Path $texDir "${id}_${ch}.jpg"
      if (-not (Test-Path $out)) {
        & $curl -L --ssl-no-revoke --retry 5 -sS -o $out --connect-timeout 20 --max-time 300 $url 2>&1 | Out-Null
        Write-Output "TEX ${id}_${ch}"
      }
    }
  } catch { Write-Output "META FAIL $id : $($_.Exception.Message)" }
}
Write-Output 'ALL_DONE'
