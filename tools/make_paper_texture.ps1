# Draws the printed face of a paper prop as a 2048 x 2048 PNG in the layout the examine asset's paper
# mesh expects: back of the sheet in the lower left, front in the lower right, plain paper above.
# Usage: .\make_paper_texture.ps1 -Out <png> -Front <lines> -Back <lines>
# A line starting with '#' is a heading, '##' a small heading, '~' is printed in deep blue, '' is a gap.
param([string]$Out, [string[]]$Front, [string[]]$Back, [string]$Paper = '#E9DFC6', [string]$Ink = '#1B1A17', [string]$Blue = '#1F2F6B')
Add-Type -AssemblyName System.Drawing
$bmp = New-Object System.Drawing.Bitmap 2048, 2048
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.Clear([System.Drawing.ColorTranslator]::FromHtml($Paper))
# faint paper tooth so it is not a flat colour
$rnd = New-Object System.Random 1962
for ($i = 0; $i -lt 9000; $i++) {
    $a = $rnd.Next(4, 14); $c = [System.Drawing.Color]::FromArgb($a, 90, 70, 40)
    $b = New-Object System.Drawing.SolidBrush $c
    $g.FillEllipse($b, $rnd.Next(0, 2048), $rnd.Next(0, 2048), $rnd.Next(2, 9), $rnd.Next(2, 9)); $b.Dispose()
}
$inkBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml($Ink))
$blueBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml($Blue))
$fmt = New-Object System.Drawing.StringFormat; $fmt.Alignment = [System.Drawing.StringAlignment]::Center
function Draw-Face([string[]]$lines, [single]$x0, [single]$x1, [single]$y0) {
    $y = $y0
    foreach ($l in $lines) {
        $brush = $inkBrush; $size = 30; $style = [System.Drawing.FontStyle]::Regular; $t = $l
        if ($l.StartsWith('##')) { $t = $l.Substring(2).Trim(); $size = 34; $style = [System.Drawing.FontStyle]::Italic }
        elseif ($l.StartsWith('#')) { $t = $l.Substring(1).Trim(); $size = 50 }
        elseif ($l.StartsWith('~')) { $t = $l.Substring(1).Trim(); $brush = $blueBrush; $size = 44; $style = [System.Drawing.FontStyle]::Bold }
        if ($t -eq '') { $y += 34; continue }
        $font = New-Object System.Drawing.Font 'Georgia', $size, $style, ([System.Drawing.GraphicsUnit]::Pixel)
        $rect = New-Object System.Drawing.RectangleF $x0, $y, ($x1 - $x0), 400
        $h = $g.MeasureString($t, $font, [int]($x1 - $x0), $fmt).Height
        $g.DrawString($t, $font, $brush, $rect, $fmt)
        $y += $h + 10; $font.Dispose()
    }
}
Draw-Face $Back 70 950 760
Draw-Face $Front 1070 1990 700
$g.Dispose(); $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
"wrote $Out"
