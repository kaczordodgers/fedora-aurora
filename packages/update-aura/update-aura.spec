Name: update-aura
Version: 20261124
Release: 45%{?dist}.aurora
Summary: Transactional Aurora Stage 2 updates with retained-kernel DTB checks
License: MIT
URL: https://github.com/aurora-silicon/fedora-aurora
Source0: update-aura
Source1: bootchain.py
Source2: 10-devicetree.install
Source3: 15-update-aura.install
Source4: update-aura.sysconfig
Source5: LICENSE
Source6: test_bootchain.py
Source7: aurora-stage2-commit
Source8: aurora-stage2-commit.service
Source9: 90-aurora-stage2.preset
Source10: aurora-stage2-guard.service
Source11: aurora-stage2-guard.timer
Source12: kernel-install-repair
Source13: mount-system-esp.sh
Source14: aurora-kernel-install-repair.service
Source15: aurora-upgrade-offer.sh
Source16: 94-aurora-trial.install
Source17: stage2-notice
Source18: aurora-stage2-notice.desktop
Source19: stage2-guard-warning
Provides: aurora-stage2-ctxr-slot = 1
Provides: update-m1n1 = %{version}-%{release}
Obsoletes: update-m1n1 < %{version}
BuildArch: noarch
BuildRequires: python3 dtc coreutils systemd-rpm-macros
%{?systemd_requires}
Requires: bash coreutils dtc gzip python3 util-linux
Requires: aura uboot-aurora grubby
Requires: aurora-stub-tools >= 0.1.0
# The Stage 2 SEP guard needs aurora-sep-identity-mirror (aurora-sep 1-39):
# older aurora-sep leaves an explicit-identity install unable to arm Stage 2.
Conflicts: aurora-sep < 1-39
Requires(pre): rpm

%description
Keep the ESP Stage 2 and /boot/dtb unchanged when a retained kernel requires
an older DT ABI generation or has missing device trees. Stage a complete image, sync it, keep
a backup and replace it by rename on older Stage 1 installations. With aura-try,
keep the live image until a successful trial boot. Stage 1 is never changed.

%prep
cp %{SOURCE5} .

%build
python3 -m py_compile %{SOURCE1}

%check
python3 %{SOURCE6}

%install
install -Dpm0755 %{SOURCE0} %{buildroot}%{_sbindir}/update-aura
ln -s update-aura %{buildroot}%{_sbindir}/update-m1n1
install -Dm644 %{SOURCE13} %{buildroot}%{_libexecdir}/aurora/mount-system-esp.sh
install -Dm644 %{SOURCE1} %{buildroot}%{_libexecdir}/aurora/bootchain.py
# Override grubby's eager link update through kernel-install's supported
# precedence mechanism. Administrator masks and edits remain authoritative.
install -Dm755 %{SOURCE2} %{buildroot}%{_sysconfdir}/kernel/install.d/10-devicetree.install
install -Dm755 %{SOURCE3} %{buildroot}%{_kernel_install_dir}/15-update-aura.install
install -Dm755 %{SOURCE16} %{buildroot}%{_kernel_install_dir}/94-aurora-trial.install
install -Dm644 %{SOURCE4} %{buildroot}%{_sysconfdir}/sysconfig/update-aura
install -Dm755 %{SOURCE7} %{buildroot}%{_libexecdir}/aurora/aurora-stage2-commit
install -Dm755 %{SOURCE12} %{buildroot}%{_libexecdir}/aurora/kernel-install-repair
install -Dm644 %{SOURCE8} %{buildroot}%{_unitdir}/aurora-stage2-commit.service
install -Dm644 %{SOURCE10} %{buildroot}%{_unitdir}/aurora-stage2-guard.service
install -Dm644 %{SOURCE11} %{buildroot}%{_unitdir}/aurora-stage2-guard.timer
install -Dm644 %{SOURCE14} %{buildroot}%{_unitdir}/aurora-kernel-install-repair.service
install -d %{buildroot}%{_sharedstatedir}/update-aura
install -Dm644 %{SOURCE9} %{buildroot}%{_presetdir}/90-aurora-stage2.preset
# bootchain.py hands each Stage 2 to "aurora-secboot stage2 hook"; aurora-secboot stage1 build --enforce
# looks for this marker before it builds a Stage 1 that refuses unsigned Stage 2s.
install -Dm644 /dev/null %{buildroot}%{_datadir}/aurora/stage2-sign-hook
install -Dm644 %{SOURCE15} %{buildroot}%{_sysconfdir}/profile.d/aurora-upgrade-offer.sh
install -Dm755 %{SOURCE17} %{buildroot}%{_libexecdir}/aurora/stage2-notice
install -Dm755 %{SOURCE19} %{buildroot}%{_libexecdir}/aurora/stage2-guard-warning
install -Dm644 %{SOURCE18} %{buildroot}%{_sysconfdir}/xdg/autostart/aurora-stage2-notice.desktop

