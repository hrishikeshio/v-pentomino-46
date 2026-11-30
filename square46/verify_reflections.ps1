param([Parameter(Mandatory)][string]$WorkDirectory,[string]$Python='python',[string]$RegenerateWith)
$ErrorActionPreference='Stop'
$paramsList=@((Join-Path $PSScriptRoot 'verify_reflections.py'),$WorkDirectory)
if($RegenerateWith){$paramsList+=@('--regenerate-with',$RegenerateWith)}
& $Python @paramsList
if($LASTEXITCODE -ne 0){throw 'Formula construction or proof extraction failed.'}
Add-Type -Path (Join-Path $PSScriptRoot 'core/VRectSignatures.cs')
$work=(Resolve-Path -LiteralPath $WorkDirectory).Path
$corner=Join-Path $work 'axial-min9.bin'
[VRectSignatures]::Run(9,9,1,$corner)
if((Get-Item -LiteralPath $corner).Length -ne 0){throw 'The 9-square corner admits a one-vacancy configuration.'}
Add-Type -Path (Join-Path $PSScriptRoot '../square33-audit/VCheckRup.cs')
foreach($name in @('axial-420','diagonal-corner-21')){
    [VCheckRup]::Run((Join-Path $work "$name.cnf"),(Join-Path $work "$name.lrat"))
}
