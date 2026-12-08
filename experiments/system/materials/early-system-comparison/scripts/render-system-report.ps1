param([string]$Version='v1')
$ErrorActionPreference='Stop'
if($Version -notmatch '^v[1-9][0-9]*$'){throw 'Invalid version'}
$work='<workspace>\deliverables\2026-12-04\system-comparison'
$candidate=Join-Path $work ('drafts\candidate-'+$Version)
$items=@(
 @{File='02-omarchy-system-comparison-report.docx';Name='system'}
)
$manifest=Join-Path $work ('validation\render-'+$Version+'.json')
if(Test-Path -LiteralPath $manifest){throw 'Manifest already exists'}
foreach($item in $items){
 if(-not(Test-Path -LiteralPath (Join-Path $candidate $item.File))){throw 'Missing candidate'}
 if(Test-Path -LiteralPath (Join-Path $work ('renders\'+$item.Name+'-'+$Version))){throw 'Render destination already exists'}
}
if(@(Get-Process WINWORD -ErrorAction SilentlyContinue).Count -ne 0){throw 'Existing Word process preserved; rendering not started'}
Add-Type -AssemblyName System.Drawing
$word=$null;$document=$null;$results=@()
try{
 $word=New-Object -ComObject Word.Application
 if($word.Documents.Count -ne 0){$word=$null;throw 'Existing documents preserved'}
 $word.Visible=$false;$word.DisplayAlerts=0;$word.AutomationSecurity=3
 foreach($item in $items){
  $inputPath=Join-Path $candidate $item.File
  $out=Join-Path $work ('renders\'+$item.Name+'-'+$Version)
  $document=$word.Documents.Open($inputPath,$false,$true,$false)
  $document.ActiveWindow.View.Type=3
  $document.Fields.Update()|Out-Null
  $document.Repaginate()
  $pages=$document.ActiveWindow.Panes.Item(1).Pages
  $count=$pages.Count
  if($count -lt 1 -or $count -gt 70){throw "Unexpected page count $count"}
  [System.IO.Directory]::CreateDirectory($out)|Out-Null
  $width=[int][Math]::Round($document.PageSetup.PageWidth/72*150)
  $height=[int][Math]::Round($document.PageSetup.PageHeight/72*150)
  $pageTexts=@();$headings=@()
  for($i=1;$i -le $count;$i++){
   $bits=[byte[]]$pages.Item($i).EnhMetaFileBits
   if($bits.Length -lt 100){throw 'Invalid page metafile'}
   $stream=[System.IO.MemoryStream]::new($bits,$false)
   $meta=[System.Drawing.Imaging.Metafile]::new($stream)
   $bitmap=[System.Drawing.Bitmap]::new($width,$height);$bitmap.SetResolution(150,150)
   $g=[System.Drawing.Graphics]::FromImage($bitmap)
   try{
    $g.Clear([System.Drawing.Color]::White)
    $g.SmoothingMode=[System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.TextRenderingHint=[System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.DrawImage($meta,[System.Drawing.Rectangle]::new(0,0,$width,$height))
    $png=Join-Path $out ('page-'+$i+'.png')
    $f=[System.IO.File]::Open($png,[System.IO.FileMode]::CreateNew,[System.IO.FileAccess]::Write)
    try{$bitmap.Save($f,[System.Drawing.Imaging.ImageFormat]::Png)}finally{$f.Dispose()}
   }finally{$g.Dispose();$bitmap.Dispose();$meta.Dispose();$stream.Dispose()}
   $start=$document.GoTo(1,1,$i).Start
   if($i -lt $count){$end=$document.GoTo(1,1,($i+1)).Start}else{$end=$document.Content.End}
   $pageTexts+=@{page=$i;text=$document.Range($start,$end).Text}
  }
  foreach($p in $document.Paragraphs){
   if($p.OutlineLevel -le 3){$headings+=@{text=$p.Range.Text.Trim();page=$p.Range.Information(3);level=$p.OutlineLevel}}
  }
  $entry=[pscustomobject]@{document=$item.File;pages=$count;render_dir=$out;headings=$headings;page_text=$pageTexts;status='readonly_render_complete'}
  $results+=$entry
  [pscustomobject]@{document=$item.File;pages=$count;render_dir=$out}|ConvertTo-Json -Compress
  $document.Close([ref]0);$document=$null
 }
 $json=$results|ConvertTo-Json -Depth 8
 $writer=[System.IO.StreamWriter]::new([System.IO.File]::Open($manifest,[System.IO.FileMode]::CreateNew),[System.Text.UTF8Encoding]::new($false))
 try{$writer.Write($json)}finally{$writer.Dispose()}
}finally{
 if($null -ne $document){$document.Close([ref]0)}
 if($null -ne $word){$word.Quit([ref]0)}
}
