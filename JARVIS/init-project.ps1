<#
init-project.ps1
Bootstrap script for Jarvis project on Windows PowerShell.
Creates required folders, default data files, and placeholder graphics so the GUI can start.
Run from the project root (e.g., e:\JARVIS\JARVIS) with an elevated execution policy if needed:
  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass; .\init-project.ps1
#>

$root = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $root

Write-Host "Bootstrapping project in: $root"

# Create directories
$dirs = @("Data", "Frontend\Files", "Frontend\Graphics")
foreach ($d in $dirs) {
    if (-Not (Test-Path $d)) {
        New-Item -ItemType Directory -Path $d | Out-Null
        Write-Host "Created: $d"
    } else {
        Write-Host "Exists: $d"
    }
}

# Create Data/ChatLog.json if missing
$chatLog = "Data\ChatLog.json"
if (-Not (Test-Path $chatLog)) {
    "[]" | Out-File -FilePath $chatLog -Encoding UTF8
    Write-Host "Created: $chatLog"
} else {
    Write-Host "Exists: $chatLog"
}

# Create Frontend/Files default files
$filesPath = "Frontend\Files"
$files = @{
    "Responses.data" = "";
    "Database.data" = "";
    "Status.data" = "Available...";
    "Mic.data" = "False";
    "ImageGeneration.data" = "";
    "Temp.db" = "";
}

foreach ($name in $files.Keys) {
    $full = Join-Path $filesPath $name
    if (-Not (Test-Path $full)) {
        $files[$name] | Out-File -FilePath $full -Encoding UTF8
        Write-Host "Created: $full"
    } else {
        Write-Host "Exists: $full"
    }
}

# Create small placeholder PNGs in Frontend/Graphics if missing
# 1x1 transparent PNG base64
$pngBase64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII="
$graphics = @("Jarvis.gif","Mic_on.png","Mic_off.png","Home.png","Chats.png","Minimize2.png","Maximize.png","Minimize.png","Close.png")
foreach ($g in $graphics) {
    $path = Join-Path "Frontend\Graphics" $g
    if (-Not (Test-Path $path)) {
        if ($g.ToLower().EndsWith('.gif')) {
            # For gif placeholder, just write the PNG bytes but with .gif extension (QPixmap will still read it).
            [System.IO.File]::WriteAllBytes($path, [System.Convert]::FromBase64String($pngBase64))
        } else {
            [System.IO.File]::WriteAllBytes($path, [System.Convert]::FromBase64String($pngBase64))
        }
        Write-Host "Created placeholder: $path"
    } else {
        Write-Host "Exists: $path"
    }
}

Write-Host "Bootstrap complete.\nNext steps:
 - Copy .env.example to .env and fill in your API keys.
 - Create a Python virtual environment, activate it, then run: pip install -r Requirements.txt
 - Run: python main.py
"
