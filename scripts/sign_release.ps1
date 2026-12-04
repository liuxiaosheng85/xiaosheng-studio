# 代码签名脚本：用 Windows SDK 的 signtool 给发布物签名并验证。
# 用法见 installer/SIGNING.md
param(
    [Parameter(Mandatory = $true)][string]$Target,
    [string]$PfxPath,
    [string]$PfxPassword,
    [string]$Thumbprint,
    [string]$TimestampUrl = "http://timestamp.digicert.com"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $Target)) {
    throw "找不到要签名的文件：$Target"
}

$signtool = Get-Command signtool.exe -ErrorAction SilentlyContinue
if (-not $signtool) {
    $roots = @(
        "${env:ProgramFiles(x86)}\Windows Kits\10\bin",
        "$env:ProgramFiles\Windows Kits\10\bin"
    ) | Where-Object { $_ -and (Test-Path $_) }

    $candidate = Get-ChildItem -Path $roots -Filter signtool.exe -Recurse -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -match '\\x64\\' } |
        Sort-Object FullName -Descending |
        Select-Object -First 1

    if (-not $candidate) {
        throw "未找到 signtool.exe，请安装 Windows SDK（Signing Tools）。"
    }
    $signtool = $candidate.FullName
} else {
    $signtool = $signtool.Source
}

$args = @("sign", "/fd", "SHA256", "/tr", $TimestampUrl, "/td", "SHA256")

if ($Thumbprint) {
    $args += @("/sha1", $Thumbprint)
} elseif ($PfxPath) {
    if (-not (Test-Path $PfxPath)) { throw "找不到证书文件：$PfxPath" }
    $args += @("/f", $PfxPath)
    if ($PfxPassword) { $args += @("/p", $PfxPassword) }
} else {
    throw "请提供 -Thumbprint 或 -PfxPath（可加 -PfxPassword）。"
}

$args += $Target

Write-Host "签名：$Target"
& $signtool @args
if ($LASTEXITCODE -ne 0) { throw "签名失败，退出码 $LASTEXITCODE" }

Write-Host "验证签名..."
& $signtool verify /pa /v $Target
if ($LASTEXITCODE -ne 0) { throw "签名验证失败，退出码 $LASTEXITCODE" }

$hash = (Get-FileHash $Target -Algorithm SHA256).Hash
Write-Host "SHA-256：$hash"
Write-Host "完成。请把哈希更新到网站与 Release 说明。"
