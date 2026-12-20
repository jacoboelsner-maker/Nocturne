# Draws the written / printed faces of the five readable study and terrace clues as 2048 x 2048 PNGs:
#   T_C08_CarbonLetter, T_C09_ChequeStub, T_C10_Calendar, T_C12_BurntPage, T_C13_LetterLucia
# Text is copied from docs/PROPS_TEXT.md (sections C08, C09, C10, C12, C13). Do not reword it here.
# Layout follows tools/make_paper_texture.ps1 (the programme and role cards): the front of the sheet is
# drawn in the lower right (text box x 1070..1990, centred near y 1140), the back in the lower left,
# plain paper above.
# Re-runnable and deterministic (fixed seeds). Only ever writes the five files named above.
# Usage: powershell -ExecutionPolicy Bypass -File tools\art\make_paper_textures.ps1 [-Only C08,C12]
# This file is kept pure ASCII on purpose (Windows PowerShell 5.1 reads BOM-less files as ANSI).
param([string[]]$Only = @('C08', 'C09', 'C10', 'C12', 'C13'), [string]$OutDir = '')

Add-Type -AssemblyName System.Drawing
if ($OutDir -eq '') { $OutDir = Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'art\textures' }
if (-not (Test-Path $OutDir)) { throw "output folder not found: $OutDir" }

