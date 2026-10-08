# Baut Animationen und Übergänge in eine von build_v4.js erzeugte Datei ein (2026-10-08).
# Aufruf: pwsh -File scripts\slides\animate.ps1 docs\folien\Recherchekarte_v5.pptx
# Nutzt das installierte PowerPoint (COM). Elemente werden über ihre objectName aus build_v4.js gefunden.
param([Parameter(Mandatory = $true)][string]$Datei)

$fade = 10          # msoAnimEffectFade
$onClick = 1        # msoAnimTriggerOnPageClick
$withPrev = 2       # msoAnimTriggerWithPrevious
$smoothFade = 3849  # ppEffectFadeSmoothly

$pfad = (Resolve-Path $Datei).Path
$pp = New-Object -ComObject PowerPoint.Application
$pres = $pp.Presentations.Open($pfad, $false, $false, $false)

function Gruppe($folie, [string[]]$namen) {
    # erstes Element per Klick, die übrigen gleichzeitig
    $seq = $folie.TimeLine.MainSequence
    $erst = $true
    foreach ($n in $namen) {
        $form = $folie.Shapes.Item($n)
        $trigger = $(if ($erst) { $onClick } else { $withPrev })
        [void]$seq.AddEffect($form, $fade, 0, $trigger)
        $erst = $false
    }
}

try {
    foreach ($f in $pres.Slides) {
        $f.SlideShowTransition.EntryEffect = $smoothFade
        $f.SlideShowTransition.Duration = 0.5
    }
    $s2 = $pres.Slides.Item(2)
    foreach ($i in 0..2) { Gruppe $s2 @("s2_v$i", "s2_l$i") }

    Gruppe $pres.Slides.Item(7) @("s7_chip", "s7_chiptxt", "s7_reason")

    Gruppe $pres.Slides.Item(8) @("s8_arrow0", "s8_arrow1", "s8_arrow2", "s8_dot", "s8_vw", "s8_after")

    $s10 = $pres.Slides.Item(10)
    Gruppe $s10 @("s10_node_CATL", "s10_lab_CATL", "s10_CATL_BMW", "s10_CATL_VW", "s10_g1", "s10_g2")
    Gruppe $s10 @("s10_node_SDI", "s10_lab_SDI", "s10_SDI_BMW", "s10_SDI_VW")

    $pres.Save()
    "Animationen eingebaut: Folien 2, 7, 8, 10; Überblenden auf allen Folien"
}
finally {
    $pres.Close()
}
