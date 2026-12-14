$ErrorActionPreference = 'Stop'
$script = Join-Path $PSScriptRoot '../../scripts/research/Get-ReadOnlyBaseline.ps1'
$tokens = $null; $errors = $null
[void][Management.Automation.Language.Parser]::ParseFile((Resolve-Path $script), [ref]$tokens, [ref]$errors)
if ($errors.Count -ne 0) { throw 'PowerShell parser failed' }
$id = [Guid]::NewGuid().ToString('N')
$folder = Join-Path $env:LOCALAPPDATA "DeeperSmartTunnelResearch\Issue18\$id"
try {
    & $script -StudyId $id | Out-Null
    $files = @(Get-ChildItem -LiteralPath $folder -Filter '*.json')
    if ($files.Count -ne 1) { throw 'Expected one local baseline' }
    $data = Get-Content -LiteralPath $files[0].FullName -Raw | ConvertFrom-Json
    if ($data.actual_mode -ne 'not_observed_by_script' -or $data.dns.Count -ne 0) { throw 'Unsafe default' }
    if (([IO.File]::ReadAllBytes((Join-Path $folder 'study.key'))).Length -ne 32) { throw 'Bad key' }
    if (-not (Get-Acl -LiteralPath $folder).AreAccessRulesProtected) { throw 'Unprotected local folder' }
    $rejected = $false
    try { & $script -StudyId $id -DnsHosts @('not-approved.example') | Out-Null }
    catch { $rejected = $true }
    if (-not $rejected) { throw 'DNS needs explicit flag' }
    $rejected = $false
    try { & $script -StudyId $id -ResolveDns -DnsHosts @('https://not-approved.example/private') | Out-Null }
    catch { $rejected = $true }
    if (-not $rejected) { throw 'URLs must be rejected before DNS' }
    & {
        function Get-NetRoute {
            [CmdletBinding()]
            param([string]$DestinationPrefix)
            if ($DestinationPrefix) { throw 'No matching prefix' }
            [pscustomobject]@{ DestinationPrefix = '0.0.0.0/0' }
            [pscustomobject]@{ DestinationPrefix = '::1/128' }
        }
        & $script -StudyId $id | Out-Null
        $next = Get-ChildItem -LiteralPath $folder -Filter '*.json' | Where-Object Name -ne $files[0].Name
        $inv = (Get-Content -LiteralPath $next.FullName -Raw | ConvertFrom-Json).inventory
        if ($inv.status -ne 'read' -or $inv.v4_default_routes -ne 1 -or $inv.v6_default_routes -ne 0) {
            throw 'Missing IPv6 default must count as zero'
        }
    }
    Write-Output 'PowerShell parser, private local default and rejected DNS inputs passed; no DNS queries executed.'
} finally {
    if (Test-Path -LiteralPath $folder) { Remove-Item -LiteralPath $folder -Recurse -Force }
}
