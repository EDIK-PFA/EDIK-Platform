Get-Content -LiteralPath (Join-Path $PSScriptRoot '.env') | ForEach-Object {
    if ($_ -match '^([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
    }
}
$env:STORAGE_DIR = Join-Path $PSScriptRoot 'storage/pdfs'
$env:PYTHONPATH = Join-Path $PSScriptRoot 'ai-service'
$env:DB_URL = "jdbc:postgresql://localhost:5432/$env:POSTGRES_DB"
$env:SERVER_ADDRESS = '127.0.0.1'
