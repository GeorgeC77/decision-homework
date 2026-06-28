$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function U([string]$s) {
    return [regex]::Replace($s, "\\u([0-9A-Fa-f]{4})", {
        param($m)
        return [string][char][Convert]::ToInt32($m.Groups[1].Value, 16)
    })
}

$outDir = Join-Path (Get-Location) "output"
$docx = Get-ChildItem -LiteralPath $outDir -Filter "*.docx" |
    Where-Object { $_.Name -like "*PPT*" } |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

if ($null -eq $docx) {
    throw "No PPT text DOCX found."
}

$zip = [System.IO.Compression.ZipFile]::OpenRead($docx.FullName)
try {
    $docEntry = $zip.GetEntry("word/document.xml")
    $styleEntry = $zip.GetEntry("word/styles.xml")
    if ($null -eq $docEntry) { throw "word/document.xml missing." }
    if ($null -eq $styleEntry) { throw "word/styles.xml missing." }

    $reader = New-Object System.IO.StreamReader($docEntry.Open(), [System.Text.Encoding]::UTF8)
    try {
        $docXml = $reader.ReadToEnd()
    } finally {
        $reader.Dispose()
    }

    $reader2 = New-Object System.IO.StreamReader($styleEntry.Open(), [System.Text.Encoding]::UTF8)
    try {
        $styleXml = $reader2.ReadToEnd()
    } finally {
        $reader2.Dispose()
    }

    [xml]$parsed = $docXml
    [xml]$parsedStyles = $styleXml

    $slideLabel = U "\u5e7b\u706f\u7247"
    $exampleLabel = U "\u4f8b"
    $cnFont = U "\u6977\u4f53"

    Write-Output ("File: " + $docx.FullName)
    Write-Output ("Size MB: " + [math]::Round($docx.Length / 1MB, 2))
    Write-Output ("Zip entries: " + $zip.Entries.Count)
    Write-Output ("Slide label count: " + ([regex]::Matches($docXml, [regex]::Escape($slideLabel)).Count))
    Write-Output ("Example marker count: " + ([regex]::Matches($docXml, [regex]::Escape($exampleLabel) + "\s*2-").Count))
    Write-Output ("Font marker KaiTi: " + ([regex]::Matches($docXml + $styleXml, [regex]::Escape($cnFont)).Count))
    Write-Output ("Font marker Times New Roman: " + ([regex]::Matches($docXml + $styleXml, "Times New Roman").Count))
} finally {
    $zip.Dispose()
}
