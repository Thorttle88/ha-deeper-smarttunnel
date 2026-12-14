# Local Windows only. No AtomOS client, mode/app controls or traffic collector.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{32}$')][string]$StudyId,
    [ValidateSet('baseline','smart','full','app')][string]$Phase = 'baseline',
    [switch]$ResolveDns,
    [string[]]$DnsHosts = @()
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Windows required' }
if ($DnsHosts.Count -gt 8 -or ($DnsHosts.Count -gt 0 -and -not $ResolveDns)) {
    throw 'At most eight explicitly approved DNS names; ResolveDns required'
}
$names = @($DnsHosts | ForEach-Object {
    $name = $_.TrimEnd('.').ToLowerInvariant()
    if ($name.Length -gt 253 -or $name -notmatch '^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$') {
        throw 'Invalid DNS name; URLs, literals and wildcards not accepted'
    }
    $name
} | Select-Object -Unique)
# Fixed local path, never a repository output directory. Do not upload this folder.
$folder = Join-Path $env:LOCALAPPDATA "DeeperSmartTunnelResearch\Issue18\$StudyId"
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\.."))
if ([IO.Path]::GetFullPath($folder).StartsWith($repo + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Study output must stay outside repository"
}
[void][IO.Directory]::CreateDirectory($folder)
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = New-Object Security.AccessControl.DirectorySecurity
$acl.SetOwner($sid)
$acl.SetAccessRuleProtection($true, $false)
$inherit = [Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit'
$rule = New-Object Security.AccessControl.FileSystemAccessRule($sid, 'FullControl', $inherit, 'None', 'Allow')
$acl.AddAccessRule($rule)
# Persist only the changed sections without requesting audit privileges.
$directory = [IO.DirectoryInfo]::new($folder)
if ($PSVersionTable.PSEdition -eq 'Core') {
    [IO.FileSystemAclExtensions]::SetAccessControl($directory, $acl)
} else {
    $directory.SetAccessControl($acl)
}
$keyPath = Join-Path $folder 'study.key'
if (-not (Test-Path -LiteralPath $keyPath)) {
    $key = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($key) } finally { $rng.Dispose() }
    $stream = [IO.File]::Open($keyPath, 'CreateNew', 'Write', 'None')
    try { $stream.Write($key, 0, $key.Length) } finally { $stream.Dispose() }
}
$key = [IO.File]::ReadAllBytes($keyPath)
if ($key.Length -ne 32) { throw 'Invalid local study key' }
function Get-Alias([string]$Kind, [string]$Value) {
    $hmac = New-Object Security.Cryptography.HMACSHA256
    try {
        $hmac.Key = $key
        $bytes = $hmac.ComputeHash([Text.Encoding]::UTF8.GetBytes("$Kind`:$Value"))
        return ([BitConverter]::ToString($bytes)).Replace('-', '').ToLowerInvariant()
    } finally { $hmac.Dispose() }
}
$inventory = [ordered]@{ status = 'unavailable'; v4_default_routes = $null; v6_default_routes = $null }
try {
    # A prefix-filtered CIM query throws when a family has no default route.
    $routes = @(Get-NetRoute -ErrorAction Stop)
    $inventory.v4_default_routes = @($routes | Where-Object DestinationPrefix -eq '0.0.0.0/0').Count
    $inventory.v6_default_routes = @($routes | Where-Object DestinationPrefix -eq '::/0').Count
    $inventory.status = 'read'
} catch { $inventory.status = 'unavailable' }
$dns = @()
$timer = [Diagnostics.Stopwatch]::StartNew()
foreach ($name in $names) {
    foreach ($type in @('A','AAAA')) {
        if ($timer.Elapsed.TotalSeconds -ge 120) { throw 'DNS window exceeded; stop' }
        $answers = @(); $status = 'read'
        try {
            $records = @(Resolve-DnsName -Name $name -Type $type -DnsOnly -NoHostsFile -QuickTimeout -ErrorAction Stop)
            foreach ($record in $records) {
                if ($record.Type -in @('A','AAAA')) {
                    $answers += [ordered]@{ kind = [string]$record.Type; alias = (Get-Alias 'ip' $record.IPAddress); ttl = [int]$record.TTL }
                } elseif ($record.Type -eq 'CNAME') {
                    $answers += [ordered]@{ kind = 'CNAME'; alias = (Get-Alias 'host' $record.NameHost.TrimEnd('.').ToLowerInvariant()); ttl = [int]$record.TTL }
                }
            }
        } catch { $status = 'dns_error' }
        $dns += [ordered]@{ host = (Get-Alias 'host' $name); query = $type; status = $status; answers = $answers }
    }
}
$result = [ordered]@{
    schema = 1; phase_declared = $Phase; actual_mode = 'not_observed_by_script'
    powershell = $PSVersionTable.PSVersion.ToString(); inventory = $inventory; dns = $dns
    limitations = @('Not browser DoH evidence','No actual exit or AtomOS mode measurement','No request capture')
}
$output = Join-Path $folder (([Guid]::NewGuid().ToString('N')) + '.json')
$stream = [IO.File]::Open($output, 'CreateNew', 'Write', 'None')
$writer = New-Object IO.StreamWriter($stream, (New-Object Text.UTF8Encoding($false)))
try { $writer.Write(($result | ConvertTo-Json -Depth 8)) } finally { $writer.Dispose() }
Write-Output 'Local anonymized baseline saved outside the repository; do not upload the study folder.'
