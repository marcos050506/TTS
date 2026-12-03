$content = Get-Content "D:\Marcos\Prog\Vozlatam\manifests\train.csv"
$speakers = @()
foreach ($line in $content) {
    # Lines that look like data rows (have | separators)
    if ($line -match '\|') {
        $parts = $line -split '\|'
        if ($parts.length >= 2) {
            $speakers += $parts[1]
        }
    }
}
$uniqueSpeakers = $speakers | Sort-Object -Unique
Write-Host "Total unique speakers in train: $($uniqueSpeakers.Count)"
# Check for 'andres'
if ($uniqueSpeakers -contains "andres") {
    Write-Host "Found 'andres' in train speakers"
} else {
    Write-Host "'andres' NOT found in train speakers"
}
# Show speakers starting with 'and'
Write-Host "Speakers starting with 'and': $((($uniqueSpeakers | Where-Object { $_ -match '^and' }) | Sort-Object) -join ', ')"
# Show all speakers
# Write-Host "All speakers: $($uniqueSpeakers -join ', ')"