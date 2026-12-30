# HanSeohyun: builds, checks and packs the VRChat avatar without clicking anything.
#   powershell -NoProfile -ExecutionPolicy Bypass -File run.ps1 -Step doctor
# Steps, in this order:  doctor  install  project  import  build  check  export  verify  pack      (all = project ... pack)
# Every step can be run again. Long output goes to <Work>\logs, one line per finished step to <Work>\status.txt.
param(
  [ValidateSet('doctor','install','project','import','build','check','export','verify','pack','all')][string]$Step = 'doctor',
  [string]$Work = '',            # folder for the Unity projects; keep it short and in plain ASCII
  [string]$Unity = ''            # full path of Unity.exe, if it is not found by itself
)
$ErrorActionPreference = 'Stop'; Set-StrictMode -Version 2
$Kit = Split-Path -Parent $MyInvocation.MyCommand.Path; $Win = $env:OS -eq 'Windows_NT'; $UnityVersion = '2022.3.22f1'; $LilRepo = 'https://lilxyzw.github.io/vpm-repos/vpm.json'; $LilName = 'jp.lilxyzw.liltoon'; $LilVersion = '2.4.1'
if (-not $Work) { if ($Win) { $Work = Join-Path "$env:SystemDrive\" 'HanSeohyunWork' } else { $Work = Join-Path $HOME 'HanSeohyunWork' } }
if ($Work -match '[^\x20-\x7e]') { throw "The work folder must have an ASCII path: $Work" }
$Logs = Join-Path $Work 'logs'; $Main = Join-Path $Work 'HanSeohyun'; $Clean = Join-Path $Work 'HanSeohyunVerify'; $Package = Join-Path $Work 'HanSeohyun_v1.0.unitypackage'
$Tools = Join-Path (Join-Path $HOME '.dotnet') 'tools'

function Refresh-Path { if ($Win) { $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ';' + $env:Path }; $env:PATH = $env:PATH + [IO.Path]::PathSeparator + $Tools }
function Has([string]$Name) { return [bool](Get-Command $Name -ErrorAction SilentlyContinue) }
function Done([string]$Text) { New-Item -ItemType Directory -Force $Work | Out-Null; Add-Content -Path (Join-Path $Work 'status.txt') -Value ((Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + '  ' + $Text); Write-Host "DONE  $Text" }
# runs a console program, shows its output and returns whether it worked
function Tool([string]$Exe, [string[]]$Arguments) {
  $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'; $global:LASTEXITCODE = 0
  try { & $Exe @Arguments 2>&1 | ForEach-Object { Write-Host "  $_" } } finally { $ErrorActionPreference = $old }
  return ($global:LASTEXITCODE -eq 0)
}
function Find-Unity {
  if ($Unity) { if (Test-Path $Unity) { return $Unity }; throw "Unity was not found at $Unity" }
  $roots = @()
  if ($Win) {
    $roots += Join-Path $env:ProgramFiles 'Unity\Hub\Editor'
    $second = Join-Path $env:APPDATA 'UnityHub\secondaryInstallPath.json'
    if (Test-Path $second) { $p = (Get-Content -Raw $second).Trim().Trim('"').Replace('\\','\'); if ($p) { $roots += $p } }
    foreach ($r in $roots) { $e = Join-Path $r "$UnityVersion\Editor\Unity.exe"; if (Test-Path $e) { return $e } }
  } else { $e = "/Applications/Unity/Hub/Editor/$UnityVersion/Unity.app/Contents/MacOS/Unity"; if (Test-Path $e) { return $e } }
  return ''
}
function Invoke-Unity([string]$Name, [string]$Project, [string[]]$More) {
  $exe = Find-Unity; if (-not $exe) { throw "Unity $UnityVersion is not installed. Run: -Step install" }
  New-Item -ItemType Directory -Force $Logs | Out-Null; $log = Join-Path $Logs "$Name.log"; if (Test-Path $log) { Remove-Item $log }
  $list = @('-batchmode','-quit','-projectPath',"`"$Project`"",'-logFile',"`"$log`"") + $More; Write-Host "Unity: $Name  (log: $log)"; $t = Get-Date
  $p = Start-Process -FilePath $exe -ArgumentList $list -PassThru; $null = $p.Handle; $p.WaitForExit(); $code = $p.ExitCode   # not -Wait: that also waits for Unity's licensing service
  $text = @(); if (Test-Path $log) { $text = @(Get-Content $log -Encoding UTF8) }
  if (@($text | Where-Object { $_ -match 'No valid Unity Editor license|no valid license|License is not active' }).Count -and $code -ne 0) { Write-Host 'NEED_USER  Unity has no licence yet: open Unity Hub, sign in, then Preferences > Licenses > Add > Get a free personal license. After that run this step again.' }
  if (@($text | Where-Object { $_ -match 'another Unity instance is running with this project open' }).Count) { Write-Host 'NEED_USER  This project is open in the Unity window. Save and close it, then run this step again.' }
  if ($code -ne 0) {
    Write-Host "FAILED  $Name, exit code $code. Important lines:"; $text | Where-Object { $_ -match 'error CS\d+|Exception|\[HanSeohyun\]|^FAIL|Aborting batchmode|Shader error' } | Select-Object -Unique -First 40 | ForEach-Object { Write-Host "  $_" }
    throw "Unity step '$Name' failed. Read $log"
  }
  Write-Host ("  ok, {0:N0} s" -f ((Get-Date) - $t).TotalSeconds); return
}
function New-Project([string]$Path) {
  $name = Split-Path -Leaf $Path; New-Item -ItemType Directory -Force $Work | Out-Null
  if (-not (Test-Path (Join-Path $Path 'Assets'))) {
    if (-not (Tool 'vpm' @('new', $name, 'Avatar', '-p', $Work))) { Write-Host '  vpm new reported a problem' }
    if (-not (Test-Path (Join-Path $Path 'Assets'))) { throw "The project was not created at $Path. See AGENTS.md, 'vpm new'." }
  }
  $null = Tool 'vpm' @('add','repo',$LilRepo)       # says so when it is already there
  if (-not (Test-Path (Join-Path $Path "Packages/$LilName"))) {
    if (-not (Tool 'vpm' @('add','package',"$LilName@$LilVersion",'-p',$Path))) { Write-Host "  version $LilVersion was refused, taking the newest"; $null = Tool 'vpm' @('add','package',$LilName,'-p',$Path) }
  }
  $null = Tool 'vpm' @('resolve','project',$Path)
  foreach ($n in 'com.vrchat.base','com.vrchat.avatars',$LilName) { if (-not (Test-Path (Join-Path $Path "Packages/$n"))) { throw "Package $n is missing in $Path" } }
  Invoke-Unity "$name-1-open" $Path @()
}
function Show-Report([string]$Folder) { $r = Join-Path $Folder 'report.txt'; if (Test-Path $r) { Get-Content $r -Encoding UTF8 | ForEach-Object { Write-Host "  $_" } } else { Write-Host "  no report in $Folder" } }
function Check([string]$Project, [string]$Folder, [string]$Name) {
  if (Test-Path $Folder) { Remove-Item -Recurse -Force $Folder }; New-Item -ItemType Directory -Force $Folder | Out-Null
  try { Invoke-Unity $Name $Project @('-executeMethod','HanSeohyun.HanSeohyunCheck.CheckBatch','-hanOut',"`"$Folder`"") } finally { Show-Report $Folder }
}

function Step-Doctor {
  function Line([bool]$Ok, [string]$Text) { if ($Ok) { Write-Host "OK    $Text" } else { Write-Host "NEED  $Text"; $script:missing++ } }; $script:missing = 0
  $sdk = $false; if (Has 'dotnet') { $sdk = [bool](& dotnet --list-sdks | Where-Object { [int]($_ -split '\.')[0] -ge 8 }) }
  Line $sdk '.NET SDK 8 or newer'; Line (Has 'vpm') 'vpm (VRChat Package Manager command line)'; $u = Find-Unity; Line ([bool]$u) "Unity $UnityVersion $u"
  $free = [math]::Round((New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($Work))).AvailableFreeSpace / 1GB); Line ($free -ge 20) "free disk space: $free GB (20 GB wanted)"
  foreach ($f in 'HanSeohyun_Setup.unitypackage','unity/HanSeohyunCheck.cs','vrchat_zip/HanSeohyun_VRChat/README_ko.txt','upload/HanSeohyun_Model.zip') { Line (Test-Path (Join-Path $Kit $f)) "kit file $f" }
  if ($script:missing) { Write-Host "NOT READY  $script:missing missing. Next: -Step install" } else { Write-Host 'READY  Next: -Step all' }
}
function Step-Install {
  if (-not $Win) { throw 'Automatic installation is for Windows. See AGENTS.md for macOS.' }
  if (-not (Has 'dotnet') -or -not (& dotnet --list-sdks | Where-Object { [int]($_ -split '\.')[0] -ge 8 })) { $null = Tool 'winget' @('install','--id','Microsoft.DotNet.SDK.8','-e','--accept-source-agreements','--accept-package-agreements'); Refresh-Path }
  if (-not (Has 'vpm')) { $null = Tool 'dotnet' @('tool','install','--global','vrchat.vpm.cli'); Refresh-Path }
  if (-not (Has 'vpm')) { throw 'vpm is still missing. Open a new terminal and run this step again.' }
  $null = Tool 'vpm' @('install','templates')
  if (-not (Find-Unity)) { if (-not (Tool 'vpm' @('check','hub'))) { $null = Tool 'vpm' @('install','hub') }; $null = Tool 'vpm' @('install','unity') }
  Done 'install'; Step-Doctor
}
function Step-Project { New-Project $Main; Done "project  $Main" }
# overwrites Assets/HanSeohyun/Editor with the scripts of the kit; 'build' alone keeps changes made there
function Step-Import {
  Invoke-Unity 'HanSeohyun-2-import' $Main @('-importPackage',"`"$(Join-Path $Kit 'HanSeohyun_Setup.unitypackage')`"")
  if (-not (Test-Path (Join-Path $Main 'Assets/HanSeohyun/Model/HanSeohyun.fbx'))) { throw 'The setup package was not imported.' }; Done 'import'
}
function Step-Build {
  Invoke-Unity 'HanSeohyun-3-build' $Main @('-executeMethod','HanSeohyun.HanSeohyunSetup.BuildBatch'); if (-not (Test-Path (Join-Path $Main 'Assets/HanSeohyun/HanSeohyun.prefab'))) { throw 'The prefab was not written.' }; Done 'build'
}
function Step-Check { Check $Main (Join-Path $Work 'check') 'HanSeohyun-4-check'; Done "check  now compare the pictures in $(Join-Path $Work 'check') with reference" }
function Step-Export {
  if (Test-Path $Package) { Remove-Item $Package }; Invoke-Unity 'HanSeohyun-5-export' $Main @('-executeMethod','HanSeohyun.HanSeohyunSetup.ExportBatch','-hanOut',"`"$Package`"")
  if (-not (Test-Path $Package) -or (Get-Item $Package).Length -lt 5MB) { throw 'The exported package is missing or too small.' }; Done "export  $Package"
}
# what a person who downloads it does: a new project, lilToon, then the exported package
function Step-Verify {
  New-Project $Clean; $old = Join-Path $Clean 'Assets/HanSeohyun'; if (Test-Path $old) { Remove-Item -Recurse -Force $old }
  Invoke-Unity 'HanSeohyunVerify-2-import' $Clean @('-importPackage',"`"$Package`""); if (Test-Path (Join-Path $Clean 'Assets/HanSeohyun/Editor')) { throw 'The exported package still contains the Editor folder.' }
  $e = Join-Path $Clean 'Assets/HanSeohyunCheck/Editor'; New-Item -ItemType Directory -Force $e | Out-Null; Copy-Item -Force (Join-Path $Kit 'unity/HanSeohyunCheck.cs') $e
  Check $Clean (Join-Path $Work 'verify') 'HanSeohyunVerify-3-check'; Done 'verify'
}
function Step-Pack {
  if (-not (Test-Path $Package)) { throw 'Run -Step export first.' }
  Add-Type -AssemblyName System.IO.Compression; Add-Type -AssemblyName System.IO.Compression.FileSystem
  $src = (Resolve-Path (Join-Path $Kit 'vrchat_zip/HanSeohyun_VRChat')).Path; $zip = Join-Path (Join-Path $Kit 'upload') 'HanSeohyun_VRChat.zip'; if (Test-Path $zip) { Remove-Item $zip }
  $z = [IO.Compression.ZipFile]::Open($zip, [IO.Compression.ZipArchiveMode]::Create)
  try {
    Get-ChildItem $src -Recurse -File | Sort-Object FullName | ForEach-Object { $n = 'HanSeohyun_VRChat/' + $_.FullName.Substring($src.Length).TrimStart('\','/').Replace('\','/'); $null = [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z, $_.FullName, $n, [IO.Compression.CompressionLevel]::Optimal) }
    $null = [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z, $Package, 'HanSeohyun_VRChat/UnityPackage/HanSeohyun_v1.0.unitypackage', [IO.Compression.CompressionLevel]::Optimal)
  } finally { $z.Dispose() }
  $r = [IO.Compression.ZipFile]::OpenRead($zip); try { $names = @($r.Entries | ForEach-Object { $_.FullName }) } finally { $r.Dispose() }; $names | ForEach-Object { Write-Host "  $_" }
  if ($names.Count -ne 19) { throw "The zip should have 19 files, it has $($names.Count)." }
  Get-ChildItem (Join-Path $Kit 'upload') -Filter *.zip | ForEach-Object { Write-Host ("  {0}  {1:N1} MB" -f $_.Name, ($_.Length / 1MB)) }; Done "pack  $zip"
}

Refresh-Path
switch ($Step) {
  'doctor' { Step-Doctor } 'install' { Step-Install } 'project' { Step-Project } 'import' { Step-Import } 'build' { Step-Build } 'check' { Step-Check } 'export' { Step-Export } 'verify' { Step-Verify } 'pack' { Step-Pack }
  'all' { Step-Project; Step-Import; Step-Build; Step-Check; Step-Export; Step-Verify; Step-Pack; Write-Host 'ALL DONE' }
}
