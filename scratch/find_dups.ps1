$content = Get-Content "D:\Marcos\Prog\Vozlatam\manifests\dev.csv"
$dataLines = $content | Select-Object -Skip 1
# Find duplicate audio_paths using a different method
$clipIds = @()
foreach ($line in $dataLines) {
    $parts = $line -split '\|'
    $clipIds += $parts[0]
}
Write-Host "clip IDs count: $($clipIds.Count)"
$uniqueClipIds = $clipIds | Sort-Object -Unique
Write-Host "unique clip IDs: $($uniqueClipIds.Count)"
$dupCount = $clipIds.Count - $uniqueClipIds.Count
Write-Host "duplicate count: $dupCount"
# Show which clips are duplicated
$grouped = $clipIds | Group-Object
$dups = $grouped | Where-Object { $_.Count -gt 1 }
Write-Host "duplicated clips count: $($dups.Count)"
foreach ($d in $dups) {
    Write-Host "  $($d.Name) appears $($d.Count) times"
}