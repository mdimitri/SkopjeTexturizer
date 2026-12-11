param(
    [string]$OutputPath = ""
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if ([string]::IsNullOrWhiteSpace($OutputPath)) {
    $OutputPath = Join-Path $repoRoot "assets\facade_element_mesh_atlas.jpg"
}
$progressPath = Join-Path $repoRoot "assets\facade_element_mesh_atlas_progress.jpg"
$meshDataPath = Join-Path $repoRoot "cache\facade_element_meshes.json"
$generatorPath = Join-Path $PSScriptRoot "build_element_atlas_data.mjs"
$rendererPath = Join-Path $PSScriptRoot "ElementAtlasRenderer.cs"

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $OutputPath) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $progressPath) | Out-Null

& node $generatorPath $meshDataPath
if ($LASTEXITCODE -ne 0) {
    throw "Could not generate the low-poly mesh atlas data."
}

Add-Type -AssemblyName System.Drawing
$drawingRuntime = Split-Path ([System.Drawing.Bitmap].Assembly.Location)
$references = @(
    [System.Drawing.Bitmap].Assembly.Location,
    [System.Drawing.RectangleF].Assembly.Location,
    (Join-Path $drawingRuntime "System.Private.Windows.GdiPlus.dll"),
    (Join-Path $drawingRuntime "System.Private.Windows.Core.dll"),
    [System.Linq.Enumerable].Assembly.Location,
    [object].Assembly.Location,
    [Console].Assembly.Location,
    [System.Text.Json.JsonSerializer].Assembly.Location,
    (Join-Path $drawingRuntime "System.Collections.dll"),
    (Join-Path $drawingRuntime "System.Runtime.dll")
)
Add-Type -Path $rendererPath -ReferencedAssemblies $references
try {
    [ElementAtlasRenderer]::Render($meshDataPath, $OutputPath, $progressPath)
}
finally {
    if (Test-Path -LiteralPath $meshDataPath) {
        Remove-Item -LiteralPath $meshDataPath
    }
}
