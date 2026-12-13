# 下载 Blender / Godot / CC0 PBR 贴图。可在受限网络下重复运行（已下载会跳过）。
$ErrorActionPreference = 'Continue'
$project = 'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game'
$tools = 'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\tools'
if (-not (Test-Path $tools)) { New-Item -ItemType Directory -Path $tools -Force | Out-Null }
$env:NODE_USE_SYSTEM_CA = '1'

function Get-File($url, $out) {
  if (Test-Path $out) { $f = Get-Item $out; if ($f.Length -gt 1000) { Write-Output "SKIP $out ($($f.Length))"; return } }
  Write-Output "GET $url -> $out"
  try {
    Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing -TimeoutSec 1800
    Write-Output "OK $out ($((Get-Item $out).Length))"
  } catch { Write-Output "FAIL $url : $($_.Exception.Message)" }
}

# 引擎工具
Get-File 'https://mirrors.dotsrc.org/mirrors/blender/blender-release/Blender4.5/blender-4.5.5-windows-x64.zip' (Join-Path $tools 'blender-4.5.5-windows-x64.zip')
Get-File 'https://github.com/godotengine/godot-builds/releases/download/4.5.1-stable/Godot_v4.5.1-stable_win64.exe.zip' (Join-Path $tools 'Godot_v4.5.1-stable_win64.exe.zip')
Get-File 'https://raw.githubusercontent.com/ahujasid/blender-mcp/main/addon.py' (Join-Path $tools 'blender_mcp_addon.py')

# CC0 PBR 贴图（Poly Haven 官方 API，1k JPG）
$texDir = Join-Path $project 'src/renderer/assets/textures/pbr'
if (-not (Test-Path $texDir)) { New-Item -ItemType Directory -Path $texDir -Force | Out-Null }
$assetIds = @('ground_forest','forest_ground_01','gravel_ground_01','rock_face',
              'concrete_wall_008','metal_plate','wood_planks','fabric',
              'dirt','brown_mud_02','gravel','brick_wall_10','blue_metal_plate','wood_table')
foreach ($id in $assetIds) {
  try {
    $meta = Invoke-RestMethod -Uri "https://api.polyhaven.com/files/$id" -TimeoutSec 60
    $res = $meta.'1k'
    if (-not $res) { Write-Output "NO1K $id"; continue }
    foreach ($channel in @('diffuse','nor_gl','rough','ao','disp')) {
      if (-not $res.$channel) { continue }
      $info = $res.$channel.jpg
      if (-not $info) { $info = $res.$channel.png }
      if (-not $info) { continue }
      $url = $info.url
      $out = Join-Path $texDir "${id}_${channel}.jpg"
      Get-File $url $out
    }
  } catch { Write-Output "META FAIL $id : $($_.Exception.Message)" }
}
Write-Output 'ALL_DONE'
