# Export every slide of a PowerPoint deck as a PNG (slide01.png, slide02.png, ...), for the
# pictures of the speaker script. Needs Microsoft PowerPoint (Windows); scripts/build_slides.py
# calls it. PowerPoint is closed afterwards only if this script started it.
#
#   powershell -NoProfile -File scripts/export_slide_images.ps1 -Pptx <deck.pptx> -OutDir <folder> [-Width 1280]
param([Parameter(Mandatory = $true)][string]$Pptx,
      [Parameter(Mandatory = $true)][string]$OutDir,
      [int]$Width = 1280)
$ErrorActionPreference = "Stop"
$running = @(Get-Process POWERPNT -ErrorAction SilentlyContinue).Count -gt 0
New-Item -ItemType Directory -Force $OutDir | Out-Null
Get-ChildItem $OutDir -Filter "slide*.png" | Remove-Item -Force
$app = New-Object -ComObject PowerPoint.Application
try {
  # read-only, no window
  $pres = $app.Presentations.Open((Resolve-Path $Pptx).Path, -1, 0, 0)
  try {
    $height = [int]($Width * $pres.PageSetup.SlideHeight / $pres.PageSetup.SlideWidth)
    foreach ($slide in $pres.Slides) {
      $slide.Export((Join-Path (Resolve-Path $OutDir).Path ("slide{0:D2}.png" -f $slide.SlideIndex)), "PNG", $Width, $height)
    }
  } finally { $pres.Close() }
} finally {
  if (-not $running) { $app.Quit() }
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
Write-Output ("exported {0} slides" -f (Get-ChildItem $OutDir -Filter "slide*.png").Count)
