$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$docx = Get-ChildItem -LiteralPath ".\output" -Filter "*.docx" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

Write-Output ("File: " + $docx.FullName)
$zip = [System.IO.Compression.ZipFile]::OpenRead($docx.FullName)
try {
    $zip.Entries | Select-Object -First 50 -ExpandProperty FullName
} finally {
    $zip.Dispose()
}
