$content = Get-Content "D:\Marcos\Prog\Vozlatam\manifests\train.csv"
$dataLines = $content | Select-Object -Skip 1
Write-Host "train data rows: " $dataLines.Count
$speakers = @($dataLines | ForEach-Object { $_ -split '\|' | Select-Object -Index 1 } | Where-Object { $_ })
Write-Host "train unique speakers: " ($speakers | Sort-Object -Unique).Count
Write-Host "train speakers: " ($speakers | Sort-Object -Unique) -join ", "

$content2 = Get-Content "D:\Marcos\Prog\Vozlatam\manifests\dev.csv"
$dataLines2 = $content2 | Select-Object -Skip 1
Write-Host "dev data rows: " $dataLines2.Count
$uniqueClips2 = @($dataLines2 | ForEach-Object { $_ -split '\|' | Select-Object -Index 0 } | Sort-Object -Unique)
Write-Host "dev unique clips: " $uniqueClips2.Count
$speakers2 = @($dataLines2 | ForEach-Object { $_ -split '\|' | Select-Object -Index 1 } | Where-Object { $_ })
Write-Host "dev unique speakers: " ($speakers2 | Sort-Object -Unique).Count
Write-Host "dev speakers: " ($speakers2 | Sort-Object -Unique) -join ", "

$content3 = Get-Content "D:\Marcos\Prog\Vozlatam\manifests\eval.csv"
$dataLines3 = $content3 | Select-Object -Skip 1
Write-Host "eval data rows: " $dataLines3.Count
$uniqueClips3 = @($dataLines3 | ForEach-Object { $_ -split '\|' | Select-Object -Index 0 } | Sort-Object -Unique)
Write-Host "eval unique clips: " $uniqueClips3.Count
$speakers3 = @($dataLines3 | ForEach-Object { $_ -split '\|' | Select-Object -Index 1 } | Where-Object { $_ })
Write-Host "eval unique speakers: " ($speakers3 | Sort-Object -Unique).Count
Write-Host "eval speakers: " ($speakers3 | Sort-Object -Unique) -join ", "

# Duplicates in dev
$clipCounts = @{}
foreach ($line in $dataLines2) {
    $parts = $line -split '\|'
    $clipId = $parts[0]
    if (-not $clipCounts[$clipId]) { $clipCounts[$clipId] = 0 }
    $clipCounts[$clipId]++
}
$dups = @{}
foreach ($kv in $clipCounts.GetEnumerator()) {
    if ($kv.Value > 1) { $dups[$kv.Key] = $kv.Value }
}
$totalDups = 0
foreach ($kv in $dups.GetEnumerator()) {
    $totalDups += $kv.Value - 1
}
Write-Host "dev duplicate audio_paths: " $dups.Count " paths"
Write-Host "dev total duplicate rows (extra): " $totalDups

# dev_speakers.txt
$txtSpeakers = @()
foreach ($line in Get-Content "D:\Marcos\Prog\Vozlatam\manifests\dev_speakers.txt") {
    $s = $line.Trim()
    if ($s) { $txtSpeakers += $s }
}
Write-Host "dev.csv speakers: " ($speakers2 | Sort-Object -Unique) -join ", "
Write-Host "dev_speakers.txt speakers: " ($txtSpeakers | Sort-Object -Unique) -join ", "
Write-Host "in dev but not in txt: " (($speakers2 | Sort-Object -Unique) -join ",") -replace "($txtSpeakers | Sort-Object -Unique) -join ","", ""
# Actually let me do this properly
$inDevNotTxt = $speakers2 | Where-Object { $txtSpeakers -notcontains $_ }
$inTxtNotDev = $txtSpeakers | Where-Object { $speakers2 -notcontains $_ }
Write-Host "in dev but not in txt: " ($inDevNotTxt | Sort-Object -Unique) -join ", "
Write-Host "in txt but not in dev: " ($inTxtNotDev | Sort-Object -Unique) -join ", "

# BOM check
$trainRaw = [System.IO.File]::ReadAllBytes("D:\Marcos\Prog\Vozlatam\manifests\train.csv")
$devRaw = [System.IO.File]::ReadAllBytes("D:\Marcos\Prog\Vozlatam\manifests\dev.csv")
$evalRaw = [System.IO.File]::ReadAllBytes("D:\Marcos\Prog\Vozlatam\manifests\eval.csv")
$trainBOM = $trainRaw[0..2] -join '' -eq '\uFEFF'
# Actually let me do it properly
$trainHasBOM = $trainRaw[0] -eq 0xEF -and $trainRaw[1] -eq 0xBB -and $trainRaw[2] -eq 0xBF
$devHasBOM = $devRaw[0] -eq 0xEF -and $devRaw[1] -eq 0xBB -and $devRaw[2] -eq 0xBF
$evalHasBOM = $evalRaw[0] -eq 0xEF -and $evalRaw[1] -eq 0xBB -and $evalRaw[2] -eq 0xBF
Write-Host "train BOM: " $trainHasBOM
Write-Host "dev BOM: " $devHasBOM
Write-Host "eval BOM: " $evalHasBOM
$trainHasCRLF = [System.Text.Encoding]::UTF8.GetString($trainRaw).IndexOf("`r`n") -ge 0
$devHasCRLF = [System.Text.Encoding]::UTF8.GetString($devRaw).IndexOf("`r`n") -ge 0
$evalHasCRLF = [System.Text.Encoding]::UTF8.GetString($evalRaw).IndexOf("`r`n") -ge 0
Write-Host "train CRLF: " $trainHasCRLF
Write-Host "dev CRLF: " $devHasCRLF
Write-Host "eval CRLF: " $evalHasCRLF