# regenerar_manifiestos_qc.ps1 - Regenera manifiestos train/dev/eval desde metadata.csv
# (fuente unica) y ejecuta el QC de datos del PLAN_MAESTRO v2.2 (Fase 0).
#
# Uso:  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\regenerar_manifiestos_qc.ps1
#
# Reglas pre-registradas (revision 2, pre-entrenamiento):
#   - eval = los 145 clips del eval.csv original (6 speakers), reconstruidos por basename.
#   - dev  = 6-8 speakers de train, RNG semilla 42, estratificado por sexo (max 4 por sexo),
#            candidatos: 100% de sus clips con es_infiltrado=False, edad<100, 15<=clips<=60
#            (banda media: los 8 speakers con >60 clips se quedan en train; quitarles clips
#            vaciaria el train). Meta: >=150 clips y >=6 speakers, tope 250.
#            (Revision 3: rev.2 con clips>=15 permitia a helena [206 clips] dominar el dev.)
#   - Manifests: pipe-separados, header audio_path|speaker_id|text|duracion, rutas
#     RELATIVAS a DTset_organizado, UTF-8 sin BOM. Se escriben en manifests/ (versionado).
#
# NOTA: ASCII-only a proposito (PowerShell 5.1 lee .ps1 sin BOM como ANSI).

$ErrorActionPreference = "Stop"
$root    = Split-Path -Parent $PSScriptRoot
$dsDir   = Join-Path $root "DTset_organizado"
$outDir  = Join-Path $root "manifests"
$metaCsv = Join-Path $dsDir "metadata.csv"

New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$utf8 = New-Object System.Text.UTF8Encoding($false)

# ---------- 1. Cargar metadata (UTF-8 explicito) ----------
$lines  = [System.IO.File]::ReadAllLines($metaCsv, [System.Text.Encoding]::UTF8)
$meta   = $lines | ConvertFrom-Csv
$total  = $meta.Count
"METADATA: $total filas"

# ---------- 2. Reconstruir eval desde el eval.csv roto (basenames) ----------
$evalBasenames = @{}
Get-Content (Join-Path $dsDir "eval.csv") -Encoding UTF8 | Select-Object -Skip 1 | ForEach-Object {
    if ($_.Trim()) {
        $p = ($_ -split '\|')[0]
        $evalBasenames[ (Split-Path $p -Leaf).ToLower() ] = $true
    }
}
"eval.csv roto: $($evalBasenames.Count) entradas"

$evalRows  = New-Object System.Collections.Generic.List[object]
$trainRows = New-Object System.Collections.Generic.List[object]
foreach ($r in $meta) {
    $bn = (Split-Path $r.archivo -Leaf).ToLower()
    if ($evalBasenames.ContainsKey($bn)) { $evalRows.Add($r) } else { $trainRows.Add($r) }
}
"EVAL reconstruido: $($evalRows.Count) clips / $(($evalRows | ForEach-Object speaker_id | Sort-Object -Unique).Count) speakers ($(($evalRows | ForEach-Object speaker_id | Sort-Object -Unique) -join ', '))"
"EVAL sin match en metadata: $($evalBasenames.Count - $evalRows.Count)"
"TRAIN (resto): $($trainRows.Count) clips / $(($trainRows | ForEach-Object speaker_id | Sort-Object -Unique).Count) speakers"

