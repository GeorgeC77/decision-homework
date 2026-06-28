$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function U([string]$s) {
    return [regex]::Replace($s, "\\u([0-9A-Fa-f]{4})", {
        param($m)
        return [string][char][Convert]::ToInt32($m.Groups[1].Value, 16)
    })
}

function XmlEscape([string]$s) {
    if ($null -eq $s) { return "" }
    return [System.Security.SecurityElement]::Escape($s)
}

function Clean-Line([string]$s) {
    if ($null -eq $s) { return "" }
    $s = $s -replace "`r", "`n"
    $s = $s -replace "`v", "`n"
    $s = $s -replace "[ \t]+", " "
    return $s.Trim()
}

function Is-Noise([string]$s, [string[]]$footers) {
    if ([string]::IsNullOrWhiteSpace($s)) { return $true }
    foreach ($footer in $footers) {
        if ($s -eq $footer) { return $true }
    }
    if ($s -match "^\d{1,3}$") { return $true }
    return $false
}

function Run-Pr([int]$size, [bool]$bold, [bool]$italic, [string]$color) {
    $cnFont = U "\u6977\u4f53"
    $enFont = "Times New Roman"
    $sz = [int]($size * 2)
    $b = ""
    if ($bold) { $b = "<w:b/>" }
    $i = ""
    if ($italic) { $i = "<w:i/>" }
    $c = ""
    if (-not [string]::IsNullOrWhiteSpace($color)) { $c = "<w:color w:val=`"$color`"/>" }
    return "<w:rPr><w:rFonts w:ascii=`"$enFont`" w:hAnsi=`"$enFont`" w:cs=`"$enFont`" w:eastAsia=`"$cnFont`"/>$b$i$c<w:sz w:val=`"$sz`"/><w:szCs w:val=`"$sz`"/></w:rPr>"
}

function Para([string]$text, [string]$style, [int]$size, [bool]$bold, [bool]$italic, [string]$color, [string]$align) {
    $pPr = ""
    if (-not [string]::IsNullOrWhiteSpace($style)) {
        $pPr += "<w:pStyle w:val=`"$style`"/>"
    }
    if (-not [string]::IsNullOrWhiteSpace($align)) {
        $pPr += "<w:jc w:val=`"$align`"/>"
    }
    if ($pPr.Length -gt 0) {
        $pPr = "<w:pPr>$pPr</w:pPr>"
    }
    $rPr = Run-Pr $size $bold $italic $color
    $safe = XmlEscape $text
    return "<w:p>$pPr<w:r>$rPr<w:t xml:space=`"preserve`">$safe</w:t></w:r></w:p>"
}

function PageBreak() {
    return "<w:p><w:r><w:br w:type=`"page`"/></w:r></w:p>"
}

function Write-Utf8([string]$path, [string]$content) {
    $encoding = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($path, $content, $encoding)
}

$outDir = Join-Path (Get-Location) "output"
if (-not (Test-Path -LiteralPath $outDir)) {
    New-Item -ItemType Directory -Path $outDir | Out-Null
}

$pptxPath = Get-ChildItem -LiteralPath $outDir -Filter "*.pptx" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
if ($null -eq $pptxPath) {
    throw "No PPTX file found in output."
}

$footerTexts = @(
    (U "\u7b2c\u4e8c\u7ae0 \u786e\u5b9a\u578b\u51b3\u7b56\u5206\u6790"),
    "Chapter 2"
)
$examplePattern = (U "\u4f8b") + "\s*2-\d+"

$slides = New-Object System.Collections.Generic.List[object]
$zip = [System.IO.Compression.ZipFile]::OpenRead($pptxPath.FullName)
try {
    $slideEntries = $zip.Entries |
        Where-Object { $_.FullName -match "^ppt/slides/slide([0-9]+)\.xml$" } |
        Sort-Object { [int]([regex]::Match($_.FullName, "slide([0-9]+)\.xml").Groups[1].Value) }

    foreach ($entry in $slideEntries) {
        $m = [regex]::Match($entry.FullName, "slide([0-9]+)\.xml")
        $slideNo = [int]$m.Groups[1].Value
        $stream = $entry.Open()
        try {
            $reader = New-Object System.IO.StreamReader($stream, [System.Text.Encoding]::UTF8)
            $xmlText = $reader.ReadToEnd()
        } finally {
            $stream.Dispose()
        }

        [xml]$xml = $xmlText
        $ns = New-Object System.Xml.XmlNamespaceManager($xml.NameTable)
        $ns.AddNamespace("a", "http://schemas.openxmlformats.org/drawingml/2006/main")
        $paras = $xml.SelectNodes("//a:p", $ns)

        $seen = @{}
        $lines = New-Object System.Collections.Generic.List[string]
        foreach ($paraNode in $paras) {
            $textNodes = $paraNode.SelectNodes(".//a:t", $ns)
            if ($textNodes.Count -eq 0) { continue }
            $parts = New-Object System.Collections.Generic.List[string]
            foreach ($textNode in $textNodes) {
                [void]$parts.Add($textNode.InnerText)
            }
            $joined = Clean-Line ([string]::Join("", $parts))
            foreach ($line in ($joined -split "`n")) {
                $line = Clean-Line $line
                if (Is-Noise $line $footerTexts) { continue }
                if (-not $seen.ContainsKey($line)) {
                    $seen[$line] = $true
                    [void]$lines.Add($line)
                }
            }
        }

        if ($lines.Count -gt 0) {
            $title = $lines[0]
        } else {
            $title = (U "\u5e7b\u706f\u7247 ") + $slideNo
        }
        [void]$slides.Add([pscustomobject]@{
            Index = $slideNo
            Title = $title
            Lines = $lines
        })
    }
} finally {
    $zip.Dispose()
}

