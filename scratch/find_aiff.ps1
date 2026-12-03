$files = @(
    "D:\Marcos\Prog\Vozlatam\manifests\train.csv",
    "D:\Marcos\Prog\Vozlatam\manifests\dev.csv",
    "D:\Marcos\Prog\Vozlatam\manifests\eval.csv"
)

$searchTerms = @("AIFF", "aiff", "Deje_18", "FORM/AIFF")

foreach ($file in $files) {
    Write-Host "=== Checking $file ==="
    $content = Get-Content $file
    foreach ($line in $content) {
        foreach ($term in $searchTerms) {
            if ($line -match [regex]::Escape($term)) {
                Write-Host "  Found '$term': $line"
            }
        }
    }
}