# ---------- 3. Seleccion de dev (regla pre-registrada revision 2, semilla 42) ----------
$bySpeaker = $trainRows | Group-Object speaker_id
$cands = foreach ($g in $bySpeaker) {
    $rows   = $g.Group
    $inf    = ($rows | Where-Object { $_.es_infiltrado -eq "True" }).Count
    $edades = $rows | ForEach-Object { $_.edad } | Where-Object { $_ -match '^\d+$' } | ForEach-Object { [int]$_ }
    if ($inf -eq 0 -and $edades.Count -eq $rows.Count) {
        $edadMax = ($edades | Measure-Object -Maximum).Maximum
        if ($edadMax -lt 100 -and $rows.Count -ge 15 -and $rows.Count -le 60) {
            [pscustomobject]@{ spk=$g.Name; n=$rows.Count; sexo=$rows[0].sexo; rows=$rows }
        }
    }
}
"CANDIDATOS dev: $(@($cands).Count) speakers (sin infiltrados, edad<100, 15-60 clips)"
$rng = New-Object System.Random(42)
function Shuffle-List($list) {
    $a = @($list); $n = $a.Count
    for ($i = $n - 1; $i -gt 0; $i--) {
        $j = $rng.Next($i + 1); $tmp = $a[$i]; $a[$i] = $a[$j]; $a[$j] = $tmp
    }
    return $a          # unrolled; el caller re-colecta con @() preservando el orden barajado
}
$devPicked = @(); $devClips = 0
$pools = @{ "M" = @(Shuffle-List @($cands | Where-Object sexo -eq "M")); "H" = @(Shuffle-List @($cands | Where-Object sexo -eq "H")) }
$idx = @{ "M" = 0; "H" = 0 }
while ($true) {
    $took = $false
    foreach ($sexo in @("M","H")) {                     # alterno 1 por turno
        if ($devPicked.Count -ge 8) { break }            # max 8 speakers
        $cnt = @($devPicked | Where-Object sexo -eq $sexo).Count
        if ($cnt -ge 4) { continue }                     # max 4 por sexo
        if ($idx[$sexo] -ge $pools[$sexo].Count) { continue }
        $c = $pools[$sexo][$idx[$sexo]]
        if ($devClips + $c.n -gt 250) { continue }       # tope 250 clips
        $devPicked += $c; $devClips += $c.n; $idx[$sexo]++; $took = $true
        break
    }
    $cntM = @($devPicked | Where-Object sexo -eq "M").Count
    $cntH = @($devPicked | Where-Object sexo -eq "H").Count
    if ($devPicked.Count -ge 6 -and $devClips -ge 150) { break }   # meta alcanzada
    if ($cntM -ge 4 -and $cntH -ge 4) { break }
    if (-not $took) { break }
}
"DEV elegido: $($devPicked.Count) speakers / $devClips clips"
$devPicked | ForEach-Object {
    $emax = (($_.rows | ForEach-Object {[int]$_.edad}) | Measure-Object -Maximum).Maximum
    "  - $($_.spk) ($($_.sexo), $($_.n) clips, edad max $emax)"
}
$devSpkSet = @{}; $devPicked | ForEach-Object { $devSpkSet[$_.spk] = $true }

# ---------- 4. Split final + verificacion de existencia de audio ----------
function Split-Of($r) { if ($devSpkSet.ContainsKey($r.speaker_id)) { "dev" } else { "train" } }
$missing = 0
$splits = @{
    train = New-Object System.Collections.Generic.List[object]
    dev   = New-Object System.Collections.Generic.List[object]
    eval  = $evalRows
}
foreach ($r in $trainRows) {          # solo train; eval va aparte (fix doble conteo)
    if (-not (Test-Path (Join-Path $dsDir $r.archivo))) { $missing++ }
    $splits[(Split-Of $r)].Add($r)
}
foreach ($r in $evalRows) {
    if (-not (Test-Path (Join-Path $dsDir $r.archivo))) { $missing++ }
}
"AUDIO faltante: $missing de $total"

# ---------- 5. Escribir manifests (pipe, UTF-8 sin BOM, rutas relativas) ----------
$hdr = "audio_path|speaker_id|text|duracion"
foreach ($name in @("train","dev","eval")) {
    $out = New-Object System.Collections.Generic.List[string]
    $out.Add($hdr)
    foreach ($r in $splits[$name]) { $out.Add("$($r.archivo -replace '\\','/')|$($r.speaker_id)|$($r.texto)|$($r.duracion)") }
    [System.IO.File]::WriteAllLines((Join-Path $outDir "$name.csv"), $out, $utf8)
}
[System.IO.File]::WriteAllLines((Join-Path $outDir "dev_speakers.txt"), @($devPicked | ForEach-Object spk), $utf8)
"MANIFESTS escritos en manifests/ (train $($splits.train.Count) / dev $($splits.dev.Count) / eval $($splits.eval.Count))"

# ---------- 6. Estadisticas por split ----------
foreach ($name in @("train","dev","eval")) {
    $rows = $splits[$name]
    $durs = $rows | ForEach-Object { [double]$_.duracion }
    $sum = ($durs | Measure-Object -Sum).Sum
    $sorted = @($durs | Sort-Object)
    $med = $sorted[[int][math]::Floor($sorted.Count / 2)]
    "{0}: {1} clips / {2} speakers / {3} min / dur mediana {4}s / media {5}s" -f $name, $rows.Count, ($rows | ForEach-Object speaker_id | Sort-Object -Unique).Count, [math]::Round($sum/60,2), [math]::Round($med,2), [math]::Round(($sum/$rows.Count),2)
}