$docxName = U "\u7b2c\u4e8c\u7ae0_\u786e\u5b9a\u578b\u51b3\u7b56\u5206\u6790_PPT\u6587\u672c\u6574\u7406\u7248.docx"
$docxPath = Join-Path $outDir $docxName
if (Test-Path -LiteralPath $docxPath) {
    $stem = [System.IO.Path]::GetFileNameWithoutExtension($docxPath)
    $ext = [System.IO.Path]::GetExtension($docxPath)
    $i = 2
    do {
        $docxPath = Join-Path $outDir ("$stem" + "_v$i" + "$ext")
        $i++
    } while (Test-Path -LiteralPath $docxPath)
}

$tmpDir = Join-Path $outDir ("_docx_build_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmpDir | Out-Null
New-Item -ItemType Directory -Path (Join-Path $tmpDir "_rels") | Out-Null
New-Item -ItemType Directory -Path (Join-Path $tmpDir "docProps") | Out-Null
New-Item -ItemType Directory -Path (Join-Path $tmpDir "word") | Out-Null
New-Item -ItemType Directory -Path (Join-Path $tmpDir "word/_rels") | Out-Null

$body = New-Object System.Text.StringBuilder
[void]$body.Append((Para (U "\u7b2c\u4e8c\u7ae0 \u786e\u5b9a\u578b\u51b3\u7b56\u5206\u6790") "Title" 24 $true $false "1F4E79" "center"))
[void]$body.Append((Para (U "PPT \u6587\u672c\u6574\u7406\u7248") "" 16 $true $false "444444" "center"))
[void]$body.Append((Para ((U "\u6765\u6e90\u8bfe\u4ef6\uff1a") + $pptxPath.Name) "" 11 $false $false "666666" "center"))
[void]$body.Append((Para ((U "\u6574\u7406\u65f6\u95f4\uff1a") + (Get-Date -Format "yyyy-MM-dd HH:mm") + (U "\uff1b\u5e7b\u706f\u7247\u6570\u91cf\uff1a") + $slides.Count) "" 11 $false $false "666666" "center"))
[void]$body.Append((Para (U "\u8bf4\u660e\uff1a\u672c\u6587\u6863\u63d0\u53d6\u8bfe\u4ef6\u4e2d\u7684\u53ef\u7f16\u8f91\u6587\u672c\uff0c\u53bb\u9664\u4e86\u9875\u811a\u548c\u9875\u7801\uff1b\u6559\u6750\u539f\u9875\u56fe\u7247\u9644\u5f55\u4e0d\u505a OCR\u3002") "" 11 $false $true "7A503C" "center"))
[void]$body.Append((PageBreak))

[void]$body.Append((Para (U "\u76ee\u5f55") "Heading1" 18 $true $false "1F4E79" ""))
foreach ($slide in $slides) {
    $line = ("{0:D2}. " -f $slide.Index) + $slide.Title
    [void]$body.Append((Para $line "" 11 $false $false "" ""))
}
[void]$body.Append((PageBreak))

$exampleSlides = @()
foreach ($slide in $slides) {
    $joined = [string]::Join("`n", [string[]]$slide.Lines)
    if ($joined -match $examplePattern) {
        $exampleSlides += $slide
    }
}

[void]$body.Append((Para (U "\u4f8b\u9898\u6587\u672c\u6c47\u603b") "Heading1" 18 $true $false "1F4E79" ""))
[void]$body.Append((Para ((U "\u5171\u6574\u7406\u51fa ") + $exampleSlides.Count + (U " \u9875\u542b\u4f8b\u9898\u7684\u8bfe\u4ef6\u6587\u672c\u3002")) "" 12 $false $false "" ""))
foreach ($slide in $exampleSlides) {
    $heading = (U "\u5e7b\u706f\u7247 ") + ("{0:D2}" -f $slide.Index) + (U "\uff1a") + $slide.Title
    [void]$body.Append((Para $heading "Heading2" 15 $true $false "216F78" ""))
    for ($i = 1; $i -lt $slide.Lines.Count; $i++) {
        [void]$body.Append((Para $slide.Lines[$i] "" 12 $false $false "" ""))
    }
}
[void]$body.Append((PageBreak))

[void]$body.Append((Para (U "\u8bfe\u4ef6\u5168\u6587\u6574\u7406") "Heading1" 18 $true $false "1F4E79" ""))
foreach ($slide in $slides) {
    $heading = (U "\u5e7b\u706f\u7247 ") + ("{0:D2}" -f $slide.Index) + (U "\uff1a") + $slide.Title
    [void]$body.Append((Para $heading "Heading2" 15 $true $false "216F78" ""))
    if ($slide.Lines.Count -le 1) {
        [void]$body.Append((Para (U "\uff08\u672c\u9875\u65e0\u53ef\u7f16\u8f91\u6b63\u6587\u6587\u672c\uff09") "" 11 $false $true "777777" ""))
    } else {
        for ($i = 1; $i -lt $slide.Lines.Count; $i++) {
            [void]$body.Append((Para $slide.Lines[$i] "" 12 $false $false "" ""))
        }
    }
}

$sectPr = "<w:sectPr><w:pgSz w:w=`"11906`" w:h=`"16838`"/><w:pgMar w:top=`"1021`" w:right=`"1077`" w:bottom=`"907`" w:left=`"1077`" w:header=`"708`" w:footer=`"708`" w:gutter=`"0`"/></w:sectPr>"
$documentXml = "<?xml version=`"1.0`" encoding=`"UTF-8`" standalone=`"yes`"?><w:document xmlns:w=`"http://schemas.openxmlformats.org/wordprocessingml/2006/main`" xmlns:r=`"http://schemas.openxmlformats.org/officeDocument/2006/relationships`"><w:body>" + $body.ToString() + $sectPr + "</w:body></w:document>"

$cnFont = U "\u6977\u4f53"
$stylesXml = "<?xml version=`"1.0`" encoding=`"UTF-8`" standalone=`"yes`"?><w:styles xmlns:w=`"http://schemas.openxmlformats.org/wordprocessingml/2006/main`"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii=`"Times New Roman`" w:hAnsi=`"Times New Roman`" w:cs=`"Times New Roman`" w:eastAsia=`"$cnFont`"/><w:sz w:val=`"24`"/><w:szCs w:val=`"24`"/></w:rPr></w:rPrDefault></w:docDefaults><w:style w:type=`"paragraph`" w:default=`"1`" w:styleId=`"Normal`"><w:name w:val=`"Normal`"/><w:qFormat/></w:style><w:style w:type=`"paragraph`" w:styleId=`"Title`"><w:name w:val=`"Title`"/><w:basedOn w:val=`"Normal`"/><w:qFormat/><w:rPr><w:b/><w:color w:val=`"1F4E79`"/><w:sz w:val=`"48`"/><w:rFonts w:ascii=`"Times New Roman`" w:hAnsi=`"Times New Roman`" w:cs=`"Times New Roman`" w:eastAsia=`"$cnFont`"/></w:rPr></w:style><w:style w:type=`"paragraph`" w:styleId=`"Heading1`"><w:name w:val=`"heading 1`"/><w:basedOn w:val=`"Normal`"/><w:qFormat/><w:rPr><w:b/><w:color w:val=`"1F4E79`"/><w:sz w:val=`"36`"/><w:rFonts w:ascii=`"Times New Roman`" w:hAnsi=`"Times New Roman`" w:cs=`"Times New Roman`" w:eastAsia=`"$cnFont`"/></w:rPr></w:style><w:style w:type=`"paragraph`" w:styleId=`"Heading2`"><w:name w:val=`"heading 2`"/><w:basedOn w:val=`"Normal`"/><w:qFormat/><w:rPr><w:b/><w:color w:val=`"216F78`"/><w:sz w:val=`"30`"/><w:rFonts w:ascii=`"Times New Roman`" w:hAnsi=`"Times New Roman`" w:cs=`"Times New Roman`" w:eastAsia=`"$cnFont`"/></w:rPr></w:style></w:styles>"

$contentTypes = "<?xml version=`"1.0`" encoding=`"UTF-8`" standalone=`"yes`"?><Types xmlns=`"http://schemas.openxmlformats.org/package/2006/content-types`"><Default Extension=`"rels`" ContentType=`"application/vnd.openxmlformats-package.relationships+xml`"/><Default Extension=`"xml`" ContentType=`"application/xml`"/><Override PartName=`"/word/document.xml`" ContentType=`"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml`"/><Override PartName=`"/word/styles.xml`" ContentType=`"application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml`"/><Override PartName=`"/docProps/core.xml`" ContentType=`"application/vnd.openxmlformats-package.core-properties+xml`"/><Override PartName=`"/docProps/app.xml`" ContentType=`"application/vnd.openxmlformats-officedocument.extended-properties+xml`"/></Types>"
$rels = "<?xml version=`"1.0`" encoding=`"UTF-8`" standalone=`"yes`"?><Relationships xmlns=`"http://schemas.openxmlformats.org/package/2006/relationships`"><Relationship Id=`"rId1`" Type=`"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument`" Target=`"word/document.xml`"/><Relationship Id=`"rId2`" Type=`"http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties`" Target=`"docProps/core.xml`"/><Relationship Id=`"rId3`" Type=`"http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties`" Target=`"docProps/app.xml`"/></Relationships>"
$docRels = "<?xml version=`"1.0`" encoding=`"UTF-8`" standalone=`"yes`"?><Relationships xmlns=`"http://schemas.openxmlformats.org/package/2006/relationships`"><Relationship Id=`"rId1`" Type=`"http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles`" Target=`"styles.xml`"/></Relationships>"
$core = "<?xml version=`"1.0`" encoding=`"UTF-8`" standalone=`"yes`"?><cp:coreProperties xmlns:cp=`"http://schemas.openxmlformats.org/package/2006/metadata/core-properties`" xmlns:dc=`"http://purl.org/dc/elements/1.1/`" xmlns:dcterms=`"http://purl.org/dc/terms/`" xmlns:dcmitype=`"http://purl.org/dc/dcmitype/`" xmlns:xsi=`"http://www.w3.org/2001/XMLSchema-instance`"><dc:title>" + (XmlEscape (U "\u7b2c\u4e8c\u7ae0 \u786e\u5b9a\u578b\u51b3\u7b56\u5206\u6790 PPT \u6587\u672c\u6574\u7406\u7248")) + "</dc:title><dc:creator>Codex</dc:creator><cp:lastModifiedBy>Codex</cp:lastModifiedBy></cp:coreProperties>"
$app = "<?xml version=`"1.0`" encoding=`"UTF-8`" standalone=`"yes`"?><Properties xmlns=`"http://schemas.openxmlformats.org/officeDocument/2006/extended-properties`" xmlns:vt=`"http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes`"><Application>Codex</Application></Properties>"

Write-Utf8 (Join-Path $tmpDir "[Content_Types].xml") $contentTypes
Write-Utf8 (Join-Path $tmpDir "_rels/.rels") $rels
Write-Utf8 (Join-Path $tmpDir "word/document.xml") $documentXml
Write-Utf8 (Join-Path $tmpDir "word/styles.xml") $stylesXml
Write-Utf8 (Join-Path $tmpDir "word/_rels/document.xml.rels") $docRels
Write-Utf8 (Join-Path $tmpDir "docProps/core.xml") $core
Write-Utf8 (Join-Path $tmpDir "docProps/app.xml") $app

[System.IO.Compression.ZipFile]::CreateFromDirectory($tmpDir, $docxPath)

$resolvedTmp = (Resolve-Path -LiteralPath $tmpDir).Path
$resolvedOut = (Resolve-Path -LiteralPath $outDir).Path
if ($resolvedTmp.StartsWith($resolvedOut, [System.StringComparison]::OrdinalIgnoreCase)) {
    Remove-Item -LiteralPath $tmpDir -Recurse -Force
}

Write-Output ("Created: " + $docxPath)
Write-Output ("Source PPTX: " + $pptxPath.FullName)
Write-Output ("Slides: " + $slides.Count)
Write-Output ("Example slides: " + $exampleSlides.Count)
