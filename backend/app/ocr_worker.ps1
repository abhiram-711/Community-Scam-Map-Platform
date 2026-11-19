param (
    [string]$ImagePath = "",
    [switch]$FromStdin = $false
)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    Add-Type -AssemblyName System.IO.Compression

    $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { 
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' 
    })[0]

    function Await($WinRtTask, $ResultType) {
        $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
        $netTask = $asTask.Invoke($null, @($WinRtTask))
        $netTask.Wait(-1) | Out-Null
        return $netTask.Result
    }

    [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
    [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null

    $stream = $null

    if ($ImagePath -and (Test-Path $ImagePath)) {
        $fs = [System.IO.File]::OpenRead($ImagePath)
        $stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($fs)
    } elseif ($FromStdin) {
        $rawInput = [Console]::In.ReadToEnd()
        if (-not $rawInput) {
            $res = @{ success = $false; error = "Empty input from stdin" }
            Write-Output ($res | ConvertTo-Json -Compress)
            exit 0
        }
        $cleanB64 = $rawInput.Trim()
        if ($cleanB64 -match '^data:image\/[a-zA-Z0-9\+\-\.]+;base64,(.+)$') {
            $cleanB64 = $matches[1]
        }
        $bytes = [Convert]::FromBase64String($cleanB64)
        $ms = New-Object System.IO.MemoryStream(,$bytes)
        $stream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($ms)
    } else {
        $res = @{ success = $false; error = "No ImagePath provided and FromStdin flag not set" }
        Write-Output ($res | ConvertTo-Json -Compress)
        exit 0
    }

    $decoderTask = [Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)
    $decoder = Await $decoderTask ([Windows.Graphics.Imaging.BitmapDecoder])

    $bitmapTask = $decoder.GetSoftwareBitmapAsync()
    $bitmap = Await $bitmapTask ([Windows.Graphics.Imaging.SoftwareBitmap])

    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if ($null -eq $engine) {
        $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new("en-US"))
    }

    if ($null -eq $engine) {
        $res = @{ success = $false; error = "No OCR engine available" }
        Write-Output ($res | ConvertTo-Json -Compress)
        exit 0
    }

    $ocrTask = $engine.RecognizeAsync($bitmap)
    $ocrResult = Await $ocrTask ([Windows.Media.Ocr.OcrResult])

    $lines = @()
    foreach ($line in $ocrResult.Lines) {
        $lines += $line.Text
    }
    $fullText = $ocrResult.Text

    # Secondary hero-region pass for tall smartphone payment screenshots (UPI hero amounts)
    if ($decoder.PixelHeight -gt 500 -and ($decoder.PixelHeight / $decoder.PixelWidth) -gt 1.4) {
        try {
            Add-Type -AssemblyName System.Drawing
            $heroBmp = $null
            if ($ImagePath -and (Test-Path $ImagePath)) {
                $rawImg = [System.Drawing.Bitmap]::FromFile($ImagePath)
                $cropY = [int]($rawImg.Height * 0.10)
                $cropH = [int]($rawImg.Height * 0.16)
                $rect = New-Object System.Drawing.Rectangle(0, $cropY, $rawImg.Width, $cropH)
                $cropImg = $rawImg.Clone($rect, $rawImg.PixelFormat)
                $msCrop = New-Object System.IO.MemoryStream
                $cropImg.Save($msCrop, [System.Drawing.Imaging.ImageFormat]::Png)
                $cropBytes = $msCrop.ToArray()
                $rawImg.Dispose()
                $cropImg.Dispose()
                $msCrop.Dispose()
                $cropRas = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream((New-Object System.IO.MemoryStream(,$cropBytes)))
                $cropDec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($cropRas)) ([Windows.Graphics.Imaging.BitmapDecoder])
                $heroBmp = Await ($cropDec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
            } elseif ($bytes) {
                $rawImg = [System.Drawing.Bitmap]::FromStream((New-Object System.IO.MemoryStream(,$bytes)))
                $cropY = [int]($rawImg.Height * 0.10)
                $cropH = [int]($rawImg.Height * 0.16)
                $rect = New-Object System.Drawing.Rectangle(0, $cropY, $rawImg.Width, $cropH)
                $cropImg = $rawImg.Clone($rect, $rawImg.PixelFormat)
                $msCrop = New-Object System.IO.MemoryStream
                $cropImg.Save($msCrop, [System.Drawing.Imaging.ImageFormat]::Png)
                $cropBytes = $msCrop.ToArray()
                $rawImg.Dispose()
                $cropImg.Dispose()
                $msCrop.Dispose()
                $cropRas = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream((New-Object System.IO.MemoryStream(,$cropBytes)))
                $cropDec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($cropRas)) ([Windows.Graphics.Imaging.BitmapDecoder])
                $heroBmp = Await ($cropDec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
            }
            if ($null -ne $heroBmp) {
                $heroOcr = Await ($engine.RecognizeAsync($heroBmp)) ([Windows.Media.Ocr.OcrResult])
                foreach ($hl in $heroOcr.Lines) {
                    if ($hl.Text -and -not ($lines -contains $hl.Text)) {
                        $lines += $hl.Text
                        $fullText += " " + $hl.Text
                    }
                }
            }
        } catch {
            # Ignore hero crop error gracefully
        }
    }

    $res = @{
        success = $true
        text = $fullText
        lines = $lines
    }
    Write-Output ($res | ConvertTo-Json -Compress)

} catch {
    $res = @{
        success = $false
        error = $_.Exception.Message
    }
    Write-Output ($res | ConvertTo-Json -Compress)
}