%pre
# The old RPM's removal disables its units and moves modified legacy sysconfig
# to .rpmsave. Keep all migration state in one persistent directory on the same
# filesystem so interruptions, reboots, and retries never lose backups or unit
# enablement. Publish the enablement snapshot last.
migrate_dir=/etc/sysconfig/.update-m1n1.aurora-migrate
migrate_pending="$migrate_dir/sysconfig-pending"
migrate_prior="$migrate_dir/prior-rpmsave"
migrate_units="$migrate_dir/enabled-units"

if [ -e "$migrate_pending" ] || [ -e "$migrate_prior" ] || [ -L "$migrate_prior" ]; then
    # Resume incomplete preparation ONLY if an earlier %pre was interrupted after
    # staging prior-rpmsave and before publishing enabled-units (the final step).
    # Once enabled-units exists, preparation already finished and sysconfig-pending
    # must never be reconstructed (preventing a late backup conflict from being
    # promoted to active config).
    if [ ! -f "$migrate_pending" ] && [ ! -f "$migrate_units" ]; then
        if [ -f /etc/sysconfig/update-m1n1 ] || [ -f /etc/sysconfig/update-m1n1.rpmsave ]; then
            install -d -m 0700 "$migrate_dir" || exit 1
            : > "$migrate_pending" || exit 1
        fi
    fi
elif rpm -q --quiet update-m1n1 && [ -f /etc/sysconfig/update-m1n1 ]; then
    install -d -m 0700 "$migrate_dir" || exit 1
    if [ -e /etc/sysconfig/update-m1n1.rpmsave ] || [ -L /etc/sysconfig/update-m1n1.rpmsave ]; then
        mv /etc/sysconfig/update-m1n1.rpmsave "$migrate_prior" || exit 1
    fi
    if ! : > "$migrate_pending"; then
        if [ -e "$migrate_prior" ] || [ -L "$migrate_prior" ]; then
            mv "$migrate_prior" /etc/sysconfig/update-m1n1.rpmsave || :
        fi
        exit 1
    fi
fi

if [ ! -f "$migrate_units" ] && rpm -q --quiet update-m1n1; then
    install -d -m 0700 "$migrate_dir" || exit 1
    tmp_units="$migrate_dir/enabled-units.tmp"
    : > "$tmp_units" || exit 1
    for unit in aurora-stage2-commit.service aurora-stage2-guard.timer; do
        case "$(systemctl is-enabled "$unit" 2>/dev/null)" in
            enabled)
                echo "enable $unit" >> "$tmp_units" || exit 1 ;;
            enabled-runtime)
                echo "runtime $unit" >> "$tmp_units" || exit 1 ;;
            not-found|'')
                echo "preset $unit" >> "$tmp_units" || exit 1 ;;
        esac
    done
    mv "$tmp_units" "$migrate_units" || exit 1
fi

%post
if [ ! -f /etc/sysconfig/.update-m1n1.aurora-migrate/enabled-units ]; then
%systemd_post aurora-stage2-commit.service aurora-stage2-guard.timer
fi
%systemd_post aurora-kernel-install-repair.service

%preun
%systemd_preun aurora-stage2-commit.service aurora-stage2-guard.timer aurora-kernel-install-repair.service

%postun
%systemd_postun aurora-stage2-commit.service aurora-stage2-guard.timer aurora-kernel-install-repair.service

# Preset on upgrades from before the repair service shipped.
%triggerpostun -- update-aura < 20261124-3
/usr/bin/systemctl --no-reload preset aurora-kernel-install-repair.service || :

