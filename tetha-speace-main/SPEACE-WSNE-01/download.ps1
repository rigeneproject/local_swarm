$ErrorActionPreference = 'Stop'
$revision = '1ca50ef01360affdefa2f704371f9d51ba7291d8'
$repo = 'weightspacelabs/theta-200M'
$root = Join-Path $PSScriptRoot "../.venv-wsne/$revision"
$files = (Invoke-RestMethod "https://huggingface.co/api/models/$repo/revision/${revision}?blobs=true").siblings
foreach ($file in $files) {
    $name = $file.rfilename
    if ($name -notin @('config.json','model/config.json','model/model.safetensors','preprocessing/lape.safetensors','preprocessing/lape_config.json','preprocessing/lape_index.json')) { continue }
    $path = Join-Path $root $name
    Write-Output $name
    if (!(Test-Path -LiteralPath $path)) {
        curl.exe -fsSL --retry 4 --create-dirs -C - -o "$path.part" "https://huggingface.co/$repo/resolve/$revision/$name"
        if ($LASTEXITCODE) { throw "Download fallito: $name" }
        Move-Item -LiteralPath "$path.part" -Destination $path
    }
    if ((Get-Item -LiteralPath $path).Length -ne $file.size) { throw "Dimensione errata: $name" }
    if ($file.lfs -and (Get-FileHash -LiteralPath $path).Hash -ne $file.lfs.sha256) { throw "SHA256 errato: $name" }
}
if (!(Test-Path "$root/model/model.safetensors")) { throw 'Checkpoint assente' }