if (-not ('NoctPaperFx' -as [type])) {
    Add-Type -ReferencedAssemblies 'System.Drawing' -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public static class NoctPaperFx
{
    static float Hash(int x, int y, int s)
    {
        unchecked
        {
            uint h = (uint)x * 374761393u + (uint)y * 668265263u + (uint)s * 2246822519u;
            h = (h ^ (h >> 13)) * 1274126177u;
            h ^= (h >> 16);
            return (h & 0xFFFFFF) / 16777215f;
        }
    }
    static float VN(float x, float y, int s)
    {
        int xi = (int)Math.Floor(x); int yi = (int)Math.Floor(y);
        float fx = x - xi; float fy = y - yi;
        fx = fx * fx * (3f - 2f * fx); fy = fy * fy * (3f - 2f * fy);
        float a = Hash(xi, yi, s), b = Hash(xi + 1, yi, s), c = Hash(xi, yi + 1, s), d = Hash(xi + 1, yi + 1, s);
        return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
    }
    static float Fbm(float x, float y, int s, int o)
    {
        float sum = 0f, amp = 0.5f, tot = 0f;
        for (int i = 0; i < o; i++) { sum += VN(x, y, s + i * 17) * amp; tot += amp; x *= 2.03f; y *= 2.03f; amp *= 0.5f; }
        return sum / tot;
    }
    static float Clamp01(float v) { return v < 0f ? 0f : (v > 1f ? 1f : v); }
    static byte B(float v) { return (byte)(v < 0f ? 0f : (v > 255f ? 255f : v)); }
    static byte[] Get(Bitmap b)
    {
        Rectangle r = new Rectangle(0, 0, b.Width, b.Height);
        BitmapData d = b.LockBits(r, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
        byte[] a = new byte[d.Stride * b.Height];
        Marshal.Copy(d.Scan0, a, 0, a.Length);
        b.UnlockBits(d);
        return a;
    }
    static void Put(Bitmap b, byte[] a)
    {
        Rectangle r = new Rectangle(0, 0, b.Width, b.Height);
        BitmapData d = b.LockBits(r, ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb);
        Marshal.Copy(a, 0, d.Scan0, a.Length);
        b.UnlockBits(d);
    }
    static void Blur(float[] a, int w, int h, int r, int passes)
    {
        float[] t = new float[a.Length];
        float inv = 1f / (2 * r + 1);
        for (int p = 0; p < passes; p++)
        {
            for (int y = 0; y < h; y++)
            {
                int o = y * w; float s = 0f;
                for (int i = -r; i <= r; i++) s += a[o + Math.Min(Math.Max(i, 0), w - 1)];
                for (int x = 0; x < w; x++)
                {
                    t[o + x] = s * inv;
                    s += a[o + Math.Min(x + r + 1, w - 1)] - a[o + Math.Max(x - r, 0)];
                }
            }
            for (int x = 0; x < w; x++)
            {
                float s = 0f;
                for (int i = -r; i <= r; i++) s += t[Math.Min(Math.Max(i, 0), h - 1) * w + x];
                for (int y = 0; y < h; y++)
                {
                    a[y * w + x] = s * inv;
                    s += t[Math.Min(y + r + 1, h - 1) * w + x] - t[Math.Max(y - r, 0) * w + x];
                }
            }
        }
    }

    // Fills the bitmap with paper: base colour, slow uneven tone, laid/fibre streaks and fine grain.
    public static void Paper(Bitmap bmp, int r, int g, int b, int seed, float blotch, float grain)
    {
        int w = bmp.Width, h = bmp.Height;
        byte[] px = new byte[w * h * 4];
        for (int y = 0; y < h; y++)
        {
            for (int x = 0; x < w; x++)
            {
                float n = Fbm(x / 430f, y / 430f, seed, 3) - 0.5f;
                float m = Fbm(x / 70f, y / 70f, seed + 7, 2) - 0.5f;
                float f1 = VN(x / 2.6f, y / 95f, seed + 21) - 0.5f;
                float f2 = VN(x / 120f, y / 3.1f, seed + 29) - 0.5f;
                float gr = Hash(x, y, seed + 13) - 0.5f;
                float d = blotch * (n * 1.7f + m * 0.5f) + grain * (gr + f1 * 0.7f + f2 * 0.5f);
                int o = (y * w + x) * 4;
                px[o] = B(b * (1f + d * 1.35f));
                px[o + 1] = B(g * (1f + d * 1.05f));
                px[o + 2] = B(r * (1f + d));
                px[o + 3] = 255;
            }
        }
        Put(bmp, px);
    }

    // Turns a crisp ink layer into a soft carbon impression: slight spread, uneven pressure, one ink colour.
    public static void SoftenInk(Bitmap layer, int r, int g, int b, int seed, float minAlpha, float gain)
    {
        int w = layer.Width, h = layer.Height;
        byte[] px = Get(layer);
        float[] a = new float[w * h];
        for (int i = 0; i < a.Length; i++) a[i] = px[i * 4 + 3] / 255f;
        float[] s = (float[])a.Clone();
        Blur(s, w, h, 1, 1);
        for (int y = 0; y < h; y++)
        {
            for (int x = 0; x < w; x++)
            {
                int i = y * w + x;
                float v = (a[i] * 0.45f + s[i] * 0.85f) * gain;
                if (v <= 0.002f) { px[i * 4 + 3] = 0; continue; }
                float press = minAlpha + (1f - minAlpha) * Fbm(x / 34f, y / 34f, seed, 3);
                float speck = 0.86f + 0.14f * Hash(x, y, seed + 5);
                v = Clamp01(v) * press * speck;
                px[i * 4] = (byte)b; px[i * 4 + 1] = (byte)g; px[i * 4 + 2] = (byte)r; px[i * 4 + 3] = B(v * 255f);
            }
        }
        Put(layer, px);
    }

    // Burns everything outside the white area of the mask: toasted paper, browned ink, a scorched brown
    // rim, a charred edge and near-black ash beyond. The ink layer is composited here so it can brown.
    public static void Burn(Bitmap paper, Bitmap ink, Bitmap mask, int seed)
    {
        int w = paper.Width, h = paper.Height;
        byte[] pp = Get(paper); byte[] ik = Get(ink); byte[] mk = Get(mask);
        float[] f = new float[w * h];
        for (int i = 0; i < f.Length; i++) f[i] = mk[i * 4 + 2] / 255f;
        float[] gw = (float[])f.Clone();
        Blur(f, w, h, 15, 3);
        Blur(gw, w, h, 34, 3);
        for (int y = 0; y < h; y++)
        {
            for (int x = 0; x < w; x++)
            {
                int i = y * w + x; int o = i * 4;
                float fv = f[i];
                float n = (Fbm(x / 85f, y / 85f, seed, 4) - 0.5f) * 0.50f + (Fbm(x / 26f, y / 26f, seed + 5, 3) - 0.5f) * 0.34f + (Fbm(x / 7f, y / 7f, seed + 3, 2) - 0.5f) * 0.18f;
                float edge = Clamp01(4f * fv * (1f - fv) + 0.15f);
                float v = fv + n * edge;
                float pr, pg, pb;
                if (v < 0.44f)
                {
                    // ash and charred sheet
                    float c = Fbm(x / 13f, y / 13f, seed + 9, 3);
                    float c2 = Fbm(x / 60f, y / 60f, seed + 11, 2);
                    float grey = 11f + 13f * c + (Hash(x, y, seed + 15) - 0.5f) * 7f;
                    float near = Clamp01(gw[i] * 3.0f);
                    float flake = Clamp01((c2 - 0.56f) * 6f) * Clamp01((c - 0.45f) * 5f);
                    grey += near * 9f + flake * (10f + 26f * near);
                    pr = grey * 1.05f; pg = grey * 0.98f; pb = grey * 0.93f;
                }
                else
                {
                    float t = Clamp01((1.0f - (gw[i] + n * 0.35f)) / 0.52f);
                    float tt = t * (float)Math.Sqrt(t);
                    float r0 = pp[o + 2], g0 = pp[o + 1], b0 = pp[o];
                    pr = r0 * (1f - 0.24f * tt); pg = g0 * (1f - 0.40f * tt); pb = b0 * (1f - 0.62f * tt);
                    float ia = ik[o + 3] / 255f;
                    if (ia > 0f)
                    {
                        float bt = Clamp01(t * 1.7f);
                        float ir = ik[o + 2] + (92f - ik[o + 2]) * bt;
                        float ig = ik[o + 1] + (56f - ik[o + 1]) * bt;
                        float ib = ik[o] + (30f - ik[o]) * bt;
                        ia *= (1f - 0.25f * t);
                        pr += (ir - pr) * ia; pg += (ig - pg) * ia; pb += (ib - pb) * ia;
                    }
                    if (v < 0.50f)
                    {
                        float k = (v - 0.44f) / 0.06f;
                        pr = 17f + (74f - 17f) * k; pg = 14f + (42f - 14f) * k; pb = 12f + (20f - 12f) * k;
                    }
                    else if (v < 0.63f)
                    {
                        float k = (v - 0.50f) / 0.13f; k = k * k * (3f - 2f * k);
                        pr = 74f + (pr * 0.90f - 74f) * k; pg = 42f + (pg * 0.80f - 42f) * k; pb = 20f + (pb * 0.62f - 20f) * k;
                    }
                }
                pp[o] = B(pb); pp[o + 1] = B(pg); pp[o + 2] = B(pr); pp[o + 3] = 255;
            }
        }
        Put(paper, pp);
    }
}
'@
}

# ---------- shared constants ----------
$SIZE = 2048
$FX0 = 1070; $FX1 = 1990; $FCX = 1530     # front text box and its centre line
$DOT = [string][char]0x00B7                # middle dot
$DASH = [string][char]0x2014               # em dash
$AGRAVE = [string][char]0x00E0             # a with grave accent
$HANDFONT = 'Segoe Script'                 # Arturo's hand on every handwritten item
$HANDINK = [System.Drawing.Color]::FromArgb(238, 27, 34, 64)   # blue-black fountain pen
$HOUSEBLUE = [System.Drawing.Color]::FromArgb(255, 31, 47, 107) # the programme's deep blue (#1F2F6B)
$PX = [System.Drawing.GraphicsUnit]::Pixel
$TF = New-Object System.Drawing.StringFormat ([System.Drawing.StringFormat]::GenericTypographic)
$TF.FormatFlags = $TF.FormatFlags -bor [System.Drawing.StringFormatFlags]::MeasureTrailingSpaces

function New-Canvas {
    $bmp = New-Object System.Drawing.Bitmap $SIZE, $SIZE, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    return , $bmp
}
function New-Gfx($bmp) {
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    return , $g
}
function New-Font([string]$name, [single]$size, [string]$style = 'Regular') {
    $f = New-Object System.Drawing.Font $name, $size, ([System.Drawing.FontStyle]$style), $PX
    if ($f.Name -ne $name) { Write-Warning "font '$name' not installed, GDI+ substituted '$($f.Name)'" }
    return , $f
}
function Measure-W($g, [string]$s, $font) {
    return [single]$g.MeasureString($s, $font, [System.Drawing.PointF]::Empty, $TF).Width
}
# The same faint tooth as the programme (soft specks) plus short fibres.
function Add-PaperTooth($g, [int]$seed, [int]$specks = 9000, [int]$fibres = 2600) {
    $rnd = New-Object System.Random $seed
    for ($i = 0; $i -lt $specks; $i++) {
        $b = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb($rnd.Next(4, 14), 90, 70, 40))
        $g.FillEllipse($b, $rnd.Next(0, $SIZE), $rnd.Next(0, $SIZE), $rnd.Next(2, 9), $rnd.Next(2, 9)); $b.Dispose()
    }
    for ($i = 0; $i -lt $fibres; $i++) {
        if ($rnd.Next(0, 2) -eq 0) { $c = [System.Drawing.Color]::FromArgb($rnd.Next(10, 24), 255, 251, 238) }
        else { $c = [System.Drawing.Color]::FromArgb($rnd.Next(8, 20), 105, 85, 55) }
        $p = New-Object System.Drawing.Pen $c, 1
        $x = $rnd.Next(0, $SIZE); $y = $rnd.Next(0, $SIZE); $a = $rnd.NextDouble() * 6.283; $l = $rnd.Next(5, 22)
        $g.DrawLine($p, [single]$x, [single]$y, [single]($x + [Math]::Cos($a) * $l), [single]($y + [Math]::Sin($a) * $l)); $p.Dispose()
    }
}
# Letter-spaced line centred on $cx. Only characters $from..$to of $text are drawn (the rest keep their
# place), so a burnt letterhead lines up with the whole one. Returns the x where the last drawn glyph ends.
function Draw-Tracked($g, [string]$text, $font, $brush, [single]$cx, [single]$y, [single]$track, [int]$from = 0, [int]$to = -1) {
    if ($to -lt 0) { $to = $text.Length - 1 }
    $widths = @(); $total = 0.0
    foreach ($ch in $text.ToCharArray()) { $w = Measure-W $g ([string]$ch) $font; $widths += $w; $total += $w }
    $total += $track * ($text.Length - 1)
    $x = $cx - $total / 2.0; $end = $x
    for ($i = 0; $i -lt $text.Length; $i++) {
        if ($i -ge $from -and $i -le $to) {
            $g.DrawString([string]$text[$i], $font, $brush, [single]$x, [single]$y, $TF)
            $end = $x + $widths[$i]
        }
        $x += $widths[$i] + $track
    }
    return [single]$end
}
# One line of handwriting, very slightly off the horizontal. Returns its width.
function Draw-Hand($g, [string]$text, $font, $brush, [single]$x, [single]$y, [single]$angle = 0) {
    $st = $g.Save()
    $g.TranslateTransform($x, $y); $g.RotateTransform($angle)
    $g.DrawString($text, $font, $brush, 0, 0, $TF)
    $g.Restore($st)
    return [single](Measure-W $g $text $font)
}
function Get-Wrapped($g, [string]$text, $font, [single]$maxW, [single]$firstIndent = 0) {
    $lines = @(); $cur = ''; $limit = $maxW - $firstIndent
    foreach ($word in ($text -split ' ')) {
        if ($cur -eq '') { $try = $word } else { $try = "$cur $word" }
        if ((Measure-W $g $try $font) -le $limit -or $cur -eq '') { $cur = $try }
        else { $lines += $cur; $cur = $word; $limit = $maxW }
    }
    if ($cur -ne '') { $lines += $cur }
    return , $lines
}
# The engraved Casa Vale letterhead. Returns the x where each of the two lines ends.
function Draw-Letterhead($g, [single]$y, [int]$casaTo = -1, [int]$firTo = -1) {
    $b = New-Object System.Drawing.SolidBrush $HOUSEBLUE
    $f1 = New-Font 'Georgia' 50; $f2 = New-Font 'Georgia' 23 'Italic'
    $e1 = Draw-Tracked $g 'CASA VALE' $f1 $b $FCX $y 12 0 $casaTo
    $e2 = Draw-Tracked $g "$DOT  Firenze  $DOT" $f2 $b $FCX ($y + 70) 5 0 $firTo
    $f1.Dispose(); $f2.Dispose(); $b.Dispose()
    return @($e1, $e2)
}
# A soft crease across the whole sheet (front and back), for letters that were folded.
function Add-Fold($g, [single]$y) {
    $d = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(26, 80, 62, 36)), 2
    $l = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(46, 255, 252, 240)), 2
    $g.DrawLine($d, 0, $y, $SIZE, $y); $g.DrawLine($l, 0, ($y + 2), $SIZE, ($y + 2)); $d.Dispose(); $l.Dispose()
}
$OWN = @('T_C08_CarbonLetter.png', 'T_C09_ChequeStub.png', 'T_C10_Calendar.png', 'T_C12_BurntPage.png', 'T_C13_LetterLucia.png')
function Save-Texture($bmp, [string]$name) {
    if ($OWN -notcontains $name) { throw "refusing to write $name (not one of this script's five files)" }
    $out = New-Object System.Drawing.Bitmap $SIZE, $SIZE, ([System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g = [System.Drawing.Graphics]::FromImage($out); $g.DrawImageUnscaled($bmp, 0, 0); $g.Dispose()
    $path = Join-Path $OutDir $name
    $out.Save($path, [System.Drawing.Imaging.ImageFormat]::Png); $out.Dispose()
    "wrote $path"
}

# ---------- C08: carbon copy of the typed letter to Nico ----------
function Make-C08 {
    $bmp = New-Canvas
    [NoctPaperFx]::Paper($bmp, 238, 233, 217, 808, 0.040, 0.020)     # thin onion-skin, a little greyer than the card
    $g = New-Gfx $bmp
    Add-PaperTooth $g 808 5000 1600
    # onion-skin cockle: long faint light and dark waves
    $rnd = New-Object System.Random 1808
    for ($i = 0; $i -lt 26; $i++) {
        if ($i % 2 -eq 0) { $c = [System.Drawing.Color]::FromArgb(9, 255, 255, 250) } else { $c = [System.Drawing.Color]::FromArgb(6, 120, 110, 95) }
        $p = New-Object System.Drawing.Pen $c, ([single]$rnd.Next(5, 16))
        $y = $rnd.Next(0, $SIZE); $x = $rnd.Next(-200, 1400)
        $g.DrawBezier($p, [single]$x, [single]$y, [single]($x + 250), [single]($y + $rnd.Next(-40, 40)), [single]($x + 550), [single]($y + $rnd.Next(-40, 40)), [single]($x + 820), [single]($y + $rnd.Next(-25, 25)))
        $p.Dispose()
    }
    $lines = @(
        '                                   Isola di Vale, 18 August 1962',
        '',
        'Signor Nico Serra',
        '',
        'Caro Nico,',
        '',
        'Nocturne will be presented in October as the work of',
        'Arturo Vale. No other name will appear on it, in print',
        'or in conversation. That includes yours.',
        '',
        'Your contract with Casa Vale ends on 31 December 1962.',
        'It will not be renewed. You will be paid to the last day.',
        '',
        'You have a fine nose. Find a house that needs one.',
        '',
        '                                   A. V.'
    )
    # typed on a transparent layer, one glyph per cell, then softened into carbon
    $layer = New-Canvas
    $lg = New-Gfx $layer
    $font = New-Font 'Courier New' 23.2 'Bold'
    $adv = 13.9; $pitch = 46; $x0 = 1100; $y0 = 790
    $rnd = New-Object System.Random 62
    for ($r = 0; $r -lt $lines.Count; $r++) {
        $t = $lines[$r]
        for ($c = 0; $c -lt $t.Length; $c++) {
            $ch = [string]$t[$c]
            if ($ch -eq ' ') { continue }
            $dy = $rnd.NextDouble() * 0.8 - 0.4
            if ($ch -ceq 'e') { $dy -= 1.8 }                          # the Olivetti's raised lower-case e
            $br = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb($rnd.Next(205, 256), 0, 0, 0))
            $lg.DrawString($ch, $font, $br, [single]($x0 + $c * $adv + ($rnd.NextDouble() * 0.6 - 0.3)), [single]($y0 + $r * $pitch + $dy), $TF)
            $br.Dispose()
        }
    }
    $lg.Dispose(); $font.Dispose()
    [NoctPaperFx]::SoftenInk($layer, 52, 50, 112, 62, 0.74, 1.30)    # blue-violet carbon
    $g.DrawImageUnscaled($layer, 0, 0); $layer.Dispose()
    # two punch holes in the left margin (and where they come through on the back)
    foreach ($hy in @(1050, 1250)) {
        foreach ($hx in @(1058, 990)) {
            $sh = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(40, 60, 50, 35))
            $ho = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 30, 25, 20))
            $g.FillEllipse($sh, ($hx - 12), ($hy - 11), 25, 25); $g.FillEllipse($ho, ($hx - 10), ($hy - 10), 20, 20)
            $sh.Dispose(); $ho.Dispose()
        }
    }
    $g.Dispose()
    Save-Texture $bmp 'T_C08_CarbonLetter.png'; $bmp.Dispose()
}