# A kernel added while an older updater refused it has no boot entry yet. The
# repair queries rpm, and this transaction holds the rpm lock until it ends, so
# systemd runs it once dnf is done. Without a running systemd (an image build)
# it runs here, as before. The marker keeps it due until a run succeeds, and
# the unit runs at boot while it's there. The repair clears it under the same lock.
%posttrans
migrate_dir=/etc/sysconfig/.update-m1n1.aurora-migrate
migrate_pending="$migrate_dir/sysconfig-pending"
migrate_prior="$migrate_dir/prior-rpmsave"
migrate_units="$migrate_dir/enabled-units"
migrate_rc=0

if [ -f "$migrate_pending" ]; then
    # Preserve an administrator-modified legacy sysconfig that RPM moved aside;
    # an unmodified /etc/sysconfig/update-m1n1 was deleted cleanly without .rpmsave.
    # On occupied destinations or failed moves, keep retry state intact and fail.
    if [ -f /etc/sysconfig/update-m1n1.rpmsave ] && [ ! -L /etc/sysconfig/update-m1n1.rpmsave ]; then
        if [ -e /etc/sysconfig/update-m1n1 ] || [ -L /etc/sysconfig/update-m1n1 ]; then
            echo "update-aura: cannot restore /etc/sysconfig/update-m1n1.rpmsave: /etc/sysconfig/update-m1n1 is occupied" >&2
            migrate_rc=1
        elif mv /etc/sysconfig/update-m1n1.rpmsave /etc/sysconfig/update-m1n1; then
            rm -f "$migrate_pending"
        else
            migrate_rc=1
        fi
    elif [ -e /etc/sysconfig/update-m1n1.rpmsave ] || [ -L /etc/sysconfig/update-m1n1.rpmsave ]; then
        echo "update-aura: cannot restore non-regular /etc/sysconfig/update-m1n1.rpmsave" >&2
        migrate_rc=1
    else
        rm -f "$migrate_pending"
    fi
fi
if [ "$migrate_rc" -eq 0 ] && [ ! -f "$migrate_pending" ] && { [ -e "$migrate_prior" ] || [ -L "$migrate_prior" ]; }; then
    if [ -e /etc/sysconfig/update-m1n1.rpmsave ] || [ -L /etc/sysconfig/update-m1n1.rpmsave ]; then
        echo "update-aura: cannot restore prior backup to /etc/sysconfig/update-m1n1.rpmsave: destination is occupied" >&2
        migrate_rc=1
    elif ! mv "$migrate_prior" /etc/sysconfig/update-m1n1.rpmsave; then
        migrate_rc=1
    fi
fi
if [ -f "$migrate_units" ]; then
    while read -r action unit; do
        case "$action" in
            enable|preset) systemctl --no-reload "$action" "$unit" || : ;;
            runtime) systemctl --no-reload --runtime enable "$unit" || : ;;
        esac
    done < "$migrate_units"
    if [ "$migrate_rc" -eq 0 ]; then
        rm -f "$migrate_units"
    fi
fi
if [ "$migrate_rc" -eq 0 ] && [ -d "$migrate_dir" ]; then
    rmdir "$migrate_dir" 2>/dev/null || :
fi
mkdir -p /var/lib/update-aura && flock /var/lib/update-aura touch /var/lib/update-aura/repair-pending || :
if [ -d /run/systemd/system ]; then
    # systemd reloads changed units only after every %%posttrans: start the
    # repair as this package ships it, not as the old one did.
    systemctl daemon-reload || :
    systemctl --no-block start aurora-kernel-install-repair.service || :
else
    %{_libexecdir}/aurora/kernel-install-repair || :
    # An image build. The Mac that boots it gets another machine ID, so the
    # boot entries are due for a check there.
    touch /var/lib/update-aura/repair-pending || :
fi
if [ -r %{_sysconfdir}/profile.d/aurora-upgrade-offer.sh ]; then
    (AURORA_OFFER_FORCE=1 . %{_sysconfdir}/profile.d/aurora-upgrade-offer.sh) || :
fi
exit "$migrate_rc"

