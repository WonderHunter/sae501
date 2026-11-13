# Maquette d'écran de jeu : le HUD par-dessus une vue de course
# (position, tour, chrono, objet, perles, jauge de turbo et mini-carte du circuit).
# Exemple : .\hud.ps1 -Image ..\niveaux\recif-bonbon\vue_course.png -Reperes ..\niveaux\recif-bonbon\plan_reperes.json -Sortie ..\niveaux\recif-bonbon\vue_course_hud.png
param(
  [Parameter(Mandatory = $true)][string]$Image,
  [Parameter(Mandatory = $true)][string]$Reperes,
  [Parameter(Mandatory = $true)][string]$Sortie
)
Add-Type -AssemblyName System.Drawing
function C([string]$hex, [int]$a = 255) { [System.Drawing.Color]::FromArgb($a, [System.Drawing.ColorTranslator]::FromHtml("#" + $hex)) }

$fond = [System.Drawing.Image]::FromFile($Image)
$ecran = New-Object System.Drawing.Bitmap 1920, 1080
$g = [System.Drawing.Graphics]::FromImage($ecran)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.DrawImage($fond, 0, 0, 1920, 1080)
$fond.Dispose()

$famille = New-Object System.Drawing.FontFamily "Segoe UI Black"
$indigo = "1A0B4C"

# Texte épais avec un contour, façon Fall Guys
function Contour([string]$texte, [float]$taille, [float]$x, [float]$y, [string]$remplissage = "FFFFFF", [float]$epaisseur = 9) {
  $chemin = New-Object System.Drawing.Drawing2D.GraphicsPath
  $chemin.AddString($texte, $famille, [int][System.Drawing.FontStyle]::Regular, $taille, (New-Object System.Drawing.PointF $x, $y),
    [System.Drawing.StringFormat]::GenericTypographic)
  $stylo = New-Object System.Drawing.Pen (C $indigo), $epaisseur
  $stylo.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
  $g.DrawPath($stylo, $chemin)
  $g.FillPath((New-Object System.Drawing.SolidBrush (C $remplissage)), $chemin)
}

function Arrondi([float]$x, [float]$y, [float]$l, [float]$h, [float]$r) {
  $chemin = New-Object System.Drawing.Drawing2D.GraphicsPath
  $chemin.AddArc($x, $y, 2 * $r, 2 * $r, 180, 90)
  $chemin.AddArc($x + $l - 2 * $r, $y, 2 * $r, 2 * $r, 270, 90)
  $chemin.AddArc($x + $l - 2 * $r, $y + $h - 2 * $r, 2 * $r, 2 * $r, 0, 90)
  $chemin.AddArc($x, $y + $h - 2 * $r, 2 * $r, 2 * $r, 90, 90)
  $chemin.CloseFigure()
  return $chemin
}

function Panneau([float]$x, [float]$y, [float]$l, [float]$h, [float]$r = 26, [string]$hexa = $indigo, [int]$a = 165) {
  $chemin = Arrondi $x $y $l $h $r
  $g.FillPath((New-Object System.Drawing.SolidBrush (C $hexa $a)), $chemin)
  $g.DrawPath((New-Object System.Drawing.Pen (C "FFFFFF" 90), 3), $chemin)
}

function Bulle([float]$cx, [float]$cy, [float]$r, [string]$centre, [string]$bord) {
  $chemin = New-Object System.Drawing.Drawing2D.GraphicsPath
  $chemin.AddEllipse($cx - $r, $cy - $r, 2 * $r, 2 * $r)
  $degrade = New-Object System.Drawing.Drawing2D.PathGradientBrush $chemin
  $degrade.CenterPoint = New-Object System.Drawing.PointF ($cx - $r * 0.3), ($cy - $r * 0.3)
  $degrade.CenterColor = C $centre
  $degrade.SurroundColors = @(C $bord)
  $g.FillPath($degrade, $chemin)
  $g.DrawEllipse((New-Object System.Drawing.Pen (C $indigo), 4), $cx - $r, $cy - $r, 2 * $r, 2 * $r)
  $g.FillEllipse((New-Object System.Drawing.SolidBrush (C "FFFFFF" 230)), $cx - $r * 0.55, $cy - $r * 0.6, $r * 0.42, $r * 0.3)
}

# --- position (en haut à gauche) -------------------------------------------------
Panneau 34 28 300 170
Contour "6" 150 58 18 "FFE500" 12
Contour "e" 58 150 44 "FFE500" 8
Contour "/6" 52 206 104 "FFFFFF" 8
$tag = Arrondi 34 210 96 52 22
$g.FillPath((New-Object System.Drawing.SolidBrush (C "FFE500")), $tag)
$g.DrawString("J1", (New-Object System.Drawing.Font "Segoe UI Black", 26, ([System.Drawing.FontStyle]::Regular), ([System.Drawing.GraphicsUnit]::Pixel)),
  (New-Object System.Drawing.SolidBrush (C $indigo)), 58, 216)

