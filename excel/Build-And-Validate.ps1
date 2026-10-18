param([string]$ProjectRoot = (Split-Path $PSScriptRoot -Parent))
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $ProjectRoot).Path
$reports = Join-Path $root 'reports'
$inputFile = Join-Path $reports 'weekly_report.xlsx'
$outputFile = Join-Path $reports 'weekly_report.xlsm'
$moduleFile = Join-Path $root 'excel/Automation.bas'
if (!(Test-Path $inputFile)) { throw 'Run python -m pipeline.run before building the Excel workbook.' }
if (Test-Path $outputFile) { throw "Output already exists: $outputFile. Archive it before rebuilding." }
$excel = $null; $book = $null
try {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    $book = $excel.Workbooks.Open($inputFile)
    try { $component = $book.VBProject.VBComponents.Import($moduleFile) }
    catch { throw 'Excel denied VBA project access. This build requires Excel and organization-approved access to its VBA project object model. No security settings were changed.' }
    $book.SaveAs($outputFile, 52)
    $excel.Run("'weekly_report.xlsm'!SupplyChainReporting.WeeklyReport", $reports)
    $book.Save()
    $rowCount = $book.Worksheets.Item('Orders').UsedRange.Rows.Count - 1
    $csvCount = @(Import-Csv (Join-Path $reports 'orders.csv')).Count
    if ($rowCount -ne $csvCount) { throw "Orders row count mismatch: Excel $rowCount; CSV $csvCount" }
    $expected = @(Import-Csv (Join-Path $reports 'kpis.csv'))
    for ($i = 0; $i -lt $expected.Count; $i++) {
        $metric = [string]$book.Worksheets.Item('KPIs').Cells.Item($i + 2, 1).Value2
        if ($metric -ne $expected[$i].metric) { throw "KPI label mismatch at row $($i + 2)" }
        if ($expected[$i].value -ne '') {
            $actual = [double]$book.Worksheets.Item('KPIs').Cells.Item($i + 2, 2).Value2
            $wanted = [double]::Parse($expected[$i].value, [Globalization.CultureInfo]::InvariantCulture)
            if ([Math]::Abs($actual - $wanted) -gt 0.001) { throw "KPI value mismatch: $metric" }
        }
    }
    $pdf = Join-Path $reports ("Weekly-" + (Get-Date -Format 'yyyy-MM-dd') + '.pdf')
    if (!(Test-Path $pdf) -or (Get-Item $pdf).Length -eq 0) { throw 'Excel did not produce a PDF.' }
    $book.Close($false); $book = $null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($outputFile)
    try { if ($null -eq $zip.GetEntry('xl/vbaProject.bin')) { throw 'No embedded VBA project in output workbook.' } }
    finally { $zip.Dispose() }
    @{ status = 'passed'; engine = 'Microsoft Excel'; validated_at = (Get-Date).ToUniversalTime().ToString('o'); orders = $csvCount; kpis = $expected.Count; workbook = $outputFile; pdf = $pdf } |
        ConvertTo-Json | Set-Content (Join-Path $reports 'excel-validation.json')
    Write-Host "Built and validated $outputFile"
}
finally {
    if ($null -ne $book) { $book.Close($false) }
    if ($null -ne $excel) { $excel.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($excel) }
}
