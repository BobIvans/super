param(
  [Parameter(Mandatory = $true)]
  [ValidatePattern("^[a-p]{32}$")]
  [string]$ExtensionId,
  [Parameter(Mandatory = $true)]
  [ValidateScript({ Test-Path $_ -PathType Leaf })]
  [string]$HostExePath
)

$ErrorActionPreference = "Stop"
$HostName = "com.krypton.super_context"
$ResolvedExe = (Resolve-Path $HostExePath).Path
$InstallRoot = Join-Path $env:LOCALAPPDATA "Krypton\NativeMessaging"
New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null
$ManifestPath = Join-Path $InstallRoot "$HostName.json"
$Manifest = @{
  name = $HostName
  description = "Krypton selected-context proposal host. No shell or dispatch."
  path = $ResolvedExe
  type = "stdio"
  allowed_origins = @("chrome-extension://$ExtensionId/")
} | ConvertTo-Json -Depth 4
[System.IO.File]::WriteAllText($ManifestPath, $Manifest, [System.Text.UTF8Encoding]::new($false))
$RegistryPath = "HKCU:\Software\Google\Chrome\NativeMessagingHosts\$HostName"
New-Item -Force -Path $RegistryPath | Out-Null
Set-Item -Path $RegistryPath -Value $ManifestPath
Write-Host "Registered $HostName for extension $ExtensionId"
Write-Host "Manifest: $ManifestPath"
Write-Host "The extension and host still require a local manual test."
