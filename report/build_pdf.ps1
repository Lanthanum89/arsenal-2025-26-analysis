# Prints report.html to PDF with headless Microsoft Edge. Run from anywhere:
#   powershell -File report\build_pdf.ps1
# The report uses the charts in ..\figures, so run the notebooks first if the data has changed.
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$html = "file:///" + ((Join-Path $here "report.html") -replace '\\', '/')
$pdf = Join-Path $here "Arsenal_2025-26_season_report.pdf"
$edge = @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $edge) { throw "Microsoft Edge not found" }

# A fresh, throwaway Edge profile each run, so a leftover instance can never block this one
$tag = "afc-report-edge-" + [guid]::NewGuid().ToString("N").Substring(0, 8)
$profileDir = Join-Path $env:TEMP $tag
function Stop-ReportEdge($pattern) {
    Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -like "*$pattern*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

if (Test-Path $pdf) { Remove-Item $pdf }
Start-Process -FilePath $edge -ArgumentList @(
    "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
    "--user-data-dir=`"$profileDir`"", "--print-to-pdf=`"$pdf`"", "`"$html`"") | Out-Null

# Edge can stay alive after printing, so wait for the file to appear and stop growing
$deadline = (Get-Date).AddSeconds(120)
$last = -1
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 700
    if (Test-Path $pdf) {
        $size = (Get-Item $pdf).Length
        if ($size -gt 0 -and $size -eq $last) { break }
        $last = $size
    }
}
Stop-ReportEdge $tag
Start-Sleep -Milliseconds 500
Remove-Item $profileDir -Recurse -Force -ErrorAction SilentlyContinue
if (-not (Test-Path $pdf)) { throw "PDF was not written within 120 seconds" }
Get-Item $pdf | Select-Object Name, Length, LastWriteTime
