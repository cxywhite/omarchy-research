param([Parameter(Mandatory=$true)][string]$InputPath,[Parameter(Mandatory=$true)][string]$Label)
$ErrorActionPreference='Stop'
$root='/workspace\deliverables\2026-12-03\tmp\system-agent-workflows'
$allowed=[System.IO.Path]::GetFullPath((Join-Path $root 'drafts'))+'\'
$resolved=[System.IO.Path]::GetFullPath($InputPath)
if(-not $resolved.StartsWith($allowed,[System.StringComparison]::OrdinalIgnoreCase)){throw 'Input outside candidate directory'}
if($Label -notmatch '^[a-z0-9-]+$'){throw 'Invalid output label'}
$out=Join-Path $root ('figures\'+$Label)
$manifest=Join-Path $root ('validation\'+$Label+'-render.json')
if(-not(Test-Path -LiteralPath $resolved)){throw 'Missing candidate'}
if(Test-Path -LiteralPath $out){throw 'Render output already exists'}
if(Test-Path -LiteralPath $manifest){throw 'Render manifest already exists'}
if(@(Get-Process WINWORD -ErrorAction SilentlyContinue).Count -ne 0){throw 'Existing Word instance preserved'}
$before=(Get-FileHash -LiteralPath $resolved -Algorithm SHA256).Hash
Add-Type -AssemblyName System.Drawing
$word=$null;$document=$null
try{
 $word=New-Object -ComObject Word.Application
 if($word.Documents.Count -ne 0){$word=$null;throw 'Occupied Word instance preserved'}
 $word.Visible=$false;$word.DisplayAlerts=0;$word.AutomationSecurity=3
 $document=$word.Documents.Open($resolved,$false,$true,$false)
 $document.ActiveWindow.View.Type=3
 $document.Fields.Update()|Out-Null
 $document.Repaginate()
 $pages=$document.ActiveWindow.Panes.Item(1).Pages;$count=$pages.Count
 if($count -lt 1 -or $count -gt 30){throw "Unexpected page count $count"}
 [System.IO.Directory]::CreateDirectory($out)|Out-Null
 $width=[int][Math]::Round($document.PageSetup.PageWidth/72*150)
 $height=[int][Math]::Round($document.PageSetup.PageHeight/72*150)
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
 }
 $pdf=Join-Path $out 'internal-review.pdf'
 $document.ExportAsFixedFormat($pdf,17)
 $document.Close([ref]0);$document=$null
 if((Get-FileHash -LiteralPath $resolved -Algorithm SHA256).Hash -ne $before){throw 'Candidate changed during render'}
 $result=[pscustomobject]@{document=$resolved;sha256=$before;pages=$count;width=$width;height=$height;render_dir=$out;pdf=$pdf;status='readonly_render_complete'}
 $writer=[System.IO.StreamWriter]::new([System.IO.File]::Open($manifest,[System.IO.FileMode]::CreateNew),[System.Text.UTF8Encoding]::new($false))
 try{$writer.Write(($result|ConvertTo-Json -Depth 5))}finally{$writer.Dispose()}
 $result|ConvertTo-Json -Compress
}finally{
 if($null -ne $document){$document.Close([ref]0)}
 if($null -ne $word){$word.Quit([ref]0)}
}
