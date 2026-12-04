# 代码签名与 SmartScreen 说明

当前发布物（`FilePilot-Setup-*.exe` 与 `FilePilot.exe`）**没有代码签名**，Windows 首次运行会显示 SmartScreen 提示。要消除提示，需要一张受信任的代码签名证书，并在每次构建后签名。

## 需要什么

| 方案 | 适用 | 说明 |
| --- | --- | --- |
| OV 代码签名证书 | 个人 / 小团队 | 需企业或个人实名验证；SmartScreen 信誉需要时间积累 |
| EV 代码签名证书 | 希望立即获得较高信任 | 验证更严格，通常配硬件令牌 |
| Azure Trusted Signing | 不想管理硬件令牌 | 微软云签名服务，需完成组织验证 |

证书和私钥**不要**提交到仓库，也不要写进安装包。

## 签名顺序

1. `python -m PyInstaller --noconfirm --clean FilePilot.spec`
2. 签名 `dist\FilePilot\FilePilot.exe`
3. 用 NSIS 生成安装包：`makensis installer\FilePilot.nsi`
4. 签名 `installer\output\FilePilot-Setup-<版本>.exe`
5. 验证两个文件的签名，再计算并公布 SHA-256

先签名主程序、再打包、最后签名安装包，可以保证解包后的主程序也带签名。

## 使用脚本

```powershell
# PFX 文件
.\scripts\sign_release.ps1 -Target .\dist\FilePilot\FilePilot.exe `
  -PfxPath D:\certs\codesign.pfx

# 或使用证书指纹（证书已装入当前用户证书库）
.\scripts\sign_release.ps1 -Target .\dist\FilePilot\FilePilot.exe `
  -Thumbprint 0123456789ABCDEF0123456789ABCDEF01234567
```

脚本会调用 Windows SDK 的 `signtool.exe`，使用 SHA-256 + RFC3161 时间戳，并在最后执行 `/pa` 验证。

## 验证

```powershell
Get-AuthenticodeSignature .\dist\FilePilot\FilePilot.exe | Format-List Status,SignerCertificate
```

`Status` 应为 `Valid`。再把两个文件的 SHA-256 更新到网站下载区与 Release 说明中。

## 注意

- 时间戳很重要：证书过期后，带可信时间戳的旧签名仍然有效。
- SmartScreen 信誉与证书、下载量、时间有关；OV 证书刚签完仍可能提示，EV 通常更快建立信任。
- 签名后再修改文件会导致签名失效，必须重新签名。
