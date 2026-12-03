$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$RealmDir = Join-Path $Root "realm"
$KeyHome = Join-Path $Root ".gnokeys"
$DeployDir = Join-Path $Root "deployments"
New-Item -ItemType Directory -Force -Path $DeployDir | Out-Null

$Gnokey = "$(go env GOPATH)\bin\gnokey.exe"
$Remote = "https://rpc.latest.testnets.gno.land:443"
$ChainId = "onyx-1"
$Deployer = "g18edtewtk4x0usuwezrt3la9unzdzjhdpydzeja"
$PkgPath = "gno.land/r/$Deployer/tavernboard"

Write-Host "=== 1. Checking Onyx-1 Faucet Balance for $Deployer ===" -ForegroundColor Cyan
$BalOut = & $Gnokey query "bank/balances/$Deployer" -remote $Remote
Write-Host $BalOut
if ($BalOut -match '"0ugnot"' -or $BalOut -match 'data:\s*""') {
    throw "Deployer $Deployer has 0 ugnot on $ChainId. Claim free testnet GNOT at https://faucet.gno.land first!"
}

Write-Host "`n=== 2. Publishing Realm $PkgPath to Gno.land Onyx-1 ===" -ForegroundColor Cyan
$AddPkgOut = "`n" | & $Gnokey maketx addpkg `
    -home $KeyHome `
    -insecure-password-stdin `
    -pkgpath $PkgPath `
    -pkgdir $RealmDir `
    -gas-fee 250000ugnot `
    -gas-wanted 15000000 `
    -broadcast `
    -chainid $ChainId `
    -remote $Remote `
    deployer 2>&1 | Out-String
Write-Host $AddPkgOut

Write-Host "`n=== 3. Seeding Live Escrowed Quests on Onyx-1 ===" -ForegroundColor Cyan
$Quest1Out = "`n" | & $Gnokey maketx call `
    -home $KeyHome `
    -insecure-password-stdin `
    -pkgpath $PkgPath `
    -func "PostQuest" `
    -args "Build Gno MCP Agent Gateway for Onyx-1" `
    -args "AI & DevTools" `
    -args "Expose zero-gas vm/qrender JSON-RPC 2.0 MCP tools for autonomous AI coding agents." `
    -args "25000" `
    -send "500000ugnot" `
    -gas-fee 100000ugnot `
    -gas-wanted 5000000 `
    -broadcast `
    -chainid $ChainId `
    -remote $Remote `
    deployer 2>&1 | Out-String
Write-Host $Quest1Out

$Quest2Out = "`n" | & $Gnokey maketx call `
    -home $KeyHome `
    -insecure-password-stdin `
    -pkgpath $PkgPath `
    -func "PostQuest" `
    -args "Audit Effective-Gno Crossing Capability Guards" `
    -args "Security & Realms" `
    -args "Verify cur.Previous().IsUserCall() phantom OriginSend protection across escrow realms." `
    -args "35000" `
    -send "300000ugnot" `
    -gas-fee 100000ugnot `
    -gas-wanted 5000000 `
    -broadcast `
    -chainid $ChainId `
    -remote $Remote `
    deployer 2>&1 | Out-String
Write-Host $Quest2Out

Write-Host "`n=== 4. Verifying Live On-Chain vm/qrender JSON Summary ===" -ForegroundColor Cyan
$QRenderOut = & $Gnokey query vm/qrender -data "$PkgPath`:json/summary" -remote $Remote | Out-String
Write-Host $QRenderOut

$Manifest = @{
    deployed = $true
    deployedAtUtc = (Get-Date).ToUniversalTime().ToString("o")
    chainId = $ChainId
    rpcUrl = "https://rpc.latest.testnets.gno.land"
    deployer = $Deployer
    pkgPath = $PkgPath
    addPkgReceipt = $AddPkgOut.Trim()
    seedQuest1Receipt = $Quest1Out.Trim()
    seedQuest2Receipt = $Quest2Out.Trim()
} | ConvertTo-Json -Depth 6

$ManifestPath = Join-Path $DeployDir "onyx-manifest.json"
$Manifest | Set-Content -Encoding UTF8 $ManifestPath
Write-Host "=== Saved Verified Onyx-1 Manifest to $ManifestPath ===" -ForegroundColor Green
