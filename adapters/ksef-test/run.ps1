param(
  [ValidateSet('send','read')]
  [string]$Operation = '',
  [string]$LocalSummary = ''
)

$ErrorActionPreference = 'Stop'
$sdkCommit = 'dcea0984ac71f6971a6a583f39116d64c8cdff7c'
$sdkRoot = Join-Path $env:TEMP 'govapi-ksef-sdk-dcea0984'
$summary = if ($LocalSummary) { $LocalSummary } else { Join-Path $env:LOCALAPPDATA 'GovApi\ksef-test\summary.json' }
if (-not $Operation) { throw 'Operation is required: send or read.' }
if ($Operation -eq 'send' -and -not $LocalSummary) { throw 'Send requires a unique protected -LocalSummary path.' }
if ($Operation -eq 'send') {
  $core = [IO.Path]::GetFullPath((Split-Path (Split-Path $PSScriptRoot -Parent) -Parent))
  $fullSummary = [IO.Path]::GetFullPath($summary)
  if ($fullSummary.StartsWith($core + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Send requires a protected summary path outside the Core checkout.'
  }
  $upo = Join-Path (Split-Path -Parent $fullSummary) 'upo-latest.xml'
  if ((Test-Path -LiteralPath $fullSummary -PathType Leaf) -or (Test-Path -LiteralPath $upo -PathType Leaf)) {
    throw 'Refusing to overwrite an existing KSeF TEST summary or UPO.'
  }
}
if ($Operation -eq 'read') {
  if (-not (Test-Path -LiteralPath $summary -PathType Leaf)) { throw "No local summary: $summary" }
  try {
    $record = Get-Content -LiteralPath $summary -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($record.environment -ne 'TEST' -or $record.host -ne 'https://api-test.ksef.mf.gov.pl' -or
        $record.form -ne 'FA(3)' -or $record.identifiers_redacted -ne $true) { throw 'Invalid redacted summary context.' }
    $completed = [DateTimeOffset]::Parse($record.completed_utc, [Globalization.CultureInfo]::InvariantCulture,
      [Globalization.DateTimeStyles]::RoundtripKind).ToUniversalTime().ToString('o')
    function Read-Flag($item, $name) {
      $value = $item.$name
      if ($value -isnot [bool]) { throw "Invalid summary flag: $name" }
      return [bool]$value
    }
    [ordered]@{
      environment = 'TEST'; host = 'https://api-test.ksef.mf.gov.pl'; form = 'FA(3)'
      authenticated = Read-Flag $record 'authenticated'; submitted = Read-Flag $record 'submitted'
      post_send_status_observed = Read-Flag $record 'post_send_status_observed'
      session_closed = Read-Flag $record 'session_closed'; invoice_listed = Read-Flag $record 'invoice_listed'
      upo_retrieved = Read-Flag $record 'upo_retrieved'; raw_upo_saved = Read-Flag $record 'raw_upo_saved'
      correlation_verified = Read-Flag $record 'correlation_verified'; acknowledged = Read-Flag $record 'acknowledged'
      completed_utc = $completed; identifiers_redacted = $true
    } | ConvertTo-Json -Compress
  } catch {
    throw 'The local KSeF TEST summary could not be read safely.'
  }
  exit 0
}
if (-not (Test-Path (Join-Path $sdkRoot '.git'))) {
  New-Item -ItemType Directory -Path (Split-Path $sdkRoot) -Force | Out-Null
  git clone https://github.com/CIRFMF/ksef-client-csharp.git $sdkRoot
  if ($LASTEXITCODE -ne 0) { throw 'Official CIRFMF SDK clone failed.' }
}
git -C $sdkRoot checkout --detach $sdkCommit
if ($LASTEXITCODE -ne 0) { throw 'Official CIRFMF SDK commit checkout failed.' }
dotnet run --project (Join-Path $PSScriptRoot 'KsefTestCli.csproj') -p:SdkRoot=$sdkRoot -- $Operation --summary $summary
if ($LASTEXITCODE -ne 0) { throw 'KSeF TEST CLI failed.' }