# --- tour et chrono (en haut à droite) ----------------------------------------------
Panneau 1546 28 340 170
Contour "TOUR" 40 1574 44 "FFFFFF" 7
Contour "2/3" 70 1712 26 "FFE500" 10
Contour "01:12.48" 52 1574 112 "C5FAFE" 8

# --- objet (en haut au milieu) --------------------------------------------------------
Panneau 890 24 140 140 34
Bulle 960 94 46 "E8FDFF" "0FCFFE"
Contour "BULLE" 26 916 168 "FFFFFF" 6

# --- perles (en bas à gauche) ------------------------------------------------------------
Panneau 34 930 290 116
Bulle 104 988 40 "FFFFFF" "D9C2FF"
Contour "x 12" 66 162 950 "FFFFFF" 10

# --- jauge de turbo (en bas au milieu) ------------------------------------------------------
Panneau 640 968 640 80 40
Contour "TURBO" 36 668 984 "0FCFFE" 7
for ($k = 0; $k -lt 10; $k++) {
  $case = Arrondi (820 + $k * 44) 986 36 44 12
  $plein = $k -lt 7
  $g.FillPath((New-Object System.Drawing.SolidBrush $(if ($plein) { C "0FCFFE" } else { C "FFFFFF" 60 })), $case)
  if ($plein) { $g.FillRectangle((New-Object System.Drawing.SolidBrush (C "FFFFFF" 120)), (826 + $k * 44), 992, 24, 8) }
}

# --- mini-carte (en bas à droite) -----------------------------------------------------------
Panneau 1560 690 326 356 30
$donnees = Get-Content -Raw -Encoding UTF8 $Reperes | ConvertFrom-Json
$points = @($donnees.piste)
$xs = $points | ForEach-Object { [float]$_[0] }; $ys = $points | ForEach-Object { [float]$_[1] }
$xmin = ($xs | Measure-Object -Minimum).Minimum; $xmax = ($xs | Measure-Object -Maximum).Maximum
$ymin = ($ys | Measure-Object -Minimum).Minimum; $ymax = ($ys | Measure-Object -Maximum).Maximum
$echelle = [math]::Min(270 / ($xmax - $xmin), 290 / ($ymax - $ymin))
$ox = 1560 + (326 - ($xmax - $xmin) * $echelle) / 2; $oy = 690 + (356 - ($ymax - $ymin) * $echelle) / 2
function Carte($p) { New-Object System.Drawing.PointF ($ox + ([float]$p[0] - $xmin) * $echelle), ($oy + ([float]$p[1] - $ymin) * $echelle) }
$trace = [System.Drawing.PointF[]]($points | ForEach-Object { Carte $_ })
$bord = New-Object System.Drawing.Pen (C "FFFFFF"), 22; $bord.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$route = New-Object System.Drawing.Pen (C "7B6BE0"), 14; $route.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
$g.DrawPolygon($bord, $trace)
$g.DrawPolygon($route, $trace)
# ligne de départ
$depart = Carte $donnees.reperes.depart
$g.FillRectangle((New-Object System.Drawing.SolidBrush (C "FFFFFF")), ($depart.X - 3), ($depart.Y - 11), 6, 22)
# coureurs : autour du peloton, le joueur derrière
$peloton = Carte $donnees.reperes.peloton
$proche = 0; $mieux = 1e9
for ($i = 0; $i -lt $trace.Count; $i++) {
  $d = [math]::Pow($trace[$i].X - $peloton.X, 2) + [math]::Pow($trace[$i].Y - $peloton.Y, 2)
  if ($d -lt $mieux) { $mieux = $d; $proche = $i }
}
$couleurs = @("FF6F91", "FF9400", "2E2470", "FFE500", "0FCFFE")
for ($k = 0; $k -lt 5; $k++) {
  $p = $trace[($proche + 3 - $k + $trace.Count) % $trace.Count]
  $g.FillEllipse((New-Object System.Drawing.SolidBrush (C $couleurs[$k])), ($p.X - 8), ($p.Y - 8), 16, 16)
  $g.DrawEllipse((New-Object System.Drawing.Pen (C "FFFFFF"), 2), ($p.X - 8), ($p.Y - 8), 16, 16)
}
$moi = $trace[($proche - 3 + $trace.Count) % $trace.Count]
$g.FillEllipse((New-Object System.Drawing.SolidBrush (C "884AEB")), ($moi.X - 13), ($moi.Y - 13), 26, 26)
$g.DrawEllipse((New-Object System.Drawing.Pen (C "FFE500"), 4), ($moi.X - 13), ($moi.Y - 13), 26, 26)

$g.Dispose()
$ecran.Save($Sortie, [System.Drawing.Imaging.ImageFormat]::Png)
"OK $Sortie"