# ---------- 7. QC: infiltrados, edades extremas, None/, patrones textuales ----------
$infRows = @($meta | Where-Object { $_.es_infiltrado -eq "True" })
$infSpk  = $infRows | ForEach-Object speaker_id | Sort-Object -Unique
"INFILTRADOS (es_infiltrado=True): $($infSpk.Count) speakers / $($infRows.Count) clips ($($infSpk -join ', '))"

$noAge = @($meta | Where-Object { $_.edad -notmatch '^\d+$' })
"SIN EDAD NUMERICA: $($noAge.Count) clips / $(($noAge | ForEach-Object speaker_id | Sort-Object -Unique).Count) speakers ($(($noAge | ForEach-Object speaker_id | Sort-Object -Unique) -join ', '))"

$old = @($meta | Where-Object { $_.edad -match '^\d+$' -and [int]$_.edad -ge 100 })
$oldSum = ($old | ForEach-Object { [double]$_.duracion } | Measure-Object -Sum).Sum
$oldSpk = $old | Group-Object speaker_id | Sort-Object Count -Descending
"EDADES 100-121: $($old.Count) clips / $([math]::Round($oldSum/60,2)) min / $([math]::Round($old.Count/$total*100,1))% / $($oldSpk.Count) speakers"
$oldSpk | ForEach-Object {
    $e = ($_.Group | Select-Object -First 1).edad
    "  - $($_.Name): $($_.Count) clips (edad $e)"
}

$refsNone = @($meta | Where-Object { $_.archivo -match '(?i)^None[/\\]' })
"REFERENCIAS metadata -> None/: $($refsNone.Count)"

# Codigos de speaker reutilizados (mismo nombre base, varias edades) - riesgo de identidad
$baseNames = @{}
foreach ($g in ($meta | Group-Object speaker_id)) {
    $base = ($g.Name -split '@')[0]
    $edad = ($g.Group | Select-Object -First 1).edad
    if (-not $baseNames.ContainsKey($base)) { $baseNames[$base] = @() }
    $baseNames[$base] += "$($g.Name)(edad $edad, $($g.Count) clips)"
}
"CODIGOS REUTILIZADOS (mismo nombre base, >=2 speaker_id):"
$baseNames.GetEnumerator() | Where-Object { $_.Value.Count -ge 2 } | ForEach-Object {
    "  - $($_.Key): $($_.Value -join ' | ')"
}

# Patrones textuales (auditoria TN de S1)
$t = @($meta | ForEach-Object texto)
function Count-Match($rx) { @($t | Where-Object { $_ -cmatch $rx }).Count }   # -cmatch: case-sensitive
$pat = [ordered]@{
  "con digitos"                = Count-Match '\d'
  "con porcentaje %"           = Count-Match '%'
  "con simbolo $"              = Count-Match '\$'
  "monto en palabra"           = Count-Match '(?i)\b(peso|pesos|cuc|cup)\b'
  "siglas 2+ MAYUSC"           = Count-Match '\b[A-Z\u00C0-\u00D6\u00D8-\u00DE]{2,}\b'
  "abrev q/x/tb/etc/dr"        = Count-Match '(?i)\b(q|x|tb|etc|dr|sra|sr)\b'
  "artefactos < > (marcas)"    = Count-Match '[<>]'
  "mas de 200 chars"           = Count-Match '.{200,}'
  "vacio o whitespace"         = Count-Match '^\s*$'
}
"PATRONES TEXTUALES (de $total textos):"
$pat.GetEnumerator() | ForEach-Object { "  - $($_.Key): $($_.Value) ($([math]::Round($_.Value/$total*100,1))%)" }
"MUESTRAS con digitos:"; @($t | Where-Object { $_ -cmatch '\d' } | Select-Object -First 5) | ForEach-Object { "  > $_" }
"MUESTRAS con < >:";     @($t | Where-Object { $_ -cmatch '[<>]' } | Select-Object -First 4) | ForEach-Object { "  > $_" }