%transfiletriggerin -- /usr/lib/aurora-boot /etc/aura.conf /usr/lib/m1n1 /usr/lib64/m1n1 /usr/share/uboot/apple_m1 /etc/m1n1.conf
AURORA_RPM_BOOT_INPUT=1 %{_sbindir}/update-aura

# A transaction runs kernel-install remove for every kernel it erases, also
# for one it reinstalls, before the kernels it installs are added. Record the
# transaction before it starts: its removals then leave Stage 2 to the kernels
# it adds and to a refresh after it, which follows what GRUB boots next.
%transfiletriggerun -- /usr/lib/modules
AURORA_RPM_TRANSACTION_PID=$PPID %{_sbindir}/update-aura --transaction-begin || :

%transfiletriggerpostun -- /usr/lib/modules
%{_sbindir}/update-aura --transaction-end || :

%transfiletriggerin -- /usr/lib/modules
%{_sbindir}/update-aura --transaction-end || :

%files
%license LICENSE
%{_sbindir}/update-aura
%{_sbindir}/update-m1n1
%{_libexecdir}/aurora/mount-system-esp.sh
%{_libexecdir}/aurora/bootchain.py
%{_libexecdir}/aurora/aurora-stage2-commit
%{_libexecdir}/aurora/kernel-install-repair
%{_libexecdir}/aurora/stage2-notice
%{_libexecdir}/aurora/stage2-guard-warning
%{_sysconfdir}/xdg/autostart/aurora-stage2-notice.desktop
%{_unitdir}/aurora-stage2-commit.service
%{_unitdir}/aurora-stage2-guard.service
%{_unitdir}/aurora-stage2-guard.timer
%{_unitdir}/aurora-kernel-install-repair.service
%dir %{_sharedstatedir}/update-aura
%ghost %{_sharedstatedir}/update-aura/repair-pending
%{_presetdir}/90-aurora-stage2.preset
%{_datadir}/aurora/stage2-sign-hook
%config(noreplace) %{_sysconfdir}/kernel/install.d/10-devicetree.install
%{_kernel_install_dir}/15-update-aura.install
%{_kernel_install_dir}/94-aurora-trial.install
%config(noreplace) %{_sysconfdir}/sysconfig/update-aura
%config(noreplace) %{_sysconfdir}/profile.d/aurora-upgrade-offer.sh

%changelog
* Sat Dec 26 2026 kaczordodgers <336236323+kaczordodgers@users.noreply.github.com> - 20261124-45
- aurora-stage2-guard: warn on the desktop and in terminals two minutes before the
  restart that ends an uncommitted trial. It still comes twelve minutes after boot.

* Fri Dec 25 2026 kaczordodgers <336236323+kaczordodgers@users.noreply.github.com> - 20261124-44
- Keep the live Stage 2 when the attempt record of the selected one is JSON but
  not an object, instead of stopping with an AttributeError.
- update-aura --retry no longer arms a spent trial of another aura, U-Boot,
  configuration or device tree set than the one selected now. It tries the
  selected one again if that had its own trial, and refuses otherwise.

* Fri Dec 25 2026 kaczordodgers <336236323+kaczordodgers@users.noreply.github.com> - 20261124-42
- kernel-install-repair: keep the repair due when rpm cannot list the installed
  kernels, and when another update asks for a repair while one runs.

* Thu Dec 24 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-41
- aurora-stage2-commit.service: keep its EFI partition mount private, so another
  program cannot unmount it while a Stage 2 trial is being committed.

* Thu Dec 24 2026 DjDeveloperr <hey@djdev.me> - 20261124-40
- bootchain: record CTXR kernel/selection mismatch refusals so subsequent boots
  report the actual reason once instead of repeating the LUKS --retry hint, and
  retire leftover spent trial candidates when update-aura verifies the live
  Stage 2 already matches. update-aura --retry stages a retired candidate again
  once its kernel is selected; nothing rearms it automatically.
- bootchain: never write a candidate whose trial did not commit directly over the
  live Stage 2, and keep the attempt record of a withdrawn trial that was, or in a
  receipt from before this version may have been, a retry.

* Thu Dec 24 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 20261124-39
- Updates no longer print "Stage 1 lacks CTXR pin support": no released boot
  loader has it, and nothing is wrong.

