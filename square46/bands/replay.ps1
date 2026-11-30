param([Parameter(Mandatory)][string]$WorkDirectory, [string]$Python = 'python', [string]$RegenerateDepth27With)
$ErrorActionPreference = 'Stop'
& $Python (Join-Path $PSScriptRoot 'verify.py') $WorkDirectory
if ($LASTEXITCODE -ne 0) { throw 'Band verification failed.' }
Add-Type -Path (Join-Path $PSScriptRoot '../../square33-audit/VCheckRup.cs')
$work = (Resolve-Path -LiteralPath $WorkDirectory).Path
[VCheckRup]::Run((Join-Path $work 'fixed-band.cnf'), (Join-Path $work 'fixed-band.lrat'))
foreach ($case in 0..3) {
    $arguments = @((Join-Path $PSScriptRoot 'depth27.py'), $work, $case)
    if ($RegenerateDepth27With) { $arguments += @('--solver', $RegenerateDepth27With) }
    & $Python @arguments
    if ($LASTEXITCODE -ne 0) { throw "Depth-27 formula construction or proof extraction failed in case $case" }
    [VCheckRup]::Run((Join-Path $work "depth27-$case.cnf"), (Join-Path $work "depth27-$case.lrat"))
}
