# RevT packages

One folder per package, each with a `PKGBUILD` (makepkg's build recipe; makepkg and pacman are build-machine tools, RevT systems use revpak). `ORDER` lists the build order: stage 5 follows LFS 13.1 chapter 8, and stage 6 adds RevT's own packages at the end: `grub`, `linux`, `revt-base`, then the everyday tools and `revpak`.

- Built inside the chroot by `bootstrap/chroot/buildpkg.sh`, as the unprivileged `builder` user, with the flags from `/etc/makepkg.conf` (generated from `config/revt.conf`).
- Sources are named by file and found in `SRCDEST`. They're downloaded and checksum-verified by `bootstrap/01-fetch.sh` (LFS md5sums plus RevT's pinned sha256 values), which is why `sha256sums` are `SKIP` for now.
- PKGBUILDs can check `$REVT_PROFILE` (`dev` or `release`) for expensive optimisations; see `gcc` and `python`.
- Opt out of LTO with `options=(!lto)` only when a package is known to break with it, and leave a comment saying why.
- Merged `/usr`: nothing may install into `/bin`, `/sbin` or `/lib`. `buildpkg.sh` refuses such packages, because installing them would replace the symlinks with real directories.

## Bootstrapping

The first packages are built by the temporary toolchain from stages 1–2, which can't do LTO. So:

1. In the `release` profile, packages built before `gcc` and `binutils` from this folder are installed get `!lto`, and their build marker says so.
2. Release builds then make a second pass over `ORDER`. Any package built without LTO is rebuilt once the final toolchain is in, so every package ends up built the same way. The `dev` profile has no LTO, so it skips both steps.
3. While the temporary compiler is in use, `x86_64-pc-linux-gnu-gcc` (and `g++`, `cc`, `c++`) are symlinks to it, for configure scripts that look for `$CHOST-gcc`. The `gcc` package replaces them.
4. `check()` functions are written but not run during bootstrap (`!check` in `makepkg.conf`). Run one with `makepkg --check` inside the chroot.
5. shadow is built without logind integration until systemd is packaged. Then it's rebuilt with it (there's a TODO in its PKGBUILD).
6. gawk is built before gcc, out of LFS order. The cross-compiled gawk from stage 2 turns unset array elements into `"0"` once they've been compared with `""`, which corrupts gcc's generated `options.cc`. The natively built package doesn't have the problem.

7. fakeroot is built right after gcc, out of order. The stage 4 fakeroot was built before `acl` existed, so it has no wrappers for libacl. The final coreutils sets file modes through libacl (`acl_set_fd`), which that fakeroot can't see, so every package built after coreutils came out with files owned by `builder` and some with mode 0600. The packaged fakeroot wraps libacl. `buildpkg.sh` now refuses any package containing files owned by `builder`.

## Stage 6 packages

- `grub`: GRUB 2.14 for BIOS boot (UEFI boots through systemd-boot, from the `systemd` package). GNU ld 2.47 accepts `--image-base`, which GRUB's configure then prefers over `-Ttext`, but ld treats it as `-Ttext-segment`, and the 32-bit kernel ends up at 0x9074. The PKGBUILD gives configure the answer `no`.
- `linux`: mainline 7.4-rc5. Its config is `x86_64_defconfig` + `kvm_guest.config` + `linux/revt.config`, and `prepare()` stops the build if any RevT option didn't survive `olddefconfig`. The image goes to `/usr/lib/modules/<version>/vmlinuz`, next to its modules, as on Arch. `vm/build-kernel.sh` uses the same `revt.config`. The config targets VMs: every disk controller a root can be on is built in (there's no initramfs), and network, graphics and guest drivers for VirtualBox, VMware, Hyper-V, QEMU, Parallels and Xen are modules that udev loads. `/dev/fb0` (`FB_DEVICE`) is on for console programs such as DOOM.
- `revt-base`: the defaults that make the packages into RevT: first-boot setup (`revt-firstboot.service`: your account and the root password), DHCP on wired cards (systemd-networkd), DNS through systemd-resolved, zram swap with zstd (`revt-zram.service`, half of RAM up to 8 GiB) with matching sysctls, `/etc/profile`, `/etc/inputrc`, the welcome message, `revt-mirrorlist` (update mirrors, tried before the repo on the disk) and the revpak hook that puts a new kernel on the EFI partition (`esp-kernel`; a pacman copy stays for systems updating from 0.2). `80-revt.preset` decides which services are on.
- `revpak`: RevT's package manager 0.2, its own engine (`engine/`, C): `search`, `install` (packages, groups, `.pkg.tar.zst` files), `remove`, `update`, `undo`/`history`, `list` (what you installed, and your groups; `--all`), `info`, `files`, `owner`, `drivers`, `clean`. Signed index, parallel downloads, config files kept (`.revnew`), hooks in `/usr/share/revpak/hooks`. It `replaces` pacman: RevT 0.2 installs it with its own `revpak update`, and its first run takes over pacman's database. Its `profile.d` scripts add tab completion and the "not installed, revpak install X" hint (`revpak --hint`). Providers, channels and `.apk` say they're coming.
- `nano`, `htop`, `doom`: in the repo, not preinstalled on images. `doom` is id Software's engine in the fbDOOM port, patched (`revt-fbdoom.patch`) to give the console back on any exit, keep fbcon from drawing over the game, and use the driver's line length. It includes the shareware `doom1.wad` (v1.9).
