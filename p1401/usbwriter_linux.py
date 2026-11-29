"""Linux USB stick listing, safety checks, partitioning, formatting, and writing for 1401."""
import json
import os
import shutil
import subprocess
import tempfile

GiB = 1 << 30
MIN_DISK = 2 * GiB
MAX_DISK = 256 * GiB
PART_CAP = 16 * GiB
LABEL = "1401"

# GPT partition type UUIDs that belong to an installed OS (APFS, HFS+, Windows Recovery).
OS_PART_TYPES = {
    "7c3457ef-0000-11aa-aa11-00306543ecac",
    "48465300-0000-11aa-aa11-00306543ecac",
    "de94bba4-06d1-4d40-a16a-bfd50179d6ac",
}
SYSTEM_MOUNTS = {"/", "/boot", "/boot/efi", "/home", "/var", "/usr", "/etc", "[SWAP]"}


class UsbError(RuntimeError):
    pass


def _lsblk():
    proc = subprocess.run(
        [
            "lsblk", "-J", "-b", "-o",
            "NAME,PATH,MODEL,SERIAL,SIZE,TRAN,RO,RM,TYPE,FSTYPE,PARTTYPE,MOUNTPOINTS",
        ],
        capture_output=True, text=True, timeout=15,
    )
    if proc.returncode != 0:
        raise UsbError(f"lsblk failed: {(proc.stderr or proc.stdout).strip()}")
    return json.loads(proc.stdout or "{}").get("blockdevices") or []


def _walk_children(node):
    for child in node.get("children") or []:
        yield child
        yield from _walk_children(child)


def _disk_mounts(dev):
    mounts = []
    for node in [dev, *_walk_children(dev)]:
        mps = node.get("mountpoints") or ([node["mountpoint"]] if node.get("mountpoint") else [])
        for mp in mps:
            if mp:
                mounts.append((node.get("path") or node.get("name"), mp))
    return mounts


def _check_disk_safe(dev, allow_large=False):
    """Return (ok, reason) for whether dev is safe to erase as a 1401 USB stick."""
    if dev.get("type") != "disk":
        return False, "not a disk"
    if (dev.get("tran") or "").lower() != "usb":
        return False, "not a USB drive"
    if dev.get("ro") in (True, 1, "1"):
        return False, "disk is read-only"
    size = int(dev.get("size") or 0)
    if size < MIN_DISK:
        return False, f"too small ({size / GiB:.1f} GiB; need at least 2 GiB)"
    if size > MAX_DISK and not allow_large:
        return False, f"too large ({size / GiB:.0f} GiB > 256 GiB; likely a backup drive)"
    for _, mp in _disk_mounts(dev):
        if mp in SYSTEM_MOUNTS:
            return False, f"contains system mount {mp}"
    for child in _walk_children(dev):
        pt = (child.get("parttype") or "").strip().lower()
        if pt in OS_PART_TYPES:
            return False, f"contains OS partition ({pt})"
    return True, ""


def list_usb_disks(allow_large=False):
    """Return list of dicts describing USB disks and whether each is safe to erase."""
    out = []
    for dev in _lsblk():
        if dev.get("type") != "disk" or (dev.get("tran") or "").lower() != "usb":
            continue
        ok, reason = _check_disk_safe(dev, allow_large=allow_large)
        size = int(dev.get("size") or 0)
        out.append({
            "path": dev.get("path") or f"/dev/{dev.get('name')}",
            "name": dev.get("name") or "",
            "model": (dev.get("model") or "USB Drive").strip(),
            "serial": (dev.get("serial") or "").strip(),
            "size": size,
            "size_gib": round(size / GiB, 2),
            "safe": ok,
            "reason": reason,
        })
    return out


def _find_disk(device_path):
    for dev in _lsblk():
        path = dev.get("path") or f"/dev/{dev.get('name')}"
        if path == device_path:
            return dev
    return None


def _partition_path(device_path):
    base = os.path.basename(device_path)
    if base and base[-1].isdigit():
        return f"{device_path}p1"
    return f"{device_path}1"


def _run_privileged(script, log=print):
    if os.geteuid() == 0:
        proc = subprocess.run(["sh", "-c", script], capture_output=True, text=True, timeout=300)
    else:
        use_pkexec = (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")) and shutil.which("pkexec")
        cmd = ["pkexec", "sh", "-c", script] if use_pkexec else ["sudo", "sh", "-c", script]
        log(f"Requesting administrator privileges via {cmd[0]}...")
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout or "").strip()
        raise UsbError(f"Disk operation failed (exit {proc.returncode}): {msg}")


def _darwin_major(macos_version):
    if not macos_version:
        return 24
    try:
        major = int(str(macos_version).strip().split(".")[0])
    except ValueError:
        return 24
    if 18 <= major <= 25:
        return major
    if major >= 26:
        return major - 1
    if major >= 11:
        return major + 9
    return 24


