#!/usr/bin/env python3
"""select-firmware.py FIRMWARE_DIR MODULES_DIR [--delete]

Which of linux-firmware's files RevT's kernel can use: firmware for the drivers it has,
not for hardware it has no driver for (Arm phone and laptop chips, server network cards,
switches). Kept:
  - every file a driver of the kernel declares (modinfo firmware=, modules and built-in),
    and its siblings with the same name stem (drivers try older versions too)
  - whole folders (WHOLE) and name prefixes (PREFIXES) of the drivers that load names
    they don't declare
  - the Wi-Fi regulatory database, and what kept symlinks point to
Prints a summary; with --delete removes everything else (and the empty folders)."""
import os, subprocess, sys

WHOLE = ["amdgpu", "radeon", "i915", "xe", "nvidia", "intel/iwlwifi", "ath9k_htc", "ath10k", "ath11k",
         "ath12k", "mediatek", "rtw88", "rtw89", "rtl_nic", "rtl_bt", "brcm", "cypress", "qca", "amd-ucode"]
PREFIXES = ["intel/ibt-"]           # undeclared files next to others: Intel Bluetooth
DROP_IN_WHOLE = ["nvidia/tegra"]   # Arm SoCs inside an otherwise needed folder


def stem(name):
    for i, c in enumerate(name):
        if c in "-_.":
            return name[:i]
    return name


def main():
    fw, mods = sys.argv[1], sys.argv[2]
    delete = "--delete" in sys.argv
    kos = [os.path.join(r, f) for r, _, fs in os.walk(mods) for f in fs if ".ko" in f]
    wanted = set()
    for i in range(0, len(kos), 200):
        out = subprocess.run(["modinfo", "-F", "firmware"] + kos[i:i + 200], capture_output=True, text=True).stdout
        wanted.update(l.strip() for l in out.splitlines() if l.strip())
    builtin = os.path.join(mods, "modules.builtin.modinfo")
    if os.path.exists(builtin):
        for entry in open(builtin, "rb").read().split(b"\0"):
            k, _, v = entry.decode(errors="replace").partition("=")
            if k.endswith(".firmware") and v:
                wanted.add(v)
    by_dir = {}   # folder -> name stems wanted there
    deep = set()  # two-level folders with a wanted file: kept whole
    for w in wanted:
        d, b = os.path.split(w)
        by_dir.setdefault(d, set()).add(stem(b))
        parts = d.split("/")
        if len(parts) >= 2:
            deep.add("/".join(parts[:2]))

    entries = []
    for r, ds, fs in os.walk(fw):
        for f in fs:
            p = os.path.relpath(os.path.join(r, f), fw)
            entries.append(p)
    keep = set()
    for p in entries:
        name = p[:-4] if p.endswith((".zst", ".xz")) else p
        name = name[:-3] if p.endswith(".xz") else name
        d, b = os.path.split(name)
        k = (name in wanted
             or name.startswith(("regulatory.db",))
             or (any(name == w or name.startswith(w + "/") for w in WHOLE)
                 and not any(name.startswith(x) for x in DROP_IN_WHOLE))
             or name.startswith(tuple(PREFIXES))
             or any(name.startswith(x + "/") for x in deep)
             or (d in by_dir and stem(b) in by_dir[d]))
        if k:
            keep.add(p)
    for p in list(keep):  # symlinks: keep what they point to
        full = os.path.join(fw, p)
        if os.path.islink(full):
            keep.add(os.path.relpath(os.path.realpath(full), os.path.realpath(fw)))
    size = lambda ps: sum(os.lstat(os.path.join(fw, p)).st_size for p in ps if os.path.lexists(os.path.join(fw, p)))
    drop = [p for p in entries if p not in keep]
    print(f"firmware: {len(wanted)} names declared by the kernel; keeping {len(keep)} files "
          f"({size(keep) >> 20} MiB), leaving out {len(drop)} ({size(drop) >> 20} MiB)")
    if delete:
        for p in drop:
            os.unlink(os.path.join(fw, p))
        for r, ds, fs in os.walk(fw, topdown=False):
            if r != fw and not os.listdir(r):
                os.rmdir(r)
        for r, ds, fs in os.walk(fw):  # symlinks left pointing nowhere
            for f in fs:
                full = os.path.join(r, f)
                if os.path.islink(full) and not os.path.exists(full):
                    os.unlink(full)
    else:
        top = {}
        for p in drop:
            t = p.split("/")[0] if "/" in p else "(top level)"
            top[t] = top.get(t, 0) + os.lstat(os.path.join(fw, p)).st_size
        print("left out:", ", ".join(f"{t} {s >> 20}M" for t, s in sorted(top.items(), key=lambda x: -x[1])[:20]))


if __name__ == "__main__":
    main()
