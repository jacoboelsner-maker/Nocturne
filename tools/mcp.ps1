# Minimal client for the editor's unreal-mcp server (http://127.0.0.1:8000/mcp).
# Usage:
#   . .\tools\mcp.ps1
#   Invoke-UnrealTool -Toolset 'EditorToolset.LevelToolset' -Tool 'GetCurrentLevel' -Arguments @{}
#   Invoke-UnrealMeta -Name 'describe_toolsets' -Arguments @{ toolsets = @('EditorToolset.ActorToolset') }
#   Invoke-UnrealPython -Code 'import unreal; print(unreal.SystemLibrary.get_engine_version())'
$script:McpUrl = 'http://127.0.0.1:8000/mcp'
$script:McpSession = $null

function Connect-UnrealMcp {
    $h = @{ Accept = 'application/json, text/event-stream' }
    $body = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"nocturne-tools","version":"1"}}}'
    $r = Invoke-WebRequest -UseBasicParsing -Uri $script:McpUrl -Method Post -ContentType 'application/json' -Headers $h -Body $body -TimeoutSec 30
    $info = ($r.Content | ConvertFrom-Json).result._meta.'com.epicgames.unrealengine/instance'
    if ($info.projectName -ne 'Nocturne') { throw "unreal-mcp is serving project '$($info.projectName)', not Nocturne" }
    $script:McpSession = $r.Headers['Mcp-Session-Id']
    $h['Mcp-Session-Id'] = $script:McpSession
    Invoke-WebRequest -UseBasicParsing -Uri $script:McpUrl -Method Post -ContentType 'application/json' -Headers $h -Body '{"jsonrpc":"2.0","method":"notifications/initialized"}' | Out-Null
}

function Invoke-UnrealMeta([string]$Name, [hashtable]$Arguments = @{}, [int]$TimeoutSec = 300) {
    if (-not $script:McpSession) { Connect-UnrealMcp }
    $h = @{ Accept = 'application/json, text/event-stream'; 'Mcp-Session-Id' = $script:McpSession }
    $payload = @{ jsonrpc = '2.0'; id = [int](Get-Random -Maximum 100000); method = 'tools/call'; params = @{ name = $Name; arguments = $Arguments } } | ConvertTo-Json -Depth 30 -Compress
    $bytes = [Text.Encoding]::UTF8.GetBytes($payload)
    $r = Invoke-WebRequest -UseBasicParsing -Uri $script:McpUrl -Method Post -ContentType 'application/json; charset=utf-8' -Headers $h -Body $bytes -TimeoutSec $TimeoutSec
    $text = [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
    $j = $text | ConvertFrom-Json
    if ($j.error) { return "ERROR: $($j.error.message)" }
    $out = ($j.result.content | ForEach-Object { $_.text }) -join "`n"
    if ($j.result.isError) { return "TOOL ERROR: $out" }
    return $out
}

function Invoke-UnrealTool([string]$Toolset, [string]$Tool, [hashtable]$Arguments = @{}, [int]$TimeoutSec = 300) {
    Invoke-UnrealMeta -Name 'call_tool' -Arguments @{ toolset_name = $Toolset; tool_name = $Tool; arguments = $Arguments } -TimeoutSec $TimeoutSec
}

function Invoke-UnrealPython([string]$Code, [int]$TimeoutSec = 600) {
    Invoke-UnrealTool -Toolset 'editor_toolset.toolsets.python_scripting.PythonScriptingTools' -Tool 'execute_python' -Arguments @{ script = @{ content = $Code; language = 'Python' } } -TimeoutSec $TimeoutSec
}
