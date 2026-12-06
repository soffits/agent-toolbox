# Identifying the machine and weighing distro popularity

## Identifying the model

- Over SSH to a Windows machine (`remote-machine-access`) read it yourself; otherwise ask the user to run these in PowerShell (`wmic` is gone from current Windows 11): `Get-CimInstance Win32_BaseBoard | Select Manufacturer,Product,Version` and `Get-CimInstance Win32_ComputerSystemProduct | Select Name`. Task Manager > Performance shows CPU and GPU.
- Some ODM brands fill those fields with a short code. Match the exact CPU and GPU against the brand's store listings and call it a likely match, not a fact. Once Linux runs, `/sys/class/dmi/id/product_sku` often holds the retail model code and confirms it.

## Popularity from real data

- Steam Hardware Survey, Linux-only view (`store.steampowered.com/hwsurvey/...?platform=linux`). The distro table is collapsed: open the page in the browser and click the "Linux Version" row before reading `innerText`. SteamOS's share is mostly Steam Deck owners.
- DistroWatch `dwres.php?resource=popularity`: page hits measure interest, not installs; say so.
- "Best distro" articles copy each other: use them only for the trade-offs between immutable, rolling and fixed-release designs.
