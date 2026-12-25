# Updates: from a source branch to installed Macs

The cross-distribution overview, threat model and key procedures are in
[aurora-distributions/docs/updates.md](https://github.com/aurora-silicon/aurora-distributions/blob/main/docs/updates.md).
This page is the Fedora runbook; [RELEASING.md](../RELEASING.md) covers images, payloads and hardware
qualification.

## Installed systems

`images/configure.py` writes `/etc/yum.repos.d/aurora.repo` from `aurora-repos`'s own file, with
`baseurl=https://aurorasilicon.org/fedora-aurora/$releasever/<channel>/aarch64`, `gpgcheck=1`,
`gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-aurora` and `skip_if_unavailable=False`. `<channel>` comes
from the `images.yml` input; the default, `testing`, is today's URL. The `aurora-repos` package owns the
same repo file (testing channel, `%config(noreplace)`) and the key, and ships the dnf5 vendor change
policies in `/usr/share/dnf5/vendors.d/aurora*.conf`. `aurora-release` and `aurora-platform-core` require
it, so a Fedora Asahi Remix system that takes Aurora's platform packages gets the repository and the
policies together. An image built for another channel keeps its own baseurl in the config file.

The feed is built to publish signed Testing and Edge repositories for Fedora 44 and 45, and Stable for
Fedora 45. Today only Testing is served: `https://aurorasilicon.org/fedora-aurora/44/testing/aarch64` and
`https://aurorasilicon.org/fedora-aurora/45/testing/aarch64`. The Edge endpoints (`…/44/edge/aarch64`, `…/45/edge/aarch64`)
appear once the first Edge train is adopted.
dnf resolves `$releasever` for the release it is installing, so
`dnf system-upgrade download --releasever=45` selects that endpoint on the Testing channel.
This feed's availability does not by itself qualify an installed-system release upgrade.
For an unpublished release or channel, dnf stops with
`Failed to download metadata ... for repository "aurora"` rather than skipping Aurora's packages.
Skipping the repository with `--disablerepo=aurora`, especially with `--allowerasing`, can remove
`aurora-release` and replace Aurora's packages with Fedora's where it can. A refresh also fails when
the site cannot be reached, as with Fedora's own repositories. A new Fedora release needs
`<release>/<channel>/aarch64` published and an `aurora-release` for it.

Packages and the repository metadata are both signature-checked: `gpgcheck=1` in the repo file, and
`repo_gpgcheck=1` with `auto_import_local_keys=1` in a dnf5 repository override,
`/usr/share/dnf5/repos.override.d/50-aurora.repo`, so the metadata check also applies to a repo file
that was changed locally. The feed signs `repomd.xml` with the package key (`repomd.xml.asc`).
`auto_import_local_keys` (libdnf5 5.4.7 and later, which `aurora-repos` requires) trusts that key from
`/etc/pki/rpm-gpg` without a prompt; without it, a refresh that nobody answers (the `dnf5-makecache`
timer, `dnf` without a terminal, `dnf5 offline-upgrade`) would skip the repository and every Aurora
update in it. The image imports the key into its rpm database (`config.sh` checks it), so the
first Aurora install does not ask either, and the image build checks every Aurora package against it
(`package_gpgcheck` in the KIWI repository). The build checks Fedora's packages the same way, against
the KIWI description's Fedora key (`distribution-gpg-keys`, the same key as `fedora-gpg-keys`), and
`configure.py` refuses an upstream repository that has no key.

The aurora repository has `priority=1`, so dnf keeps Aurora's forks even when Fedora's `updates` carries a
newer build of the same package. Not every libdnf5 user applies the priority: GNOME Software lists upgrades
through dnf5daemon (`Rpm.list` with `scope=upgrades`, the same query as `dnf repoquery --upgrades`) without
it, offered Fedora's builds over the forks and then applied nothing on Restart & Update (#994). `aurora-repos`
therefore also ships `/usr/share/dnf5/repos.override.d/60-aurora-forks.repo`, which adds the forks' package
names to `excludepkgs` of the `fedora` and `updates*` repositories (appended to any excludes set locally).
dnf, dnf5daemon, PackageKit and offline updates then see only Aurora's build. The list holds the names
Aurora ships for every release that Fedora also ships; `scripts/check-fork-excludes names <rpms or repo>`
prints them for one release and `scripts/check-fork-excludes write` regenerates the file from both. The publish
workflows run `check-fork-excludes check`, which refuses a set that lacks a listed package (Fedora's
build is hidden, so it would have none) and warns about forks the list does not cover yet. It also warns
about every fork that is older than Fedora's build: users no longer see that Fedora update, a security fix
included, until the fork is rebased. A change that adds or drops a fork changes the list in the same PR. To take Fedora's build anyway:
`dnf --setopt=disable_excludes='fedora,updates*' ...`.

Fedora Asahi Remix sets `allow_vendor_change=False`. Images built before `aurora-release` 44-7 have no
policies, so their first `dnf upgrade` brings the policies (`aurora-release` and `aurora-repos` carry no
vendor and upgrade without a vendor change) and the second one makes the vendor switches. Later images
switch in one go.

A kernel update runs `kernel-install`: dracut builds the initramfs (with `aurora-vendor-firmware` and
`98aurora-peripherals`, which read this Mac's firmware from the ESP at boot), and grubby adds the boot
entry. The `15-update-aura.install` plugin runs `update-aura` with the kernel version
being added or removed. It prepares the versioned DTB directory and changes `/boot/dtb` only after
validating the shared Stage 2 update. aura and U-Boot updates use the same updater through RPM file
triggers on `/usr/lib/aurora-boot` and `/etc/aura.conf` (plus legacy `/usr/lib64/m1n1`,
`/usr/share/uboot/apple_m1`, and `/etc/m1n1.conf`). This boot input trigger returns the
updater's exit status. A failed trigger can leave new RPMs installed while the live
image stays unchanged. Resolve the reason shown by the updater before rebooting.
A pending trial still needs a successful boot and commit. An image build with no
device tree or target can install its boot inputs before its first kernel.

Before installing boot inputs on a Mac, run `sudo update-aura --check` with
an updater that supports it. This checks the current inputs and, on trial-capable
systems, the mounted ESP for a conflicting trial. It does not arm a trial or
reserve the slot. If another tool owns the marker, leave it in place and have
that tool's owner finish the trial first. The RPM trigger checks again during
apply. The check cannot predict whether new packages will compose or boot.

## Device trees and the next boot

Device trees describe the Mac's hardware. They ship with the kernel, but the bootloader needs them
inside the ESP Stage 2 image to apply the firmware fixups before Linux starts. A kernel update therefore
also prepares a Stage 2 image containing the new device trees.

With aura Stage 1 version 1.0.0b4 or later, the updater leaves the working image in place. It writes
`<target>.next` beside it, reads it back, checks the DTB headers and this Mac's root compatible, and
checks that its display aliases are still present. It then writes the ESP root file `aura-try` with
exactly `armed\n<ESP-relative .next path>\n`. The marker is written through `aura-try.tmp`, synced and
renamed, then the filesystem and ESP block device are flushed. Stage 1 spends the marker on disk
before trying the candidate. A failed trial therefore boots the configured image on the next boot.
The updater reads the installed Stage 1 version from the live device tree, not from the aura RPM.
Older Stage 1 installations keep the direct atomic replacement and `<target>.old` backup.

On a trial boot, `aurora-stage2-commit.service` runs once after the system reaches `multi-user.target`.
It checks that the root filesystem is mounted on NVMe, no DT-described device remains in deferred
probe, and every enabled DCP has a bound driver. Debugfs must expose `devices_deferred` for that check.
A DT device can still be deferred when the service starts and bind moments later: apple-mcc waits
for the DCP to retire the boot framebuffer, a hot-enumerated PCIe function for its supplier. So
before it takes the updater's lock, the service waits until no DT device is deferred, rechecking
each time a deferred device binds or goes away (kernel uevents) and logging the devices it waits
for. Each bind also takes every deferred device off the kernel's list while it is probed again, and
one that defers again goes back without a uevent. The kernel shows no sign of a retry still running,
so a device seen deferred is waited for until it binds or goes away, looking again after five seconds
without a uevent. A device that never binds, one whose probe ended in an error included, leaves the
trial uncommitted, to the guard below.
The service also checks that the candidate still matches its recorded hash and that the booted trial
path names that candidate. It saves `<target>.prev`, atomically renames `.next` over the live image,
flushes the ESP, verifies the live image's SHA-256, and removes the marker.
During rotation, an older backup is kept as `<target>.prev.saved` until the
marker removal is flushed. On publication failure the updater restores the live
image and older backup by renaming them before recreating the candidate. If
the ESP is full or another write fails, the candidate may be missing. Preserve
the receipt and attempt record for inspection. If interruption leaves a
`.prev.saved` file, preserve it and the trial evidence for recovery. Further
trials stop until the backup state has been reconciled. For an unpinned
CTXR update, a missing, unreadable or changed backup stops publication or
rollback. Keep the current image, receipt, trial files and any rotated backup
for inspection.

After an interrupted unpinned rotation, compare the live image, `.prev`
and `.prev.saved` hashes against
the receipt's `sha256`, `previous_sha256` and `backup_sha256` respectively.
Only after confirming all three, absence of the trial marker and candidate,
and a successful ordinary boot of the new image, archive the older
`.prev.saved` off the ESP and run `update-aura --check`. If any check fails,
preserve the files for recovery. Do not use pin recovery for this case.

CTXR trials require Stage 1 to measure the selected image. If the
`aurora,stage1-ctxr-pin` property is absent from `/chosen`, the updater logs
a notice and uses the backup and rename procedure above. Stage 1 cannot
enforce a pinned fallback on these boots. A malformed or unknown property
stops the trial. Recovery of an existing pin still requires pin support.

When Stage 1 advertises `v1`, before rotating either file the updater writes the digest
of the configured image to `m1n1/ctxr.pin`. Until the pin is removed Stage 1
selects only that image from the configured path or its backup.

After an interrupted CTXR publication, preserve the ESP and attempt records.
On an ordinary boot of the measured saved image, use
`sudo update-aura --recover-ctxr` on its own. It runs under the updater locks.
With a pending receipt it restores the previous image and retains the candidate.
With a committed record it verifies the publication and finishes cleanup.
It does not arm a trial or reboot. An incomplete temporary pin, an unrelated
marker or inconsistent records require inspection. Do not delete the pin or
use this command to dispose of another tool's spent marker.

The trial retains Stage 1's watchdog fallback. A twelve-minute `aurora-stage2-guard.timer` also reboots
an uncommitted trial, covering a Linux boot that feeds the hardware watchdog but cannot pass the checks
or reach the commit service. It does nothing after a successful commit or on an ordinary boot.

When a marker is spent and the boot reports no trial, the commit service checks the
candidate, receipt and pending attempt. It compares the configured file with the SHA-256
recorded before arming. This checks the previous image on disk. It cannot establish which
image ran. An interrupted backup rotation, inconsistent files or an older receipt without
the previous hash requires inspection. The service leaves the files untouched.

Going back to a Btrfs snapshot removes the attempt record but not the trial files on the ESP. If the
record of a spent trial is missing and all the other checks pass, the service restores it from the receipt,
without another automatic trial. The next `update-aura` then removes the trial files if the live image is
the Stage 2 of the selected kernel. A record that differs from the receipt still requires inspection, and
a running trial without its record is never committed.

On an encrypted install, a trial boot that stops at
the disk passphrase prompt (for example, powered off or left unattended) spends `aura-try` the same
way as a failed Stage 2, because Stage 1 cannot distinguish the two. Before arming the marker, the
updater records the attempt under `/var/lib/aurora-stage2/attempts/<candidate sha256>`. Package
triggers and later boots never automatically try a candidate that fell back or whose arming was
interrupted. If only the attempt record remains, the updater reports the live Stage 2 as
unchanged, and only an explicit retry can try that candidate again.
Keep the attempt record even if the trial files are gone. A changed payload gets its own
trial once the ESP marker is free. To retry a fell-back candidate explicitly (for example after a trial boot stopped at
the LUKS passphrase prompt), run `sudo update-aura --retry` (or `sudo update-m1n1 --retry` on Arch
Linux ARM): it re-validates the candidate, receipt, recorded attempt, kernel selection and DT ABI
generation, and rearms `aura-try` for one more boot. When `update-aura` finds that the live image already
is the Stage 2 of the selected kernel, it removes the marker, candidate and receipt of a spent trial and
keeps the attempt record. `--retry` then composes the Stage 2 of the selected kernel again. If that
candidate has an uncommitted attempt record, it is staged with every check of a first trial and armed for one
more boot. The same happens when the spent trial is for another Stage 2, for example with another aura.
Otherwise `--retry` refuses. A retried candidate keeps its attempt record even if its trial is
withdrawn before it boots. So does one armed by update-aura 20261124-31 or older, whose receipt does not say
whether it was a retry. A boot that reports no trial support, such as a proxy boot, writes Stage 2
directly and without a fallback, so there the updater keeps the live Stage 2 if the selected one has an
uncommitted attempt record. `--allow-downgrade` does not lift that. Any change to the Stage 2 inputs (kernel
device trees, aura, U-Boot or `/etc/aura.conf` / `/etc/m1n1.conf`) is a new candidate with its own trial, including on
the kernel already in use; the previous candidate and receipt are kept beside the target as
`.failed-<sha256>` files. A commit marks its record `committed`, so reverting to that exact image
later is trialled again. An already armed marker, another trial's marker, or a running trial
prevents replacement of the candidate. After a trial boot commits, the rest of that boot behaves
like an ordinary boot and package updates can stage the next candidate. Records written by
20261107-1 are named after the kernel version and still block the candidate whose hash they
contain.

### Only the Stage 2 that Stage 1 loads, and never an older aura

Stage 1 loads the one ESP path in its own configuration, which Linux cannot read. Before it writes a
trial, a `.next` file or a replacement, the updater checks that this boot shows Stage 1 loads the target
(`m1n1/boot.bin`, or `m1n1/boot-ctxr.bin` on a Mach-O Mac). If it doesn't, the updater writes nothing to
the ESP. When the live image's recorded DT ABI generation is still compatible with the new kernel (or the
live image has no attempt record, as on a lab Stage 2), the kernel is still installed, and the updater
says which file Stage 1 loads instead, for example
`Stage 1 loads aura/stage2.bin, not m1n1/boot-ctxr.bin: not touching the boot chain`. When the live
image's attempt record declares an older DT ABI generation than the new kernel requires, the updater
refuses the update and keeps `/boot/dtb` unchanged.

- Stage 1 from aura 1.0.0b12 on records the SHA-256 of the image it loaded in
  `/chosen/aurora,boot-security` (`stage1`, `next-stage`). The target, without an `aura_sig` trailer,
  must have that hash. With such a Stage 1 and no usable record, nothing is written.
- Stage 1 from 1.0.0b4 to 1.0.0b11 leaves only the running Stage 2's version
  (`/chosen/asahi,m1n1-stage2-version`). The target must exist and be built as that version.
- Older Stage 1s keep the paths the installer enrolls.

The candidate's aura (its `##aura_ver##` tag) must not be an older release than the running Stage 2:
1.0.0b12 does not replace 1.0.0b13, and 1.0.0b13 does not replace 1.0.0b13.1. Builds of the same release
have no known order and are not refused. If the running Stage 2 carries an unorderable aura version
(such as `dev-<commit>`) that differs from the candidate, it is also held until
`sudo update-aura --allow-downgrade` is given. To install an older aura on purpose, run
`sudo update-aura --allow-downgrade` once. The Stage 1 check still applies.

A trial that this updater armed and that never booted is withdrawn when it fails either check, so the
next boot uses the configured Stage 2.

`journalctl -u aurora-stage2-commit -u aurora-stage2-guard` shows the outcome. After a failed trial,
inspect the retained candidate and receipt before making any manual recovery change. A new package
transaction does not remove a fallback kernel or reset a recorded trial attempt.

Each aura release has a minimum U-Boot source (`UBOOT_MINIMUMS` in `bootchain.py`); the aura
package guards the same pairing with a versioned `uboot-aurora` dependency. Aura 1.0.0b23 needs `e03891d1`: with a U-Boot from before the MTP live handoff,
the J516s has no built-in keyboard or trackpad. If a partial upgrade left an older U-Boot installed,
the updater keeps the live Stage 2, arms no trial and names both sources; upgrade the whole system.
`sudo update-aura --allow-downgrade` overrides this once.

## Speaker protection on existing installs

An ordinary `dnf upgrade` delivers amp nodes through the kernel's DTBs. The
Stage 2 updater handles the ESP, and the next boot handles the trial. Neither
step needs the installer or the startup-firmware upgrade tool. Systems with
custom Stage 2 inputs need to verify which DTB actually boots.

Fedora presets `aurora-speaker-upgrade.service` for the first boot with the
updated packages. The service reads the Mac's identity and calibration,
fetches that board's tuning from the pinned Apple restore image, and runs the
v2 self-check on speakers with a qualifying record. If the network or speaker
card is unavailable, the boot unit can try again on a later boot. The restore
image data stays on the Mac.

For an offline Stage 2 rehearsal, run `scripts/test-speaker-stage2-upgrade
--help`. Supply the baseline and candidate `kernel-aurora-core` RPMs and the
`aura`, U-Boot and `update-aura` RPMs. It checks the amp count in both device
trees, the candidate bytes in Stage 2, and a simulated healthy commit. An
unpublished DTB can be tested with `--candidate-dtb`. Omit that option to test
what the kernel RPM actually contains.

For the older-package enablement check, run `scripts/test-speaker-upgrade-preset`
with the old and candidate `aurora-speaker-upgrade` RPMs in a disposable Fedora
container. Enable the repositories that supply the candidate's matching
dependencies inside the container. The fixture checks the real RPM transition
and leaves the service unstarted.

Use a disposable install on the target Mac to check the first migration.
Record the boot ID, old package versions, boot entry and live Stage 2 hash.
Run `dnf upgrade` and record the staged Stage 2 hash before rebooting normally.
After the reboot, verify the boot ID changed, the new kernel is running,
the staged hash is now live, the previous image matches the original hash,
and the live device tree exposes the speaker DAI and amps.

Use `journalctl -b -u aurora-speaker-upgrade -u speakerguardd-v2` to verify
the automatic fetch from the pinned IPSW, a passing silent self-check, and
`protection ready`. Check that `speakerguardd-v2.service` is active. The
supervisor reports readiness while idle and grants the speaker lease during
protected playback.

## DT ABI generations

`kernel-aurora-core` ships `/usr/lib/modules/<release>/dtb-abi`, an integer declaring the DT ABI
generation. Device trees can change within a generation while retained kernels remain compatible.
Only an incompatible ABI change needs a higher generation. An older package without the file counts
as generation 1, the first declared generation: declaring it changed no device tree, and those
kernels booted the trees that followed. Malformed declarations are refused.

The updater refuses a selected tree generation only when a retained kernel has a lower generation.
Equal and higher retained generations are allowed, even when the DTB bytes differ. It validates that
kernel images and device trees exist, including retained boot entries and rescue kernels. A boot
entry whose `linux` file exists neither under /boot nor under / is ignored with a message, since
GRUB cannot boot it; such entries outlive a kernel removed while an older updater refused. Custom
`DTBS` settings must match an installed tree set with a known generation. Refusal preserves the live
Stage 2 and `/boot/dtb`, lists the older kernels, and suggests an explicit removal command. First
verify a working compatible fallback. No fallback is deleted automatically, and failed erase-time
refreshes still allow the erased kernel's own boot files to be cleaned up.

kernel-install stops at the first plugin that fails, before dracut's initramfs and GRUB's boot entry.
So when Stage 2 is refused for a kernel being added, for example over a hand-installed kernel whose
boot entry has no device trees, the hook checks whether the new kernel boots the Stage 2 it keeps. It
does when every image the next boot can start (the live Stage 2, and an armed or running trial) hands
this Mac only device trees that an installed kernel of the new kernel's DT ABI generation ships, byte
for byte: every tree for its board, since aura picks among them by the firmware's payload profile. The kernel is then installed with a warning to fix the
refusal and run `sudo update-aura`. Otherwise the hook fails as before, with the
`kernel-install add` command that finishes the kernel once the refusal is fixed.

## Checking updater changes

Run `scripts/test-stage2-transactions <proof-directory>` in a disposable Fedora 44 aarch64 container
on the buildbox. It builds the updater RPM and synthetic boot-input RPMs, exercises the real RPM
trigger and kernel-install hooks, and runs the updater tests against both source and the installed
helper. Those tests cover an armed trial without a commit, a successful trial commit, fallback,
the older Stage 1 path, generation refusal, DT checks and interrupted writes. The simulated proc/sys
trees never expose a host device. `scripts/test-bootchain-upgrade` retains the earlier transaction
checks using pinned historical input RPMs. Both paths require container isolation.

## CTXR Stage 2 slots

`update-aura` is Aurora's package (`packages/update-aura`). The `priority=1` repository and vendor
policies move an installed system to it, and `aura` requires its trial-aware version. The same generation
and trial checks apply to the CTXR slot described below.

The aura package ships `/usr/share/aura/monitor-free` once its pinned source has no monitor. `aura.spec`
declares that in `%global monitor_free`, and `%prep` refuses a source that disagrees (`src/ctxr_exec.c`, or
no `src/monitor.c`). aura 1.0.0b7 was the first pin without the monitor (aura#77), so `monitor_free` is 1. Macs that
don't boot a Mach-O Stage 1 keep updating `boot.bin`, using `.next` trials when Stage 1 supports them.

Such an aura moves the kernel into the CTXR window, which only a kernel built with
`CONFIG_ARM64_CTXR_EXECMEM` keeps its code inside. With `monitor_free` 1, aura requires
`aurora-ctxr-execmem`, which `kernel-aurora-core` provides when `kernel-aurora.spec` sets `ctxr_execmem` 1.
Its `%build` checks that against the resolved configuration, so it can be set only with a kernel pin that
has aurora-silicon/linux#985. `tests/test_update_m1n1.py` fails if `monitor_free` is set without it.
RPM checks this per package, not per boot: `kernel-aurora` is install-only, so any installed
`kernel-aurora-core` that provides `aurora-ctxr-execmem` satisfies aura, while older kernels without it stay
installed and in the GRUB menu. Booting one of those with an aura that has no monitor would hit the faults
this rule exists for, until dnf removes it as the install-only limit rotates kernels out.
Every kernel pin since 4731456 has it, and `packages/kernel-aurora/config` turns it on, so `ctxr_execmem` is 1.

With the marker, a Mac that boots a Mach-O Stage 1 (`/proc/device-tree/compatible` names one of the chips
in the installer's `AuraStage1Format.usesMachO`: T8130 and later, T6040 and later) gets
`m1n1/boot-ctxr.bin` instead, with only this board's DTBs. A trial uses `boot-ctxr.bin.next` and a `.prev`
backup on commit; older Stage 1 uses direct replacement and `.old`. It leaves `boot.bin` untouched,
because the padded Stage 1 these Macs enroll chainloads `boot-ctxr.bin`. Earlier chips continue to
target `boot.bin`. Missing board trees and candidates above the 16 MiB
CTXR slot limit are refused before either live image or the boot link changes.

Image builds set `AURORA_DEVICE_TREE_COMPATIBLE=/nonexistent`, so `update-aura` writes `boot.bin` as before
whichever Mac builds the image. If the image's aura has the marker, `scripts/prepare-ctxr-stage2.py` then
adds `boot-ctxr.bin`, a copy of it, to the image's ESP, and `boot-ctxr-<board>.bin`, a copy of
`boot-<board>.bin`, for each Mach-O board. The installer picks the board's file over the combined one. The
script fails the image if any of them is over 16 MiB. Without the marker the image has no `boot-ctxr.bin`,
and the installer refuses it on Mach-O Macs, so no Mac gets a `boot-ctxr.bin` that updates don't refresh.

## Repository metadata check

The metadata check (`repo_gpgcheck=1`) came back in `aurora-repos` 44-6, once Fedora 44 and 45 updates
carried a dnf5 with `auto_import_local_keys` (upstream e2e9b949 and 04683e76, first in 5.4.7.0; both
releases had 5.4.8.0 on 2026-11-23). Before that, dnf5 5.4.6
could trust a metadata key only after a prompt, so the override had it off and only packages were
checked.

- The key stays at `file:///etc/pki/rpm-gpg/RPM-GPG-KEY-aurora`, inside the directories the option
  trusts, spelled as it requires. dnf5 imports it into the repository's metadata keyring on the first
  refresh of each cache (root's, every user's, PackageKit's) and after `dnf clean all`, without asking.
- `aurora-repos` requires `libdnf5 >= 5.4.7`, so no system has the check without the option.
- The KIWI Aurora repository stays at `package_gpgcheck`: KIWI writes no `gpgkey` into its repository
  files, so it has no key to import for the metadata. `configure.py` refuses an Edge snapshot build
  repository without signed metadata.
- `scripts/test-repo-trust` (the `repo-trust` job, Fedora 44 and 45) checks that every refresh path,
  PackageKit included, keeps the repository without a prompt with the shipped override, also after
  `dnf clean all` and with a repo file that sets `repo_gpgcheck=0`, and that metadata signed by another
  key or not signed at all is refused.

## Workflows

| Workflow | Trigger | Does |
|---|---|---|
| `track-sources.yml` | every 30 min (`TRACK_SOURCES`), manual | Moves `aura`, `kernel-aurora`, `mesa-aurora` to their branch tips in one PR (spec `%global commit`, `Version`, `Release`, `%changelog`), dispatches `rpms.yml` and `checks.yml`, merges when green (`AUTO_MERGE_SOURCES`), mirrors archives to `source-cache`. A source with a `manual_update_reason` in `tracking.json` is only reported: `aura` has one while its recipe carries a patch |
| `rpms.yml` | push, PR, manual | Native RPM builds; attests every RPM |
| `publish.yml` | after a main build and every 6 h (`AUTO_PUBLISH_TESTING`), manual | Newest qualifying build per package, merged with the newest snapshot, version-checked, signed in `testing-signing`, released with an attestation. **It no longer deploys by itself**: it deploys only with `AUTO_DEPLOY_TESTING` or `deploy=yes` |
| `deploy-snapshot.yml` | manual or called | Serves a snapshot's signed metadata on `testing` or `stable` (Fedora 45 by default; channels are rebuilt into one Pages site), verifies signatures, attestation and the live repository's versions, records `channels.json` |
| `promote.yml` | manual | Fedora 45 `stable` gets what its `testing` serves, after a `stable-promotion` reviewer approves |
| `images.yml` | manual or after a testing deploy (`AUTO_IMAGES`) | Builds a Fedora 45 image; `channel` sets its repository URL |
| `publish-payload.yml` | manual | Signed installer payload release from a successful image run; catalog adoption stays manual |

## Common tasks

```sh
gh workflow run publish.yml -R aurora-silicon/fedora-aurora --ref main -f dry-run=true
gh workflow run publish.yml -R aurora-silicon/fedora-aurora --ref main -f deploy=yes
gh workflow run deploy-snapshot.yml -R aurora-silicon/fedora-aurora --ref main -f channel=testing -f release-tag=testing-f45-YYYYMMDD.N
gh workflow run promote.yml -R aurora-silicon/fedora-aurora --ref main
```

`publish.yml -f build-run='<ids>' -f base-release=<tag> -f release-tag=<tag>` still works, and now needs
`-f deploy=yes` to go live as it used to.

These default to Fedora 45. `deploy-snapshot.yml` deploys an existing signed snapshot instead of publishing a
new one. To serve an existing Fedora 44 snapshot again, add `-f fedora-release=44`.

### Aurora GCP RPM producers

Testing verifies the native binary and source RPMs before signing. Main push and manual builds use
the 32-vCPU pool for every aarch64 recipe except Firefox, the Flatpak GL builder, libva and
mil-hwx-compiler; pull requests, those four and the x86 FEX guest recipes stay on GitHub's
runners. A manual run can set `releases: 44` to build Fedora 44 only. The provenance contract covers these native Fedora 44 and 45 jobs from
`main` in `rpms.yml` (workflow ID `388336729`).
Under the GCP policy each RPM must have an attestation from the exact repository, source commit
and workflow signer, with a certificate for the successful package job's run attempt.
`runnerEnvironment` in that certificate stays `self-hosted`. Hosted producers keep their
hosted-only attestation check.

`rpm_provenance.gcp_build_invocations(metadata, repository, package, fedora, *, jobs=None, api=None)`
takes the live run record and returns eligible invocation URIs mapped to job IDs.
`verify_rpm(path, repository, source_sha, invocations)` verifies an original build output and
returns its GCP invocation URI or `None` for verified hosted provenance. Testing records verified
GCP evidence in the corresponding `builds.json` receipt under `gcp_provenance`. The record holds
`schema` (1), `source_sha`, `run_id`, and `rpms`. Each entry in `rpms` is keyed by the original RPM
filename and holds its unsigned `sha256`, `invocation_uri` and `job_id`.

An Edge consumer can call
`verified_gcp_receipt(receipt, live_run_metadata, repository, fedora, *, jobs=None, api=None)`
after authenticating the hosted Testing snapshot attestation and checking the selected receipt
against the published asset, source recipe and shared build tooling. It verifies coverage of all
original RPMs and checks the recorded invocation against the live producing job. Use Testing's
snapshot attestation to authenticate the signed RPM bytes, since signing changes their digests.
Carried packages still require an eligible producer under the shared-tooling checks.

## Notes

- Changing `rpms.yml`, `scripts/build-rpm`, `scripts/fetch-sources.py` or `scripts/build-receipt.py`
  makes every earlier build ineligible; the next publication requests a full main build first.
- Source archives come from the `source-cache` release when present (set `AURORA_SOURCE_MIRROR=` to skip
  it); every byte is checked against `sources.json` either way.
- Images still build against the live testing feed rather than a frozen snapshot; freeze publication
  while building a release set.

## Edge

Edge is offered to the Macs whose chip family the adopted Edge train's rows qualify, one named machine per family; every other Mac installs from Beta or Nightly. The [Edge train document](https://github.com/aurora-silicon/aurora-distributions/blob/main/docs/edge-train.md) lists the families and machines. Its feeds are `https://aurorasilicon.org/fedora-aurora/44/edge/aarch64` (Fedora 44) and `https://aurorasilicon.org/fedora-aurora/45/edge/aarch64` (Fedora 45), and each moves only with the adopted aurora-distributions Edge train.

| Step | How |
|---|---|
| Edge snapshot (signed Testing base, F44/F45) | `publish-edge.yml -f fedora-release=44 -f linux-publication=<RUN_ID/ATTEMPT> -f base-release=testing-YYYYMMDD.N` (or `-f fedora-release=45 -f base-release=testing-f45-YYYYMMDD.N`, leaving `signing-run` empty): authenticates the Testing snapshot and its native build provenance (`scripts/verify-edge-base.py`), verifies the exact published Linux Edge attempt and Mesa `aurora-wip` ancestry, checks package closure (`scripts/check-repository-closure`), signs repository metadata in `testing-signing`, and publishes `edge-YYYYMMDD.N` (or `edge-f45-YYYYMMDD.N`) with `edge-sources.json` |
| Edge snapshot (legacy F44 overlay) | `publish-edge.yml -f fedora-release=44 -f signing-run=<signer run> -f linux-publication=<RUN_ID/ATTEMPT> -f base-release=testing-YYYYMMDD.N` (add `-f mesa-signing-run=<edge-f44-sign-mesa-replacement.yml run>` when Mesa was re-signed separately): for a new overlay attempt, `-f linux-publication` is mandatory; omit `linux-publication` only when refreshing the Testing userspace of an already-adopted schema-v1 Fedora 44 overlay (bound to the adopted train's `signing_run`, pair, and signed kernel/Mesa manifest digests) |
| Images | `images.yml -f channel=edge -f edge-snapshot=edge-f45-YYYYMMDD.N -f profile=…` (Fedora 45 only): KIWI installs from the snapshot's signed metadata (packages are its release assets); the installed `aurora.repo` follows the Edge feed; `edge-image-proof.json` (schema 2) is attested and shipped |
| Payloads | `publish-edge-payload.yml` per profile, after the train record is on aurora-distributions main |
| Feed | `deploy-snapshot.yml -f fedora-release=44 -f channel=edge -f release-tag=edge-…` (or `-f fedora-release=45 -f release-tag=edge-f45-…`): serves only the snapshot the adopted train names, or a Fedora 44 refresh carrying the very same signed kernel and Mesa RPM digests (`channel-site.py edge_gate`) |

For a native GCP package, Edge checks the receipt in the hosted Testing snapshot against the
original unsigned build ZIP. The publisher adds only `gcp_provenance` to that receipt. A
single RPM attestation must cover every original binary and source RPM and identify the
same `main` run attempt as the recorded GCP job. Qualification branches are ineligible for
production. Hosted packages continue to require a GitHub-hosted attestation and builder job.
Replay uses the recorded attempt's live status and jobs; later reruns and unrelated
attestations do not change that attempt's eligibility. Historical hosted snapshots may
omit the GCP build script only when Git proves it absent in both compared trees. All
other shared inputs remain required, and crossing a tooling change requires fresh builds.

Edge carries Firefox's 7-day deadline, like Stable (`check-firefox-security.py`), so refresh snapshots keep Firefox current between trains. Neo installs from the alpha.1 and alpha.2 images have `enabled=0` in `aurora.repo`; the one-time command in the Edge train document moves them to the feed.
