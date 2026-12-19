param([switch]$Initialize, [string]$Directory)
$ErrorActionPreference = 'Stop'
# Per-publisher Windows profile. Never create a replacement key while signing.
$params = [System.Security.Cryptography.CspParameters]::new(24)
# Keep the original publisher trust identity across the product rename.
$params.KeyContainerName = 'BenchLM Windows updates v1'
$params.Flags = if ($Initialize) { 'UseNonExportableKey' } else { 'UseExistingKey' }
$key = [System.Security.Cryptography.RSACryptoServiceProvider]::new(3072,$params)
try {
    $public = [Convert]::ToBase64String($key.ExportCspBlob($false))
    if ($Initialize) { $public; return }
    if (!(Get-Content "$PSScriptRoot/../vulcaris/updates.py" -Raw).Contains($public)) { throw 'Wrong publisher key' }
    $source = Join-Path $Directory 'windows-SHA256SUMS.txt'
    $signature = $source + '.sig'
    if (Test-Path $signature) { throw 'Signature already exists' }
    $bytes = [IO.File]::ReadAllBytes($source)
    $signed = $key.SignData($bytes, 'SHA256')
    if (!$key.VerifyData($bytes, 'SHA256', $signed)) { throw 'Signing failed' }
    [IO.File]::WriteAllBytes($signature, $signed)
} finally { $key.Dispose() }
