$ErrorActionPreference = 'Stop'
$validator = Join-Path $PSScriptRoot 'Validate-Avaes.ps1'
$example = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'example.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$tempDir = Join-Path ([IO.Path]::GetTempPath()) ('avaes-tests-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $tempDir | Out-Null
try {
    $cases = @(
        @{name='valid'; expected=0; change={param($p)}},
        @{name='duplicate-id'; expected=1; change={param($p) $p.equipment[1].id=$p.equipment[0].id}},
        @{name='missing-reference'; expected=1; change={param($p) $p.equipment[0].space_id='missing'}},
        @{name='invalid-size'; expected=1; change={param($p) $p.spaces[0].width_m=0}},
        @{name='incompatible-signal'; expected=1; change={param($p) $p.connections[0].signal_type='digital'}},
        @{name='missing-port'; expected=1; change={param($p) $p.connections[0].to.port_id='missing'}},
        @{name='wrong-direction'; expected=1; change={param($p) $p.equipment_types[0].ports[0].direction='input'}}
    )
    foreach ($case in $cases) {
        $p = $example | ConvertTo-Json -Depth 30 | ConvertFrom-Json
        & $case.change $p
        $path = Join-Path $tempDir ($case.name + '.json')
        $p | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath $path -Encoding UTF8
        $report = & (Get-Process -Id $PID).Path -NoProfile -File $validator -Path $path | ConvertFrom-Json
        if ($LASTEXITCODE -ne $case.expected -or $report.validator_version -ne '0.1.0') { throw "FAIL $($case.name) exit=$LASTEXITCODE report=$($report | ConvertTo-Json -Compress)" }
        Write-Output "PASS $($case.name)"
    }
} finally { Remove-Item -LiteralPath $tempDir -Recurse -Force }