# ---------- C09: the cheque book stub ----------
function Make-C09 {
    $bmp = New-Canvas
    [NoctPaperFx]::Paper($bmp, 228, 229, 208, 909, 0.034, 0.022)     # bank paper, faintly green
    $g = New-Gfx $bmp
    Add-PaperTooth $g 909 7000 2000
    $grey = [System.Drawing.Color]::FromArgb(255, 104, 104, 96)
    $gb = New-Object System.Drawing.SolidBrush $grey
    $rule = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(190, 104, 104, 96)), 2
    $thin = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(170, 104, 104, 96)), 1.4
    # printed frame and bank name
    $g.DrawRectangle($rule, 1092, 770, 876, 740)
    $g.DrawRectangle($thin, 1100, 778, 860, 724)
    $fb = New-Font 'Georgia' 25
    [void](Draw-Tracked $g "BANCO MERCANTILE TOSCANO $DOT FIRENZE" $fb $gb $FCX 822 5.2)
    $g.DrawLine($thin, 1100, 884, 1960, 884); $g.DrawLine($thin, 1100, 889, 1960, 889)
    # field labels, dotted writing lines, and the entries in Arturo's hand
    $fl = New-Font 'Georgia' 25
    $fh = New-Font $HANDFONT 50
    $hb = New-Object System.Drawing.SolidBrush $HANDINK
    $dots = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(200, 104, 104, 96)), 2
    $dots.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dot
    $rows = @(@('Data:', '18/8', -1.2), @('A favore di:', 'L.', -0.6), @('Lit.:', '2.000.000', -1.0))
    $y = 1030
    foreach ($row in $rows) {
        $g.DrawString($row[0], $fl, $gb, 1136, ($y - 30), $TF)
        $lx = 1136 + (Measure-W $g $row[0] $fl) + 16
        $g.DrawLine($dots, [single]$lx, [single]$y, 1924, [single]$y)
        [void](Draw-Hand $g $row[1] $fh $hb ($lx + 34) ($y - 74) $row[2])
        $y += 170
    }
    # perforation where the cheque was torn out
    $perf = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(150, 60, 55, 45))
    for ($py = 6; $py -lt $SIZE; $py += 15) { $g.FillEllipse($perf, 2012, $py, 5, 5) }
    $perf.Dispose(); $dots.Dispose(); $hb.Dispose(); $fh.Dispose(); $fl.Dispose(); $fb.Dispose(); $thin.Dispose(); $rule.Dispose(); $gb.Dispose()
    $g.Dispose()
    Save-Texture $bmp 'T_C09_ChequeStub.png'; $bmp.Dispose()
}

