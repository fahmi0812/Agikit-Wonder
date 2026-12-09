<#
.SYNOPSIS
Agikit-Wonder PowerShell Native Installer Wrapper
#>
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Installer = Join-Path $ScriptDir "scripts\install.py"

function Test-Python($cmdPath) {
  try {
    if (-not $cmdPath) { return $false }
    if ($cmdPath -like "*\WindowsApps\*") { return $false }
    $ver = & $cmdPath --version 2>&1
    if ($LASTEXITCODE -eq 0 -and $ver -match "Python 3") {
      return $true
    }
  } catch {}
  return $false
}

function Resolve-Python {
  foreach ($c in @("python", "python3", "py")) {
    $resolved = Get-Command $c -ErrorAction SilentlyContinue
    if ($resolved) {
      $src = $resolved.Source
      if (Test-Python $src) {
        if ($c -eq "py") {
          return @($src, @("-3"))
        }
        return @($src, @())
      }
    }
  }

  $paths = $env:PATH -split ";"
  foreach ($p in $paths) {
    if (-not $p) { continue }
    if ($p -like "*\WindowsApps*") { continue }
    $cand = Join-Path $p "python.exe"
    if (Test-Python $cand) {
      return @($cand, @())
    }
    $candPy = Join-Path $p "py.exe"
    if (Test-Python $candPy) {
      return @($candPy, @("-3"))
    }
  }
  return $null
}

$pyInfo = Resolve-Python
if ($pyInfo -and $pyInfo.Count -ge 2) {
  $pyExe = $pyInfo[0]
  $pyPrefixArgs = $pyInfo[1]
  Write-Host "Using Python: $pyExe $($pyPrefixArgs -join ' ')"
  & $pyExe @pyPrefixArgs $Installer @args
  exit $LASTEXITCODE
} else {
  Write-Error "Python 3 is required. Please install Python 3 and ensure it is in PATH."
  exit 1
}