* Thu Dec 24 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 20261124-38
- Check each distinct device tree once per run, eight at a time. An update
  checked every tree in up to four passes, one after the other, which took
  14 of the 20 seconds an Omarchy Mac spends before its first login.

* Wed Dec 23 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 20261124-37
- kernel-install-repair: after an update, also finish a kernel that came in the
  same update and has no boot entry
- kernel-install-repair: wait for rpm's transaction lock itself; an rpm query
  succeeds during a transaction, so the wait ended too early

* Wed Dec 23 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 20261124-36
- 15-update-aura.install: on systems that came from Fedora Asahi Remix, let new
  Aurora kernels become the GRUB default (DEFAULTKERNEL was kernel-16k-core)

* Wed Dec 23 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-35
- Try a Stage 2 update once more by itself when its first start was cut short,
  such as a Mac switched off at the disk password. Not after a recorded crash,
  failed checks or the guard's restart.
- Say so in the terminal and on the desktop when an update did not finish.
- Let a second update before the restart replace the waiting one. It was
  refused, and nothing staged it later.

* Tue Dec 22 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 20261124-34
- Sync the new boot.bin before its directory, so a power cut right after a Stage 2
  update leaves the old image or the new one.

* Tue Dec 22 2026 BL3IP <230514768+BL3IP@users.noreply.github.com> - 20261124-33
- kernel-install-repair: give the image kernel's boot entry this Mac's machine
  ID on first boot and on existing installs, so GRUB lists kernels newest
  first and a removed kernel takes its entry with it (#1049).

* Mon Dec 21 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-31
- kernel-install-repair: take a kernel's name from its vmlinuz path instead of
  the package version, so it also finds the kernel that is built once for
  every distribution (uname -r 7.4.0-aurora1).

* Mon Dec 21 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-30
- Keep the live Stage 2 when the installed U-Boot is older than the installed
  aura needs (aura 1.0.0b23: e03891d1), and say which package to upgrade.

* Mon Dec 21 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-29
- Refuse to arm or write a Stage 2 when the running kernel command line pins
  apple_sep.os_uuid_hi/lo but no SEP diag/os_identity exists (older kernel or
  SEP driver not loaded): the identity mirror cannot be verified and a Stage 2
  that answers the enclave with another OS identity strands Touch ID.
- Conflict with aurora-sep < 1-39, which has no aurora-sep-identity-mirror, so
  the update brings the newer aurora-sep in.
- update-aura --retry rechecks the SEP identity mirror before it rearms a
  spent trial: the mirror or the live pin may have changed since arming.

* Mon Dec 21 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-28
- Check unmatched rescue kernels by DT ABI generation when the original
  kernel has been removed. Keep rejecting incompatible generations.

* Fri Dec 18 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-27
- Guard Stage 2 arming and direct updates against a missing, stale, or
  saved-only SEP OS identity mirror on the Stage 1 ESP, verifying by read-back
  after running aurora-sep-identity-mirror, and order Stage 2 services after
  aurora-sep-identity-mirror.service.
* Fri Dec 18 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-26
- Require aurora-stub-tools >= 0.1.0 so regular updates pull the one-shot
  upgrade tools, ship the read-only deferrable /etc/profile.d/aurora-upgrade-offer.sh
  reminder, print a non-forced upgrade offer in %%posttrans on eligible Macs,
  and preserve any prior /etc/sysconfig/update-m1n1.rpmsave across legacy migration.

* Fri Dec 18 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-25
- Hold Stage 2 updates when the running Aura Stage 2 carries an unorderable
  version (such as dev-<commit>) that differs from the candidate, unless
  --allow-downgrade is passed, while keeping stock Asahi m1n1 migrations
  and exact-same-tag updates allowed.

* Fri Dec 18 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-24
- Publish CTXR rollback pins only when Stage 1 advertises support.

* Wed Dec 16 2026 Aurora Silicon <hey@djdev.me> - 20261124-23
- Name every kernel without device trees in one refusal, with the command
  that clears each (remove its package, kernel-install remove an unowned one,
  or install its trees), instead of stopping at the first.

* Wed Dec 16 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-22
- Hold a changed U-Boot whenever the live U-Boot's source is unknown: a build
  date does not bound a source (SOURCE_DATE_EPOCH can be fixed), so the
  day-margin rule could let a known older U-Boot replace it.
- Hold a U-Boot without a driver for this Mac's internal storage controller,
  its mailbox or its SART (from the running device tree): a newer source key
  cannot show the drivers were built.

* Wed Dec 16 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-21
- Order U-Boot images by the source key in their version (source commit time
  and commit), not by build time, which misordered builds made on different
  hosts. Images built before the key are known by the commit in their version
  or by their sha256. The same source is no change; a changed U-Boot of
  unknown source is held unless --allow-downgrade is given, and so is a live
  U-Boot of unknown source unless the candidate's source is a day newer than
  the live image's build date.

* Wed Dec 16 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-20
- Refuse a Stage 2 whose U-Boot was built before the U-Boot in the Stage 2 it
  replaces (dates from U-Boot's version banner), unless --allow-downgrade is
  given: an older packaged U-Boot can lack the running board's support.

* Sat Dec 12 2026 DjDeveloperr <hey@djdev.me> - 20261124-19
- Recheck CTXR selection before arming and report successful retries.

* Sat Dec 12 2026 DjDeveloperr <hey@djdev.me> - 20261124-18
- Recheck CTXR selection before committing and releasing the fallback.

* Sat Dec 12 2026 DjDeveloperr <hey@djdev.me> - 20261124-17
- Preserve existing initramfs outputs during automatic kernel repair.

* Sat Dec 12 2026 DjDeveloperr <hey@djdev.me> - 20261124-16
- Match CTXR trials to the selected kernel and measured device tree.

* Sat Dec 12 2026 DjDeveloperr <hey@djdev.me> - 20261124-15
- Require kernel images before accepting retained Stage 2 device trees.

* Sat Dec 12 2026 DjDeveloperr <hey@djdev.me> - 20261124-14
- Retain interrupted initramfs repairs across CTXR updater upgrades.
- Honor inline GRUB defaults and keep direct updates clear of trial markers.

* Sat Dec 12 2026 Aurora Silicon <hey@djdev.me> - 20261124-13
- Verify the previous Stage 2 on fallback and pin CTXR publication.
- Add explicit recovery for a measured boot with a matching pin.

* Sat Dec 12 2026 DjDeveloperr <hey@djdev.me> - 20261124-11.3
- Keep kernel repair pending when GRUB wrote the entry but the initramfs is missing or incomplete.

* Sat Dec 12 2026 DjDeveloperr <hey@djdev.me> - 20261124-11.2
- Preserve the fallback when a direct Stage 2 update finds an aura-try marker.

* Sat Dec 12 2026 DjDeveloperr <hey@djdev.me> - 20261124-11.1
- Honor inline GRUB defaults guarded by an empty boot_once when selecting DTBs.

* Wed Dec 09 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-11
- Also hold legacy /run/lock/update-m1n1.lock (fd 8) after
  /run/lock/update-aura.lock (fd 9) in fixed order so an in-flight
  pre-upgrade updater cannot overlap during package upgrade.

* Wed Dec 09 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-10
- Prefer /usr/lib/aurora-boot/{aura,u-boot-nodtb}.bin, /etc/aura.conf,
  /etc/sysconfig/update-aura, /run/lock/update-aura.lock, and
  /run/update-aura/transaction with LEGACY-ASAHI(2027-02-28) fallbacks.
- Rename the kernel-install plugin to 15-update-aura.install, watch
  /usr/lib/aurora-boot and /etc/aura.conf in %%transfiletriggerin, and
  preserve administrator-edited /etc/sysconfig/update-m1n1 on upgrade.
- Validate /chosen/{aurora,asahi},efi-system-partition UUIDs and accept
  /boot{,/efi}/aurora in mount-system-esp.sh.

* Tue Dec 08 2026 DjDeveloperr <hey@djdev.me> - 20261124-9
- Add --retry to explicitly rearm a spent Stage 2 trial that fell back (for
  example when a trial boot stopped at the LUKS passphrase prompt), and emit
  clear unlock-disk and --retry guidance when arming or falling back
  (aurora-silicon/alarm-aurora#604).

* Tue Dec 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-8
- Reload systemd before %%posttrans starts aurora-kernel-install-repair.service.
  systemd's own reload runs after every %%posttrans, so an upgrade started the
  previous unit definition and systemctl warned that the unit file had
  changed on disk.

* Mon Dec 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-7
- Qualify /chosen/aurora,aura-stage1-version like asahi,m1n1-stage1-version:
  it carries the same, possibly stock m1n1, value, so it no longer marks a
  Stage 1 as trial-capable on its own (#655). The first legacy name that
  parses wins, stock m1n1 included. /chosen strings are read up to their
  first NUL and stripped; an unreadable or non-ASCII one counts as absent.

* Mon Dec 07 2026 Diljit Singh <hey@djdev.me> - 20261124-6
- A kernel whose Stage 2 update is refused still gets its initramfs and
  boot entry when it boots the Stage 2 that is kept. A refusal over
  another kernel, such as a hand-installed kernel whose boot entry has
  no device trees, failed 15-update-m1n1.install, and kernel-install
  stopped before the new kernel's initramfs and boot entry. Stage 2 and
  /boot/dtb are still kept, with a warning. The kernel goes on only when
  every image the next boot can start hands this Mac a device tree that
  an installed kernel of its DT ABI generation ships; otherwise the hook
  fails as before and names the kernel-install command that finishes it.

* Mon Dec 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-5
- A kernel removal defers to a recorded package transaction only when it
  runs under that transaction's process (its parent chain in /proc reaches
  the recorded pid). A process that outlived a transaction whose closing
  triggers never ran, such as packagekitd, kept its record live, so a
  kernel-install remove of the default kernel run by hand left Stage 2 alone
  with no refresh after it (#369). The pid and start-time check stays.
- Ships the wait for deferred device-tree devices to bind before the trial
  commit (#625), which landed on main without a release of its own.
- Ships the hand-written aura-try marker handling (#646), which also landed
  on main without a release: commit and guard no longer fail on a trial the
  updater did not stage, and a managed trial that lost its ESP receipt is
  still refused.
- kernel-install-repair finds a kernel's boot entry whatever whitespace
  separates "version" from its value. Fedora's stock entries use several
  spaces, so the repair took such a kernel for one without an entry and ran
  kernel-install add for it again after every update. It reads the entries
  with the shell alone, since update-aura does not require awk.

* Sun Dec 06 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-4
- mount-system-esp.sh reads /chosen/aurora,efi-system-partition first,
  asahi,efi-system-partition second (LEGACY-ASAHI(2027-02-28)).

* Tue Dec 01 2026 Satya Benson <satya@benson.earth> - 20261124-3
- Order post-tag aura Stage 2 builds of the same release by their commit
  count since the release tag (<VERSION>-<N>-g<commit>) so older builds of
  the same release are refused as downgrades unless --allow-downgrade is
  passed.

* Tue Nov 24 2026 Dj <43033058+DjDeveloperr@users.noreply.github.com> - 20261124-2
- Run kernel-install-repair after the transaction, not inside it. In
  %%posttrans it queried rpm while dnf still held the database lock, so its
  first query failed and it exited without repairing anything. %%posttrans
  now writes /var/lib/update-aura/repair-pending and starts
  aurora-kernel-install-repair.service without waiting under systemd (or
  runs the repair directly without systemd). The service waits for the rpm
  lock, re-checks each kernel before running kernel-install add, and runs
  at boot while the marker stays.
- Write Stage 2 only to the file this boot's Stage 1 loads (#452), and
  never install an aura release older than the running Stage 2 unless
  `update-aura --allow-downgrade` is passed for that run. Withdraw a trial
  this updater armed that never booted and fails either check.
- Check the DT ABI generation on a hold: refuse the update and keep
  /boot/dtb when the live image's recorded attempt has an older generation
  than the selected kernel requires, and note when a held image has no
  record that the new kernel will boot with the held image's trees.

* Tue Nov 24 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261124-1
- Rename the updater and carry its ESP mount helper in the package.
- Keep the enrolled Stage 2 target, settings and kernel-install hook.

* Sun Nov 15 2026 Isaac Duarte <31712685+Isaac-Duarte@users.noreply.github.com> - 20261107-9
- Find the node a display alias names by its exact path. fdtget resolves
  a component without a unit address, such as /soc, to the first soc@...
  sibling, so on T6050 trees (soc@200000000, soc@2308000000 and soc) a
  DCP under the plain soc looked missing and Stage 2 trials were refused.

* Sun Nov 15 2026 Diljit Singh <hey@djdev.me> - 20261107-8
- A reinstall of the GRUB default kernel no longer arms a Stage 2 trial
  with another kernel's device trees. dnf runs kernel-install remove for
  the old instance before it adds the kernel again, and that removal
  armed a trial for the newest remaining kernel, which the add left
  armed. Kernel removals inside a package transaction now leave Stage 2
  to the kernels the transaction adds and to a refresh after it, which
  RPM file triggers on /usr/lib/modules run.
- Withdraw an armed trial that was never booted when the Stage 2 for the
  kernel GRUB boots is already live, or when the trial was armed for
  another kernel. Its candidate may be armed again later; one that fell
  back is still never rearmed.
- When GRUB's default is unknown or removed, compose from GRUB's first
  boot entry in GRUB's own order, not from the version-sorted newest
  kernel. Local kernels such as 7.3.0-neo.1 sorted above every release.

* Fri Nov 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261107-7
- Hand each composed Stage 2 to aurora-secboot's stage2 hook when it is
  installed, so an owner-key Stage 1 gets a Stage 2 signed with the
  owner's key; a signing failure keeps the last Stage 2. Ship the
  stage2-sign-hook marker that aurora-secboot stage1 build checks.

* Mon Nov 09 2026 Diljit Singh <hey@djdev.me> - 20261107-6
- Stop stranding Macs on an old kernel. A refused Stage 2 update failed
  15-update-m1n1.install, so kernel-install stopped before the new
  kernel's initramfs and boot entry and the Mac kept booting the old one.
  A J493 stayed on 7.3.0-20, whose speakers no daemon can unlock, while
  7.3.0-26 and -27 were installed. Two refusals did it:
  - A boot entry whose kernel is gone (an Asahi kernel removed on
    migration) is ignored, with a message: GRUB cannot boot it. An entry
    whose kernel exists elsewhere, or that names none, still refuses.
  - A kernel without a dtb-abi marker counts as generation 1, not 0. The
    first declaration changed no device tree, and those kernels booted
    the trees that followed. Generation 2 still refuses them.
- kernel-install-repair, run from %%posttrans, re-runs kernel-install for
  each kernel-aurora-core newer than every kernel with a boot entry, so a
  stranded Mac boots its newest kernel after this update.

* Mon Nov 09 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261107-5
- aurora-stage2-commit skips a trial it did not arm. When the aura-try
  marker names another image (a trial armed by hand or by another tool),
  the service logs that and exits 0, leaving the marker and image alone.
  It used to fail the unit with "another aura-try owns the ESP marker".

* Mon Nov 09 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261107-4
- Compose Stage 2 from the kernel GRUB boots by default (custom.cfg
  `set default`, GRUB_DEFAULT, or grubenv saved_entry) instead of the
  newest installed kernel. A leftover test kernel that sorts above the
  default no longer decides the live DTB set. A new kernel is still used
  when kernel-install will make it the default (UPDATEDEFAULT=yes and no
  custom.cfg pin). Unknown defaults keep the newest kernel, as GRUB does.

* Sun Nov 08 2026 Diljit Singh <hey@djdev.me> - 20261107-3
- Image builds: with no device tree and no target, stop after the check.
  The image builder writes Stage 2; mounting a system ESP there failed the
  kernel transaction and every image build.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261107-2
- Record one trial attempt per Stage 2 candidate (sha256), not per kernel, so
  aura, U-Boot and m1n1.conf updates on the same kernel are trialled too.
- Mark committed attempts; never rearm a candidate that fell back.
- Treat a trial boot as ordinary once its commit has replaced the live image.

* Sat Nov 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261107-1
- Trial the next Stage 2 and commit only after boot-time DT checks.
- Preserve the live image and one attempt per kernel across fallback boots.

* Sun Nov 01 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261101-2
- Check declared DT ABI generations so routine tree changes can proceed.

* Sun Nov 01 2026 Ryan Murray <ryan@aurorasilicon.org> - 20261101-1
- Preserve Stage 2 and the DTB link on missing or unproven retained-kernel DTBs.
- Serialize, validate and sync Stage 2 updates and atomically retain the backup.