# ---------- C10: the desk calendar page ----------
function Make-C10 {
    $bmp = New-Canvas
    [NoctPaperFx]::Paper($bmp, 238, 231, 211, 1010, 0.034, 0.022)
    $g = New-Gfx $bmp
    Add-PaperTooth $g 1010 8000 2200
    $ink = [System.Drawing.Color]::FromArgb(255, 30, 40, 70)         # printed blue-black
    $pb = New-Object System.Drawing.SolidBrush $ink
    $f1 = New-Font 'Georgia' 46; $f2 = New-Font 'Georgia' 380 'Bold'; $f3 = New-Font 'Georgia' 58; $f4 = New-Font 'Georgia' 34 'Italic'
    [void](Draw-Tracked $g 'AGOSTO 1962' $f1 $pb $FCX 700 9)
    $pr = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(210, 30, 40, 70)), 2
    $g.DrawLine($pr, 1250, 776, 1810, 776)
    [void](Draw-Tracked $g '18' $f2 $pb $FCX 760 4)
    [void](Draw-Tracked $g 'SABATO' $f3 $pb $FCX 1206 14)
    [void](Draw-Tracked $g 'S. Elena' $f4 $pb $FCX 1290 1.5)
    $g.DrawLine($pr, 1250, 1356, 1810, 1356)
    # the one line in Arturo's hand, underlined once
    $fh = New-Font $HANDFONT 50
    $hb = New-Object System.Drawing.SolidBrush $HANDINK
    $text = "Mezzanotte $DASH la verit$AGRAVE."
    $w = Measure-W $g $text $fh
    $hx = $FCX - $w / 2; $hy = 1410
    [void](Draw-Hand $g $text $fh $hb $hx $hy -1.3)
    $up = New-Object System.Drawing.Pen $HANDINK, 3.4
    $up.StartCap = [System.Drawing.Drawing2D.LineCap]::Round; $up.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $uy = $hy + 92
    $g.DrawBezier($up, [single]($hx - 6), [single]($uy + 6), [single]($hx + $w * 0.3), [single]($uy - 4), [single]($hx + $w * 0.7), [single]($uy - 2), [single]($hx + $w + 14), [single]($uy - 16))
    $up.Dispose(); $hb.Dispose(); $fh.Dispose(); $pr.Dispose(); $f1.Dispose(); $f2.Dispose(); $f3.Dispose(); $f4.Dispose(); $pb.Dispose()
    $g.Dispose()
    Save-Texture $bmp 'T_C10_Calendar.png'; $bmp.Dispose()
}

