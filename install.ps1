<#
.SYNOPSIS
Agikit-Wonder PowerShell Native Installer Wrapper
#>
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Installer = Join-Path $ScriptDir "scripts\install.py"
if (Get-Command python3 -ErrorAction SilentlyContinue) {
  & python3 $Installer @args
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
  & python $Installer @args
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
  & py -3 $Installer @args
} else {
  Write-Error "Python 3 is required. Please install Python 3 and ensure it is in PATH."
  exit 1
}
exit $LASTEXITCODE
