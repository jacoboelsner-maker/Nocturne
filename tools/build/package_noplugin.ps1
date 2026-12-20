# Packages Nocturne on a PC that has no Windows build tools (no Visual Studio, no Windows SDK).
#
# Why this exists: Nocturne has no C++ of its own, but the GeometryScripting plugin is switched on in
# Nocturne.uproject (tools\unreal\create_meshes.py uses it in the editor to make meshes). With it on,
# Unreal treats the project as a code project when packaging and asks for a compiler. The meshes it
# made are ordinary saved meshes, so the packaged game does not need the plugin.
#
# What it does: copies Nocturne.uproject aside, switches the named plugins off in the project file,
# runs tools\build\package.ps1, and ALWAYS puts the original project file back, also when packaging
# fails. The open editor is not affected: it read the project file when it started.
#
#   powershell -ExecutionPolicy Bypass -File tools\build\package_noplugin.ps1 -Configuration Shipping
param(
    [ValidateSet('Shipping', 'Development')][string]$Configuration = 'Shipping',
    [string]$Project = 'C:\Users\jacob\Documents\Unreal Projects\Nocturne\Nocturne.uproject',
    [string[]]$Off = @('GeometryScripting')
)
$ErrorActionPreference = 'Stop'
$backup = "$Project.before-packaging"
$utf8 = New-Object Text.UTF8Encoding $false
if (Test-Path $backup) { throw "A backup already exists at $backup. An earlier run did not finish: compare it with the project file, restore by hand, then delete it." }
Copy-Item $Project $backup
try {
    $text = [IO.File]::ReadAllText($Project)
    foreach ($name in $Off) {
        $pattern = '("Name":\s*"' + [regex]::Escape($name) + '",\s*"Enabled":\s*)true'
        if ($text -notmatch $pattern) { Write-Output "Plugin $name is not switched on in the project file; nothing to do for it." }
        $text = [regex]::Replace($text, $pattern, '${1}false')
    }
    [IO.File]::WriteAllText($Project, $text, $utf8)
    & powershell -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'package.ps1') -Configuration $Configuration
    $code = $LASTEXITCODE
}
finally {
    Copy-Item $backup $Project -Force
    Remove-Item $backup
    Write-Output 'Project file restored.'
}
exit $code