# ---------- C12: the burnt page ----------
function Make-C12 {
    $bmp = New-Canvas
    [NoctPaperFx]::Paper($bmp, 236, 226, 201, 1212, 0.045, 0.024)     # heavy cream letter paper
    $g = New-Gfx $bmp
    Add-PaperTooth $g 1212 9000 2600
    $g.Dispose()
    # ink on its own layer so the heat can brown it
    $ink = New-Canvas
    $ig = New-Gfx $ink
    # surviving letterhead: "CASA VA" and the dot and "Fire" of the Firenze line
    $ends = Draw-Letterhead $ig 700 6 6
    $vaEnd = $ends[0]; $fireEnd = $ends[1]
    $fh = New-Font $HANDFONT 32
    $hb = New-Object System.Drawing.SolidBrush $HANDINK
    # the readable fragment; the ellipses of PROPS_TEXT.md are the burnt gaps, not written marks
    $x1 = 1296; $y1 = 862;  $w1 = Draw-Hand $ig 'a mezzanotte' $fh $hb $x1 $y1 -0.5
    $x2 = 1204; $y2 = 936;  $w2 = Draw-Hand $ig 'il ladro che siede alla mia tavola' $fh $hb $x2 $y2 -0.4
    $x3 = 1300; $y3 = 1010; $w3 = Draw-Hand $ig 'Duvall, Parigi' $fh $hb $x3 $y3 -0.6
    $x4 = 1250; $y4 = 1084; $w4 = Draw-Hand $ig 'quarant' $fh $hb $x4 $y4 -0.3
    $hb.Dispose(); $fh.Dispose(); $ig.Dispose()
    # the unburnt tongue, front (right half) and the same shape seen from the back (mirrored, left half)
    $pts = @(
        @(1262, 664), @(($vaEnd + 30), 660), @(($vaEnd + 28), 752), @(($fireEnd + 30), 790), @(($fireEnd + 44), 838),
        @(($x1 + $w1 + 60), 868), @(($x2 + $w2 + 26), 930), @(($x2 + $w2 + 40), 996),
        @(($x3 + $w3 + 110), 1022), @(($x3 + $w3 + 48), 1050), @(($x3 + $w3 + 40), 1078),
        @(($x4 + $w4 + 60), 1098), @(($x4 + $w4 + 24), 1150), @(($x4 + 90), 1196),
        @(($x4 - 42), 1166), @(($x3 - 62), 1092), @(($x3 - 50), 1030),
        @(($x2 - 44), 1004), @(($x2 - 50), 936), @(($x1 - 56), 900), @(($x1 - 62), 846), @(1238, 752)
    )
    $front = New-Object 'System.Drawing.PointF[]' $pts.Count
    $back = New-Object 'System.Drawing.PointF[]' $pts.Count
    for ($i = 0; $i -lt $pts.Count; $i++) {
        $front[$i] = New-Object System.Drawing.PointF ([single]$pts[$i][0]), ([single]$pts[$i][1])
        $back[$i] = New-Object System.Drawing.PointF ([single]($SIZE - $pts[$i][0])), ([single]$pts[$i][1])
    }
    $mask = New-Canvas
    $mg = New-Gfx $mask
    $mg.Clear([System.Drawing.Color]::Black)
    $mg.FillClosedCurve([System.Drawing.Brushes]::White, $front, [System.Drawing.Drawing2D.FillMode]::Winding, 0.35)
    $mg.FillClosedCurve([System.Drawing.Brushes]::White, $back, [System.Drawing.Drawing2D.FillMode]::Winding, 0.35)
    $mg.Dispose()
    [NoctPaperFx]::Burn($bmp, $ink, $mask, 1212)
    $ink.Dispose(); $mask.Dispose()
    Save-Texture $bmp 'T_C12_BurntPage.png'; $bmp.Dispose()
}

