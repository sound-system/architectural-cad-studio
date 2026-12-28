param([Parameter(Mandatory)][string]$Path)
$ErrorActionPreference = 'Stop'
$schemaPath = Join-Path $PSScriptRoot 'schema.json'
$errors = [System.Collections.Generic.List[string]]::new()
try {
    $raw = Get-Content -LiteralPath $Path -Raw -Encoding UTF8
    if (-not (Test-Json -Json $raw -SchemaFile $schemaPath -ErrorAction Stop)) { throw 'Schema validation failed' }
    $p = $raw | ConvertFrom-Json
} catch {
    [pscustomobject]@{ validator_version='0.1.0'; schema_version=$null; status='FAIL'; errors=@("Schema or JSON: $($_.Exception.Message)") } | ConvertTo-Json -Depth 10
    exit 1
}
function Add-ErrorMessage([string]$message) { $errors.Add($message) }
function Check-Unique($items, [string]$label) {
    $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
    foreach ($item in $items) { if (-not $seen.Add([string]$item.id)) { Add-ErrorMessage "$label duplicate id: $($item.id)" } }
}
function Find-Item($items, [string]$id) { @($items | Where-Object { $_.id -ceq $id }) | Select-Object -First 1 }
foreach ($group in @('spaces','equipment_types','equipment','connections','sources')) { Check-Unique $p.$group $group }
foreach ($type in $p.equipment_types) {
    Check-Unique $type.ports "equipment_types/$($type.id)/ports"
    if (-not (Find-Item $p.sources $type.source_id)) { Add-ErrorMessage "equipment_types/$($type.id): missing source $($type.source_id)" }
}
foreach ($item in $p.equipment) {
    if (-not (Find-Item $p.equipment_types $item.type_id)) { Add-ErrorMessage "equipment/$($item.id): missing type $($item.type_id)" }
    if (-not (Find-Item $p.spaces $item.space_id)) { Add-ErrorMessage "equipment/$($item.id): missing space $($item.space_id)" }
}
foreach ($connection in $p.connections) {
    foreach ($side in @('from','to')) {
        $endpoint = $connection.$side
        $item = Find-Item $p.equipment $endpoint.equipment_id
        if (-not $item) { Add-ErrorMessage "connections/$($connection.id)/$side`: missing equipment $($endpoint.equipment_id)"; continue }
        $type = Find-Item $p.equipment_types $item.type_id
        if (-not $type) { continue }
        $port = Find-Item $type.ports $endpoint.port_id
        if (-not $port) { Add-ErrorMessage "connections/$($connection.id)/$side`: missing port $($endpoint.port_id)"; continue }
        $expected = if ($side -eq 'from') { 'output' } else { 'input' }
        if ($port.direction -cne $expected) { Add-ErrorMessage "connections/$($connection.id)/$side`: expected $expected port" }
        if ($port.signal_type -cne $connection.signal_type) { Add-ErrorMessage "connections/$($connection.id)/$side`: signal type mismatch" }
    }
}
$status = if ($errors.Count -eq 0) { 'PASS' } else { 'FAIL' }
[pscustomobject]@{ validator_version='0.1.0'; schema_version=$p.schema_version; status=$status; errors=@($errors.ToArray()) } | ConvertTo-Json -Depth 10
if ($errors.Count -gt 0) { exit 1 }
exit 0

