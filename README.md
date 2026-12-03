# RevT packages

The package repository of **RevT**, a Linux distribution built from source: mainline Linux, glibc, systemd and RevT's own package manager, revpak.

RevT systems download their software and updates from here. You don't need to download anything by hand: on RevT, run

```
revpak update          # update the whole system
revpak install doom    # install something
```

## What's here

| Where | What |
|---|---|
| [Release `x86_64`](../../releases/tag/x86_64) | The packages and revpak's index of them (`revt.index.zst`, signed with Ed25519: revpak checks the signature and every package's SHA-256). `revt.db` is the index RevT 0.2 reads, to update to the current revpak |
| [Release `sources`](../../releases/tag/sources) | The exact upstream source archives the packages are built from |
| [`recipes/`](recipes) | How each package is built: build scripts, patches and configuration |

Packages are built for x86-64-v3 (Intel Haswell / AMD Zen and newer).

## Licenses

Every package keeps its upstream license; `revpak info NAME` shows it. The sources and recipes above are the complete corresponding source for the packages built from them, including the GPL ones.

RevT's own packages (revpak, revt-base, revt-splash, filesystem) aren't built from upstream sources and aren't in `recipes/`. `revt-drivers` is RevT's driver pack: linux-firmware (for the drivers RevT's kernel has), Intel and AMD CPU microcode and the Wi-Fi regulatory database.