# ---------- C13: Arturo's letter to Lucia ----------
function Make-C13 {
    $bmp = New-Canvas
    [NoctPaperFx]::Paper($bmp, 236, 226, 201, 1313, 0.040, 0.022)     # the same heavy cream sheet as C12
    $g = New-Gfx $bmp
    Add-PaperTooth $g 1313 9000 2600
    Add-Fold $g 930; Add-Fold $g 1350                                # folded in three
    [void](Draw-Letterhead $g 690)
    $fh = New-Font $HANDFONT 31
    $fs = New-Font $HANDFONT 40
    $hb = New-Object System.Drawing.SolidBrush $HANDINK
    $rnd = New-Object System.Random 1313
    $left = 1112; $maxW = 836; $pitch = 55; $indent = 46
    $y = 850
    [void](Draw-Hand $g 'Lucia, cara,' $fh $hb $left $y -0.5)
    $y += $pitch + 22
    $paras = @(
        'All these summers, and you still look at me as if I had forgotten your line. I never forgot one.',
        'Tonight at midnight I end our little game for good. I will name the thief who sits at my own table, the one who has been selling Nocturne to Paris. Do not be frightened, cara. Be in the front row.'
    )
    foreach ($p in $paras) {
        $lines = Get-Wrapped $g $p $fh $maxW $indent
        for ($i = 0; $i -lt $lines.Count; $i++) {
            $x = $left + $rnd.Next(-4, 5); if ($i -eq 0) { $x += $indent }
            [void](Draw-Hand $g $lines[$i] $fh $hb $x $y ([single]($rnd.NextDouble() * 0.7 - 0.6)))
            $y += $pitch
        }
        $y += 22
    }
    $y += 6
    [void](Draw-Hand $g 'Sempre tuo,' $fh $hb 1560 $y -0.8)
    $y += $pitch + 4
    [void](Draw-Hand $g 'Arturo' $fs $hb 1640 $y -2.2)
    $hb.Dispose(); $fs.Dispose(); $fh.Dispose(); $g.Dispose()
    Save-Texture $bmp 'T_C13_LetterLucia.png'; $bmp.Dispose()
}

foreach ($id in $Only) {
    switch ($id.ToUpper()) {
        'C08' { Make-C08 }
        'C09' { Make-C09 }
        'C10' { Make-C10 }
        'C12' { Make-C12 }
        'C13' { Make-C13 }
        default { Write-Warning "unknown id $id (use C08, C09, C10, C12, C13)" }
    }
}