def write_stick(device_path, efi_dir, recovery_dir=None, macos_version="", allow_large=False,
                expected_serial=None, expected_size=None, log=print, progress=None):
    """Erase device_path, create GPT + FAT32 partition (up to 16 GiB), and copy EFI + recovery."""
    if not os.path.isdir(os.path.join(efi_dir, "EFI")):
        raise UsbError(f"Invalid EFI directory (missing EFI/ subfolder): {efi_dir}")

    dev = _find_disk(device_path)
    if not dev:
        raise UsbError(f"Disk {device_path} is no longer connected.")
    ok, reason = _check_disk_safe(dev, allow_large=allow_large)
    if not ok:
        raise UsbError(f"Refusing to erase {device_path}: {reason}")

    serial = (dev.get("serial") or "").strip()
    size = int(dev.get("size") or 0)
    if expected_serial is not None and serial != expected_serial:
        raise UsbError(f"Disk serial changed ({serial!r} != {expected_serial!r}); aborting.")
    if expected_size is not None and size != expected_size:
        raise UsbError(f"Disk size changed ({size} != {expected_size}); aborting.")

    # Prepare staging directory as current user (downloads macOS recovery if needed, before erasing disk)
    with tempfile.TemporaryDirectory(prefix="1401-stage-") as stage:
        log("Copying built EFI to staging area...")
        shutil.copytree(os.path.join(efi_dir, "EFI"), os.path.join(stage, "EFI"))

        if recovery_dir and os.path.isdir(recovery_dir):
            rec_dst = os.path.join(stage, "com.apple.recovery.boot")
            os.makedirs(rec_dst, exist_ok=True)
            log(f"Copying recovery files from {recovery_dir}...")
            for fn in os.listdir(recovery_dir):
                src = os.path.join(recovery_dir, fn)
                if os.path.isfile(src):
                    shutil.copy2(src, os.path.join(rec_dst, fn))
        else:
            from . import apple  # noqa: PLC0415
            darwin = _darwin_major(macos_version)
            log(f"Contacting Apple recovery server (Darwin {darwin}, macOS {macos_version or '15'})...")
            info = apple.image_info(darwin)
            apple.preflight(info)
            log("Downloading and verifying macOS recovery image (BaseSystem.dmg)...")
            apple.download(info, stage, progress=progress)

        from . import usbwriter  # noqa: PLC0415
        if usbwriter.needs_nullmoth(efi_dir):
            from . import legacy, nullmoth  # noqa: PLC0415
            cache = os.path.join(efi_dir, ".cache")
            os.makedirs(cache, exist_ok=True)
            older = legacy.read_marker(efi_dir)
            log("Staging NullMoth NVIDIA driver package...")
            if older:
                legacy.stage(stage, cache, older, fetch=usbwriter._fetch)
            else:
                nullmoth.stage(stage, cache, fetch=usbwriter._fetch)
            nullmoth.stage_firmware(stage, cache, fetch=usbwriter._fetch)
            try:
                log("Fetching 1401 Mac companion app (1401.app)...")
                rel = nullmoth.latest_release()
                if rel.get("mac"):
                    nullmoth.update([cache, os.path.join(stage, "NullMoth")], {"mac": rel["mac"], "sigs": rel.get("sigs")}, fetch=usbwriter._fetch)
            except Exception as exc:  # noqa: BLE001 - non-fatal if GitHub API is unreachable; README.txt explains manual install
                log(f"Warning: could not fetch 1401 Mac app ({exc}); driver tarball is still on the stick.")
        usbwriter.copy_finish_setup(stage)

        part = _partition_path(device_path)
        end_spec = "16384MiB" if size > PART_CAP else "100%"
        mounts_to_umount = [p for p, _ in _disk_mounts(dev)]
        umount_cmds = " ".join(f'umount -f "{p}" 2>/dev/null || true;' for p in mounts_to_umount)

        log(f"Partitioning and formatting {device_path} (FAT32, label {LABEL})...")
        mnt = tempfile.mkdtemp(prefix="1401-usb-")
        copy_nullmoth = f'if [ -d "{stage}/NullMoth" ]; then cp -r "{stage}/NullMoth" "{mnt}/"; fi; '
        script = (
            "set -e; "
            f"{umount_cmds} "
            f'wipefs -a "{device_path}" 2>/dev/null || true; '
            f'parted -s "{device_path}" mklabel gpt mkpart "{LABEL}" fat32 1MiB {end_spec} set 1 msftdata on; '
            f'partprobe "{device_path}" 2>/dev/null || true; '
            'sleep 1; '
            f'mkfs.vfat -F 32 -n "{LABEL}" "{part}"; '
            f'mount "{part}" "{mnt}"; '
            f'cp -r "{stage}/EFI" "{mnt}/"; '
            f'cp -r "{stage}/com.apple.recovery.boot" "{mnt}/"; '
            f"{copy_nullmoth}"
            'sync; '
            f'umount "{mnt}"; '
            f'rmdir "{mnt}"'
        )
        try:
            _run_privileged(script, log=log)
        finally:
            if os.path.isdir(mnt):
                subprocess.run(["umount", mnt], capture_output=True)
                try:
                    os.rmdir(mnt)
                except OSError:
                    pass
    log(f"Done! {device_path} is ready to boot.")
