%global commit 2be6c1831cd503a1f8ff9d3e816c35935c02aeaa
%global shortcommit %{lua:print(string.sub(rpm.expand("%{commit}"), 1, 12))}
%global snapdate 20261224
%global selinuxtype targeted
%global modulename speakerguardd
# The crates this package ships; the rig and benchmark crates stay out.
%global cargo_pkgs -p sgv2-core -p sgv2-lv2 -p sgv2-supervisor -p aurora-speaker-tuning

Name: speakerguardd-v2
Version: 1.0.0~alpha.2
Release: 0.96.%{snapdate}git%{shortcommit}%{?dist}
Summary: In-graph speaker protection for Apple Silicon Macs (speakerguardd 1.0)
# aurora-speaker-tuning is based on aurora-audio-dsp by saku, also MIT.
License: MIT
URL: https://github.com/aurora-silicon/speakerguardd
Source0: speakerguardd-v2-%{commit}.tar.gz
Source2: speakerguardd.fc
Source3: 50-speakerguardd-v2.preset
Source4: README.md
ExclusiveArch: aarch64
BuildRequires: rust >= 1.85
BuildRequires: cargo
BuildRequires: systemd-rpm-macros
BuildRequires: selinux-policy-devel make bzip2
Requires: (%{name}-selinux = %{version}-%{release} if selinux-policy-%{selinuxtype})
Requires: pipewire-module-filter-chain-lv2
# Aurora's PipeWire build: it applies the volume once, on the voicing
# control (Fedora's attenuates a second time after a repeated volume or mute
# update), recovers a start the kernel refused, and (graph 3) leaves the
# graph's input alone on a mute so the voicing control fades it. The
# unversioned requirement above is met by Fedora's PipeWire, which lacks these.
Requires: pipewire-speaker-graph >= 3
# Provisioning, the gate, the self-check and the session helper: Python,
# the ALSA tools (the gate's interface probe and the silent switch test),
# pw-link/pw-dump for the speaker graph, loginctl for the seat user and
# restorecon for the state directory.
Requires: python3 alsa-utils pipewire-utils systemd policycoreutils
# The provisioning marker (speakerguardd#106) hides the speaker card's raw
# ports; aurora-audio 4.1-11 keeps a jack Mac's built-in card on HiFi with
# nothing plugged in, so it must be there first (asahi-audio#24).
Requires: aurora-audio >= 4.1-11
%{?systemd_requires}

%description
speakerguardd 1.0 is a new speaker protection stack that works the way
macOS's does: the protection unit runs inside the PipeWire speaker graph as
an LV2 plugin, with the amplifier's voltage and current sense as its second
input where the Mac has it, driven by that Mac's own tuning bundle.

It ships the supervisor, provisioning (the parameter blob compiled from the
Mac's tuning, the seat user, the configuration, the speaker graph), the
first-boot wiring self-check, the session helper, the sgv2 LV2 bundle and the
aurora-speaker-tuning reader. It is the only speaker stack on every Mac and
the only program that takes the kernel's speaker interlock: aurora-audio
requires it and retires speakersafetyd and speakerguardd 0.1. The gate
starts it on a qualified board whose kernel has the v2 interface; on any
other board no speaker daemon runs and the kernel holds the speakers at its
floor.

%package selinux
Summary: SELinux policy module for speakerguardd 1.0
BuildArch: noarch
Requires: selinux-policy-%{selinuxtype}
Requires(post): selinux-policy-%{selinuxtype}
Requires(post): policycoreutils
Requires(postun): libselinux-utils policycoreutils
%{?selinux_requires}

%description selinux
Confines the speakerguardd 1.0 supervisor in its own domain, speakerguardd_t,
and labels its program, its runtime directory, where it publishes the
plugin's parameters and engine page, and its state directory, where
provisioning and the self-check keep the parameter blob and their records.

%prep
%autosetup -n speakerguardd-%{commit}
# The policy module is upstream's (packaging/selinux); the file contexts are
# this package's, for the paths it installs to.
cp -p packaging/selinux/%{modulename}.te .
# The kernel's "Speaker Protection" lock and lease writes need CAP_SYS_ADMIN
# (-EPERM otherwise): the policy must grant it to the supervisor's domain.
grep -qx 'allow speakerguardd_t self:capability sys_admin;' %{modulename}.te
cp -p %{SOURCE2} .
cp -p %{SOURCE4} README.packaging.md

%build
cargo build --locked --release %{cargo_pkgs}
%make_build -f %{_datadir}/selinux/devel/Makefile %{modulename}.pp
bzip2 -9 %{modulename}.pp

%check
# The tests use the release profile without LTO: LTO took most of the test build.
# Its own profile name keeps them out of target/release, which this package ships.
CARGO_PROFILE_PKGTEST_INHERITS=release CARGO_PROFILE_PKGTEST_LTO=off \
  cargo test --locked --profile pkgtest %{cargo_pkgs}
python3 -I packaging/session/test_provision.py
python3 -I packaging/session/test_wiring.py
python3 -I packaging/session/test_session.py

%install
install -Dm755 target/release/speakerguardd %{buildroot}%{_libexecdir}/speakerguardd-v2/speakerguardd
install -Dm755 target/release/aurora-speaker-tuning %{buildroot}%{_bindir}/aurora-speaker-tuning
install -d %{buildroot}%{_libdir}/lv2/sgv2.lv2
install -pm644 crates/sgv2-lv2/lv2/sgv2.lv2/*.ttl %{buildroot}%{_libdir}/lv2/sgv2.lv2/
install -pm755 target/release/libsgv2_lv2.so %{buildroot}%{_libdir}/lv2/sgv2.lv2/libsgv2_lv2.so
# Every plugin the bundle names must be the library installed beside it.
if grep -ho 'lv2:binary <[^>]*>' %{buildroot}%{_libdir}/lv2/sgv2.lv2/*.ttl | grep -v '<libsgv2_lv2.so>'; then
    echo 'The sgv2 bundle names a library this package does not install' >&2; exit 1
fi
lx=%{_libexecdir}/speakerguardd-v2
for f in speakerguardd-provision speakerguardd-gate speakerguardd-selfcheck speakerguardd-session; do
    install -Dm755 packaging/session/$f %{buildroot}$lx/$f
done
install -Dm644 packaging/session/wiring.py %{buildroot}$lx/wiring.py
install -Dm644 packaging/session/gen.py %{buildroot}$lx/gen.py
# The macOS parity attestations speakerguardd-selfcheck verify reads.
install -Dm644 packaging/session/parity.json %{buildroot}%{_datadir}/speakerguardd/parity.json
# The fleet gate's data, unchanged from upstream. Every per-board value is
# derived from the Mac's device tree and tuning at run time (wiring.py).
install -Dm644 packaging/session/gate.json %{buildroot}%{_datadir}/speakerguardd/gate.json
# The per-machine graphs, as reference data: provisioning generates the
# machine's own from the self-check's record.
for f in packaging/pipewire/sgv2-*.conf; do
    install -Dpm644 $f %{buildroot}%{_datadir}/speakerguardd/pipewire/$(basename $f)
done
for f in packaging/wireplumber/60-sgv2-*.conf; do
    install -Dpm644 $f %{buildroot}%{_datadir}/speakerguardd/wireplumber/$(basename $f)
done
# The upstream units, under their own names (speakerguardd-v2*), with the
# programs where this package installs them.
rename_units() {
    sed -e "s@/usr/libexec/speakerguardd/@$lx/@g" -e "s@^ExecStart=/usr/bin/speakerguardd @ExecStart=$lx/speakerguardd @" \
        -e 's@\bspeakerguardd\(-[a-z]\+\)\?\.\(service\|path\)\b@speakerguardd-v2\1.\2@g' "$1"
}
for u in speakerguardd.service speakerguardd-provision.service speakerguardd-mic.service speakerguardd-selfcheck.service speakerguardd-switchtest.service \
         speakerguardd-seat.service speakerguardd-seat.path speakerguardd-session.service speakerguardd-graph.service \
         speakerguardd-ready.service speakerguardd-sleep.service; do
    rename_units packaging/systemd/$u > ${u/speakerguardd/speakerguardd-v2}
done
# Each rewrite must have taken, and no unit may chain to another daemon.
grep -qx "ExecStart=$lx/speakerguardd \$SGV2_ARGS" speakerguardd-v2.service
grep -qx 'Requires=speakerguardd-v2-provision.service speakerguardd-v2-selfcheck.service' speakerguardd-v2.service
grep -q '^After=.*speakerguardd-v2-provision.service speakerguardd-v2-selfcheck.service' speakerguardd-v2.service
grep -Eq '^CapabilityBoundingSet=.*\bCAP_SYS_ADMIN\b' speakerguardd-v2.service
# A dual kernel (linux 98cb6a86+): the supervisor's start puts it on the lease.
grep -qx "ExecStartPre=$lx/speakerguardd-gate interface" speakerguardd-v2.service
grep -qx 'Requires=speakerguardd-v2-provision.service' speakerguardd-v2-selfcheck.service
grep -qx 'Before=speakerguardd-v2-selfcheck.service speakerguardd-v2.service' speakerguardd-v2-provision.service
grep -qx "ExecStart=$lx/speakerguardd-provision run" speakerguardd-v2-provision.service
grep -qx "ExecStartPost=$lx/speakerguardd-provision activate --graph-unit speakerguardd-v2-graph.service" speakerguardd-v2-selfcheck.service
# The switch test runs after login (speakerguardd#102), before the supervisor.
grep -qx "ExecStart=$lx/speakerguardd-selfcheck run --defer --params \${SGV2_PARAMS} -- \$SGV2_TUNING" speakerguardd-v2-selfcheck.service
grep -qx 'Requires=speakerguardd-v2-switchtest.service' speakerguardd-v2.service
grep -qx 'After=speakerguardd-v2-switchtest.service' speakerguardd-v2.service
grep -qx 'Requires=speakerguardd-v2-selfcheck.service' speakerguardd-v2-switchtest.service
grep -qx 'After=speakerguardd-v2-selfcheck.service systemd-user-sessions.service' speakerguardd-v2-switchtest.service
grep -qx 'Before=speakerguardd-v2.service' speakerguardd-v2-switchtest.service
grep -qx "ExecCondition=$lx/speakerguardd-selfcheck pending" speakerguardd-v2-switchtest.service
grep -qx "ExecStartPost=$lx/speakerguardd-provision activate --graph-unit speakerguardd-v2-graph.service" speakerguardd-v2-switchtest.service
grep -qx "ExecStopPost=$lx/speakerguardd-selfcheck pending --clear" speakerguardd-v2-switchtest.service
grep -qx "ExecStart=$lx/speakerguardd-provision seat --unit speakerguardd-v2.service" speakerguardd-v2-seat.service
grep -qx 'Unit=speakerguardd-v2-seat.service' speakerguardd-v2-seat.path
grep -qx "ExecCondition=$lx/speakerguardd-provision is-seat" speakerguardd-v2-session.service
grep -q "^ExecStart=$lx/speakerguardd-session " speakerguardd-v2-session.service
# The first desktop waits briefly while first-boot setup runs (speakerguardd#498).
grep -qx "ExecStart=$lx/speakerguardd-provision wait-ready --timeout 30" speakerguardd-v2-ready.service
grep -qx 'WantedBy=graphical-session-pre.target' speakerguardd-v2-ready.service
grep -qx 'Before=sleep.target' speakerguardd-v2-sleep.service
grep -qx "ExecStart=$lx/speakerguardd-provision sleep --unit speakerguardd-v2.service" speakerguardd-v2-sleep.service
grep -qx "ExecStop=$lx/speakerguardd-provision wake --unit speakerguardd-v2.service" speakerguardd-v2-sleep.service
# The standalone microphone unit (speakerguardd#362) has no speaker gate so
# built-in microphones and lid-close handling work on Macs whose speakers are held.
grep -q '^After=.*speakerguardd-v2-provision.service' speakerguardd-v2-mic.service
grep -qx 'Before=systemd-user-sessions.service' speakerguardd-v2-mic.service
grep -qx "ExecStart=$lx/speakerguardd-provision mic" speakerguardd-v2-mic.service
if grep -q '^ExecCondition=' speakerguardd-v2-mic.service; then
    echo 'speakerguardd-v2-mic.service must not carry a speaker gate' >&2; exit 1
fi
# The supervisor and sleep hooks need a qualified board (gate v2); provisioning,
# the seat follower and the silent self-check run first, in the gate's prepare
# mode, and produce the records that qualify the board (speakerguardd#96).
for u in speakerguardd-v2.service speakerguardd-v2-sleep.service; do
    grep -qx "ExecCondition=$lx/speakerguardd-gate v2" $u
done
for u in speakerguardd-v2-provision.service speakerguardd-v2-selfcheck.service speakerguardd-v2-seat.service; do
    grep -qx "ExecCondition=$lx/speakerguardd-gate prepare" $u
done
if grep -Eq '^(OnFailure|OnSuccess)=|speakersafetyd|=speakerguardd\.service|/usr/libexec/speakerguardd/' speakerguardd-v2*.service speakerguardd-v2*.path; then
    echo 'A speakerguardd 1.0 unit chains to or names another daemon' >&2; exit 1
fi
for u in speakerguardd-v2.service speakerguardd-v2-provision.service speakerguardd-v2-mic.service speakerguardd-v2-selfcheck.service \
         speakerguardd-v2-switchtest.service speakerguardd-v2-seat.service speakerguardd-v2-seat.path speakerguardd-v2-sleep.service; do
    install -Dm644 $u %{buildroot}%{_unitdir}/$u
done
for u in speakerguardd-v2-session.service speakerguardd-v2-graph.service speakerguardd-v2-ready.service; do
    install -Dm644 $u %{buildroot}%{_userunitdir}/$u
done
# Enabled by the package itself: presets run on a first install only, and Macs
# that update need the unit too. It does nothing once the speakers are set up.
install -d %{buildroot}%{_userunitdir}/graphical-session-pre.target.wants
ln -s ../speakerguardd-v2-ready.service %{buildroot}%{_userunitdir}/graphical-session-pre.target.wants/speakerguardd-v2-ready.service
# Real-time limits for the user manager and for the programs that need them.
install -Dpm644 packaging/systemd/user@.service.d/50-speakerguardd-rt.conf %{buildroot}%{_unitdir}/user@.service.d/50-speakerguardd-rt.conf
for d in pipewire.service.d wireplumber.service.d; do
    install -Dpm644 packaging/systemd/$d/50-speakerguardd-rt.conf %{buildroot}%{_userunitdir}/$d/50-speakerguardd-rt.conf
done
# No other speaker daemon exists to gate: upstream's legacy-gate.conf (in
# trees older than its removal) is not installed.
install -Dpm644 %{SOURCE3} %{buildroot}%{_presetdir}/50-speakerguardd-v2.preset
install -d %{buildroot}%{_userpresetdir}
printf 'enable speakerguardd-v2-graph.service\nenable speakerguardd-v2-session.service\n' > %{buildroot}%{_userpresetdir}/50-speakerguardd-v2.preset
install -Dpm644 %{modulename}.pp.bz2 %{buildroot}%{_datadir}/selinux/packages/%{selinuxtype}/%{modulename}.pp.bz2

%post
%systemd_post speakerguardd-v2.service speakerguardd-v2-provision.service speakerguardd-v2-mic.service speakerguardd-v2-selfcheck.service speakerguardd-v2-switchtest.service speakerguardd-v2-seat.path speakerguardd-v2-sleep.service
%systemd_user_post speakerguardd-v2-graph.service speakerguardd-v2-session.service
# Say at once which stack this Mac runs.
%{_libexecdir}/speakerguardd-v2/speakerguardd-gate explain --wait 0 || :
%preun
%systemd_preun speakerguardd-v2.service speakerguardd-v2-provision.service speakerguardd-v2-mic.service speakerguardd-v2-selfcheck.service speakerguardd-v2-switchtest.service speakerguardd-v2-seat.path speakerguardd-v2-sleep.service
%systemd_user_preun speakerguardd-v2-graph.service speakerguardd-v2-session.service
%postun
%systemd_postun_with_restart speakerguardd-v2.service
%systemd_postun speakerguardd-v2-provision.service speakerguardd-v2-mic.service speakerguardd-v2-selfcheck.service speakerguardd-v2-switchtest.service speakerguardd-v2-seat.path speakerguardd-v2-sleep.service

# The sleep unit was added in 1.0.0~alpha.1-0.13 and the ungated microphone
# unit (speakerguardd#362) is new in 1.0.0~alpha.2-0.72. %%systemd_post
# applies presets on a first install only, and rpm allows only one
# %%triggerpostun per triggering package, so combine both into a single
# enable-only preset trigger on upgrades from older builds (preserving an
# explicit mask; upgrades from 0.13 through 0.71 re-apply one idempotent,
# enable-only sleep preset).
%triggerpostun -- speakerguardd-v2 < 1.0.0~alpha.2-0.72
if [ -x /usr/bin/systemctl ]; then
    systemctl --no-reload --preset-mode=enable-only preset speakerguardd-v2-sleep.service speakerguardd-v2-mic.service >/dev/null 2>&1 || :
fi

%pre selinux
%selinux_relabel_pre -s %{selinuxtype}
%post selinux
%selinux_modules_install -s %{selinuxtype} %{_datadir}/selinux/packages/%{selinuxtype}/%{modulename}.pp.bz2
%postun selinux
if [ "$1" -eq 0 ]; then
    %selinux_modules_uninstall -s %{selinuxtype} %{modulename}
fi
%posttrans selinux
%selinux_relabel_post -s %{selinuxtype}

%files
%license LICENSE crates/aurora-speaker-tuning/LICENSE-aurora-audio-dsp
%doc README.md docs/DESIGN.md docs/NEW-PLATFORM.md README.packaging.md packaging/etc/speakerguardd.conf.example
%{_libexecdir}/speakerguardd-v2/
%{_bindir}/aurora-speaker-tuning
%{_libdir}/lv2/sgv2.lv2/
%{_datadir}/speakerguardd/
%{_unitdir}/speakerguardd-v2.service
%{_unitdir}/speakerguardd-v2-provision.service
%{_unitdir}/speakerguardd-v2-mic.service
%{_unitdir}/speakerguardd-v2-selfcheck.service
%{_unitdir}/speakerguardd-v2-switchtest.service
%{_unitdir}/speakerguardd-v2-seat.service
%{_unitdir}/speakerguardd-v2-seat.path
%{_unitdir}/speakerguardd-v2-sleep.service
%{_userunitdir}/speakerguardd-v2-session.service
%{_userunitdir}/speakerguardd-v2-graph.service
%{_userunitdir}/speakerguardd-v2-ready.service
%dir %{_userunitdir}/graphical-session-pre.target.wants
%{_userunitdir}/graphical-session-pre.target.wants/speakerguardd-v2-ready.service
%dir %{_unitdir}/user@.service.d
%{_unitdir}/user@.service.d/50-speakerguardd-rt.conf
%dir %{_userunitdir}/pipewire.service.d
%{_userunitdir}/pipewire.service.d/50-speakerguardd-rt.conf
%dir %{_userunitdir}/wireplumber.service.d
%{_userunitdir}/wireplumber.service.d/50-speakerguardd-rt.conf
%{_presetdir}/50-speakerguardd-v2.preset
%{_userpresetdir}/50-speakerguardd-v2.preset

%files selinux
%{_datadir}/selinux/packages/%{selinuxtype}/%{modulename}.pp.bz2
%ghost %verify(not md5 size mode mtime) %{_sharedstatedir}/selinux/%{selinuxtype}/active/modules/200/%{modulename}

%changelog
* Thu Dec 24 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.96.20261224git2be6c1831cd5
- The speakers are ready before the first desktop after setup appears
  (speakerguardd#498).
- The sound programs run with real-time priority in every session.

* Thu Dec 24 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.95.20261224git44cb645c152a
- Speakers keep playing after a short stall of the sound stream
  (speakerguardd#488). The speakers work in the first session after setup,
  without logging in again (speakerguardd#494).

* Wed Dec 23 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.94.20261223gitf0fb8c1485c0
- Switch the speakers on again when "Speaker Switch" is off, before protection
  is granted. Speakers that went silent after headphones were used come back
  by themselves (speakerguardd#489).

* Wed Dec 23 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.93.20261223git2bf3e5ed9dc9
- Use only the controls that the sound driver created (speakerguardd#485).

* Wed Dec 23 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.92.20261223gitdf588214db03
- Hold and ramp the speakers back in when protection is granted again in the
  middle of playback, instead of resuming abruptly (speakerguardd#459).
- Notice a login that becomes active while the session follower runs
  (speakerguardd#477).

* Wed Dec 23 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.91.20261223git476fea54b0df
- The volume controls behind the speaker protection stay at 100 %, and the
  speakers are released only while they do (speakerguardd#479).

* Mon Dec 21 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.90.20261221git8fda6b077471
- Self-check: accept Macs whose speaker graph has no sense node, and add
  verify --before-start for the upgrade helper (speakerguardd#463).
- Do not hold the login screen for 35 s when a sound card is missing
  (speakerguardd#462).

* Mon Dec 21 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.89.20261221gitbc6e92f3bdb4
- Make the speakers the default sink when no usable sink is chosen
  (speakerguardd#455; also #447, #448, #449, #450, #456, #457).

* Sun Dec 20 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.88.20261220git6fd616d16ca2
- With no user yet (a fresh install's first boot), speaker provisioning is deferred instead of failed: nothing is granted, and the first login completes it (speakerguardd#451; also #442, #444, #445).

* Sun Dec 20 2026 DjDeveloperr <43033058+DjDeveloperr@users.noreply.github.com> - 1.0.0~alpha.2-0.87.20261220gitd08c18e319de
- Restore named microphone streams when the lid reopens.
- Keep the start of a sound when PreRoll wakes partway through a held block.

* Sat Dec 19 2026 DjDeveloperr <43033058+DjDeveloperr@users.noreply.github.com> - 1.0.0~alpha.2-0.86.20261219gitea155558d597
- Check real-time scheduling and catch new protection grants during live verification.
- Isolate self-check tests from the build host sound card.

* Sat Dec 19 2026 DjDeveloperr <43033058+DjDeveloperr@users.noreply.github.com> - 1.0.0~alpha.2-0.85.20261219git92a20075735c
- Retry incomplete audio handovers, withhold grants on sink errors and require fresh xrun counters.

* Fri Dec 18 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.84.20261218gitc6a228dbda0b
- Track aurora-silicon/speakerguardd main at c6a228dbda0b: make sgv2.hold.<m> the
  priority-0 timer driver in sgv2.pregrant.<m> so the pre-grant/withdrawal
  speaker chain never drags built-in mic capture to quantum 512 (#432, Fixes #431).

* Thu Dec 17 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.83.20261217git48c06504b94b
- Track aurora-silicon/speakerguardd main at 48c06504b94b: supervisor treats a stale
  heartbeat on an idle closed PCM as an idle release instead of a fault (#429,
  for #416), provision queues session starts while the deferred switch test is
  pending to avoid the 133 s boot timeout (#427), and gate adds the J274 (AID6)
  qualification row (#426).

* Wed Dec 16 2026 DjDeveloperr <hey@djdev.me> - 1.0.0~alpha.2-0.82.20261216git2285f4a4ed1c
- Track aurora-silicon/speakerguardd main at 2285f4a4ed1c: the lsm2 velocity
  water-fill stops after 64 passes instead of looping forever on a sample it
  cannot bring under the limit (#424, for #423; the adversarial
  lsm2_bounded_finite_no_alloc property no longer hangs the build), the
  supervisor reads a speaker PCM status again when the read blocked behind an
  open (#421, for #420), the session tests no longer read the build host's
  device tree (#422), and NEON voicing and lsm2 DSP hot paths with the voicing
  parity attestations re-attested (#396).

* Wed Dec 16 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.81.20261216git9d5f572d732c
- Track aurora-silicon/speakerguardd main at 9d5f572d732c: the session holds
  the speaker chain at the amps' quantum before the grant (#419, first-sound
  fix for #417), the LV2 host keeps khugepaged out (#418), a late lease
  renewal with no sleep is not a system sleep (#289), and LV2 fail-safe
  port aliasing and sens NaN fixes (#398).

* Wed Dec 16 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.80.20261216git4975d8e19b48
- Track aurora-silicon/speakerguardd main at 4975d8e19b48 (#410 LR2 admittance in the
  current filter, #411 RT threads on E-cores, #407/#413 faster boot, #409 7.1 spatial
  default sink, #399 render/core parity).

* Tue Dec 15 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.79.20261215git5d2c141a63d4
- Track aurora-silicon/speakerguardd main at 5d2c141a63d4 (#405 self-check retry on lost streams, #403 internal speaker stream mutes).

* Tue Dec 15 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.78.20261215gitb7015fea25c3
- Track aurora-silicon/speakerguardd main at b7015fea25c3 (#404 ATSP startup gain fix).

* Sun Dec 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.77.20261213gite64f21f
- Track aurora-silicon/speakerguardd main at e64f21f41e55 (#361, #383, #393).

* Sun Dec 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.76.20261213gitc7c47c818ec2
- Refresh speakerguardd-v2 pin to aurora-silicon/speakerguardd c7c47c818e.

* Fri Dec 11 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.75.20261211gitb9a33b4ca07f
- Co-pin to speakerguardd main b9a33b4c: #374 (the first boot's upgrade without network), #384 (the microphone's lid watch follows the card after it comes back), #382 (speakers at the login screen, handed to the login and back; a speaker sink with no saved volume starts at 40 percent), #385 (a move during provisioning keeps the right user).

* Wed Dec 09 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.73.20261209gite86879fb4090
- Co-pin to speakerguardd main e86879fb: #376 (LSM2 thermal and model banks indexed by ChTuning, parity.json carried), #377 (AID49 playback rows: the K114s, MacBook Pro 14-inch M5 Pro OLED, gets v2 speakers by default), #375 (a mute or zero volume fades instead of cutting the output; voicing:volume carries the mute), CI-only #378.
- Require pipewire-speaker-graph >= 3: #375 sets the filter graph's soft-mute to false, which needs Aurora's PipeWire 1.6.11-1.aurora5 (Patch1015); with an older PipeWire the graph would still zero its input on mute and ring the voicing filters.

* Tue Dec 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.72.20261208gitb89f38e0f756
- Co-pin to speakerguardd main b89f38e0: #362 (install and enable ungated speakerguardd-v2-mic.service so built-in microphones and lid-close handling work on Macs whose speakers are held), #366 (pre-seat PipeWire refresh), #364 (aurora naming), #367 (standard Apple<chassis>Mic card discovery and hidden lpai PCM), #368 (per-channel polarity in voicing), #369 (tolerate pre-seat ALSA EACCES and reset failed helper), #373 (close speaker card control on card removal).

* Mon Dec 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.71.20261207gitc147e6f6b276
- Co-pin to speakerguardd main c147e6f6: #356 (one "<Mac> Speakers" sink, with 7.1.4 spatial audio behind it when the bound blob compiles), #342, #357, #354, #359, #204.

* Sun Dec 06 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.70.20261206git30876bef408c
- Co-pin to speakerguardd main 30876bef: #353 (the built-in microphone follows the lid's Internal Mic Jack: a closed lid takes it out of the input list), #301, #347, #350, #348, #345, #340, #338, #337, #336, #330, #332, #333, #331.

* Thu Dec 03 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.69.20261203git5144ca722ba0
- Co-pin to speakerguardd main 5144ca72: #269 (mux grant hold), #326/#327/#328 (7.1.4 spatial audio), #329 (macOS-style runtime device names and hidden raw mic array).

* Wed Dec 02 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.68.20261202gitc0b70bf32ae4
- Co-pin to speakerguardd main c0b70bf3: #325 (speaker protection graph on a dedicated PipeWire RT data loop), #324 (tuning manifest digests in refusal_key()), CI-only #319.

* Tue Dec 01 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.67.20261201gitaecce8f6f3e1
- Co-pin to speakerguardd main aecce8f6: #317 (runtime vendorfw lookup), #320/#321/#322 (derive lsm2 fills on Linux from the pinned IPSW and drop live macOS readback), J716 voicing/gate updates.

* Tue Dec 01 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.66.20261201gitb6ed8eccab66
- Co-pin to speakerguardd main b6ed8ecc: #308/#311/#314 (mic suppressor and NEON FFT), #309 (J813 AID42 playback rows), #313 (upgrade scratch lock ownership).

* Mon Nov 30 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.65.20261130git51a0d09f4b5b
- Co-pin to speakerguardd main 51a0d09f: #292 (six-lane LSID static release for K114/K116; speakers without playback rows stay held), #306 (band-0 gain lead law), #219 (K114c sense on the v2 path), #279, #300, #302, #303, #304, #305.

* Sat Nov 28 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.64.20261128gite0672aca6aa3
- Co-pin to speakerguardd main e0672aca: #294 (no fallback to the older speaker daemons), #299 (a boot run waits for the speaker card and the restore image), #295 (migration after the Stage 2 commit), #297, #283, #290, #285, #286, #275.

* Sat Nov 28 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.63.20261127git89b6e40e6dab
- speakerguardd v2 is the only speaker stack: stop installing the gate
  drop-ins for speakersafetyd.service and speakerguardd.service, whose
  daemons aurora-audio now obsoletes, and say so in the description.

* Fri Nov 27 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.62.20261127git89b6e40e6dab
- Rebuilt from speakerguardd main 89b6e40e. speakerguardd#270: the gate
  data carries the AID12 (J473, Mac mini M2) playback row, so the boot
  unit moves Mac mini M2 installs to v2.

* Thu Nov 26 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.61.20261126git7a1f538ca794
- Rebuilt from speakerguardd main 7a1f538c. speakerguardd#266 and #268:
  protected playback rows for AID37 (J713) and AID21 (J615) in the gate
  data, so aurora-speaker-upgrade's boot unit moves both Airs to v2;
  speakerguardd#265: provisioning runs after sound.target and polls at 25 ms.

* Wed Nov 25 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.2-0.60.20261125git4136af409161
- Rebuilt from speakerguardd main 4136af40. speakerguardd#262: the session
  helper links the amps by the graph's own channel counts, so ATSP Macs
  (M1/M2 minis, Airs, 13-inch Pros) drive their speakers under v2;
  speakerguardd#218: the self-check fails closed.

* Tue Nov 24 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.2-0.59.20261124git6c714e3b7db9
- Rebuilt from speakerguardd main 6c714e3b. speakerguardd#252: a new BuzzKill
  line starts shallower and released tracks that still cut are kept,
  with parity attestations for all four builds (AID2/6/12 now pass).

* Tue Nov 24 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.2-0.58.20261124gitb3aaa4a7c75f
- Rebuilt from speakerguardd main b3aaa4a7. speakerguardd#249: the BuzzKill
  rejection rings out at the analysis design's rate, with parity
  attestations for all four builds; the upgrader fixes of #250 and #251.

* Tue Nov 24 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.2-0.57.20261124git1008c7a4f210
- Rebuilt from speakerguardd main 1008c7a4 with aurora-speaker-upgrade
  (speakerguardd#248); the daemon and the voicing law are unchanged since
  8966bdd4.

* Tue Nov 24 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.2-0.56.20261124git8966bdd4f11d
- Rebuilt from speakerguardd main 8966bdd4 with aurora-speaker-upgrade
  (speakerguardd#246); the daemon is unchanged since 80b02063.

* Tue Nov 24 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.2-0.55.20261124git80b02063f3d8
- Rebuilt from speakerguardd main 80b02063 (speakerguardd#239 to #244):
  the self-check and provisioning bound their root reads of user-owned
  files (#239); the gate and the upgrade judge the playback record
  strictly and per unit (#240); a lone desktop amp's sense switches are
  named without a prefix (Mac mini M2, #243); the BuzzKill detector takes
  the installed unit's front end, with its quadrature matrix read only from
  the Mac's own tuning bundle (#244, supersedes #138). The macOS parity
  attestations are re-gated for all four builds; verdicts are unchanged.

* Mon Nov 23 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.2-0.54.20261123git9b7285c420a7
- Rebuilt from speakerguardd main 9b7285c4: the machine description is
  built from the Mac's own capabilities (device tree, running card, its
  tuning bundle) and the card is the one bound to the device tree's sound
  node (speakerguardd#229); the voicing tables are keyed by the bundle's
  speaker identity, not the board (#231); a Mac's bundle on a by-vendor
  database with no known speaker ID is refused and stays muted (#232); a
  self-check record is current only for this board and audio stack (#234);
  the gate, provisioning and self-check take the speaker card only once
  ALSA registered it, which fixes the legacy answer at an early boot, and
  a registered card whose controls cannot be read starts neither stack, so
  the kernel's floor holds where speakersafetyd used to start (#236); the
  operating-point match holds to the gain control's own dB step (#200).
- Four-lane LSID companions release on their static model (#228), but the
  gate and provisioning run that release only on a speaker whose protected
  playback rows (a loud step and a thermal ramp) are on record in
  gate.json; the J713 (AID37) and J813 (AID42) have none yet and stay
  muted, as before (#238).
- aurora-platform-core installs v2 with its units enabled: the gate starts
  it on a v2-only kernel wherever the records qualify, and on a dual kernel
  once aurora-speaker-upgrade has switched the Mac.
- %%check also runs upstream's test_wiring.py and test_session.py.

* Sat Nov 21 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.2-0.53.20261121git29263b5cfa8d
- Rebuilt from speakerguardd main 29263b5c: the self-check refuses V/I
  sense that a bit-clock misframe corrupts, where idle noise reads near
  full scale (speakerguardd#225); a passing self-check is bound to the
  speaker card's device-tree node and the sound modules' build IDs, so a
  changed audio stack runs the switch test again (#226). v2 stays a
  preview and opt-in.

* Fri Nov 20 2026 Diljit Singh <hey@djdev.me> - 1.0.0~alpha.2-0.52.20261120gitf573f6054011
- Rebuilt from speakerguardd main f573f605: a speaker transport without
  V/I sense is proven for one amp, the M4 Mac mini's (speakerguardd#212);
  the supervisor and session start no refused stream and take one grant
  per graph change (#202); provisioning at the first seat0 login counts a
  unit its own wants link starts as enabled (#215; Fedora enables through
  presets and keeps its behaviour); the supervisor unit applies the kernel
  interface itself, without aurora-speaker-upgrade's drop-in (#205).

* Fri Nov 20 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.2-0.51.20261120gitdafc508877e3
- speakerguardd 1.0.0-alpha.2 (dafc5088), the first release from main now
  that v2 is speakerguardd's main line: the voicing chain stops after a long
  exact silence (speakerguardd#171) and the speaker path idles while nothing
  plays (#176); power-only amplifier models are refused only with the power
  axis (#179); a J815 session fixture (#187); the gate answers at once when
  the device tree describes no speaker card (#194); the J815 graph carries
  the #176 hold sink (#199).

* Tue Nov 17 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.49.20261117gitbbd9ed30ac43
- Release candidate 9 (speakerguardd#144): v2 is no longer labelled a
  preview; aurora-speaker-upgrade switches without the preview
  confirmation (--i-understand-preview is still accepted, no effect).
  Still opt-in: nothing here enables the upgrade unit.
- speakerguardd#186: /etc/speakerguardd keeps mode 0755 (provisioning
  repairs a 0700 directory), so the seat user's session reads
  speakerguardd.conf after a switch.
- speakerguardd#189, #190: provision.json and provision.bind are root
  only (0600); provisioning says why a seat user's session gets no graph.
- speakerguardd#191: aurora-speaker-tuning compile --unit-id-file.
- speakerguardd#192: spp3 and the LV2 plugin model the drive the
  supervisor asks for over the engine page, and acknowledge it.

* Fri Nov 13 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.48.20261113git04169c447065
- speakerguardd#168: speaker startup robustness: the session selects the
  Secondary speaker route before provisioning, the self-check requires every
  configured graph node before its silent pilots, and the supervisor enables
  and verifies V/I sense before granting protection.
- speakerguardd#169, #175: the supervisor can offer the LSID sense source and
  the LV2 plugin binds the unit's LSID companion to it. No Mac here has that
  companion, so it stays muted and runtime is unchanged.
- speakerguardd#173: parity.json re-attested to voicing law a8c2a491; renders
  byte-identical, protection limits and tolerance unchanged.

* Fri Nov 13 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.47.20261113git26b88eac71bf
- speakerguardd#158: the T6050 AOP audio transport (same driver
  configuration as the T8142).
- speakerguardd#159: aurora-speaker-upgrade goes on to route 3 after an
  unknown speaker ID.

* Thu Nov 12 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.46.20261112git836a0efa19fc
- Require pipewire-speaker-graph >= 2 (Aurora's PipeWire): with Fedora's,
  a repeated volume or mute update made PipeWire apply the volume a second
  time in software on top of the voicing control.

* Thu Nov 12 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.45.20261112git836a0efa19fc
- speakerguardd#167: a capture of the amps' sink is unlinked until the
  grant, so nothing wakes the sink before it; grants that a fault ends
  within 2 s are spaced out from the second one in a row (250 ms up to
  4 s); a late helper-liveness check vouches for up to 250 ms (12 ms
  before), a dead helper still counts at once.

* Thu Nov 12 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.44.20261112git26db27188637
- speakerguardd#165: the session parity attestations are regenerated at the
  current voicing law, so `speakerguardd-selfcheck verify` accepts the
  shipped tunings again (dda9784b refused every Mac after #157 changed
  law-hashed files). No verdict changes.
- speakerguardd#166: verify gates every tuning at volume sliders 0.7, 0.46
  and 0.25.

* Thu Nov 12 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.43.20261112gitdda9784b09bc
- speakerguardd#163: speakerguardd-provision session-stop and
  session-start (bounded: 15 s after SIGTERM, then SIGKILL); the graph
  refresh and the revert restart the session through them instead of
  try-restart. Also speakerguardd#157 (lsm2 fill from the owner's own
  collection), #164 (spp3 reports whether the closed-loop temperature
  is current) and #161 (the J713's speaker service PCMs open at their own
  width).

* Thu Nov 12 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.42.20261112gitd2bc197249b4
- speakerguardd#162: the gate reads the kernel's interface only from the
  speaker card and waits for it, whatever order the cards register in
  (a J616s on 7.3.0-33 registered the jack card 2 s before the speaker
  card); tests for the card order. v2 stays a preview and opt-in.

* Wed Nov 11 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.41.20261111gitea73fdf0eebc
- Release candidate 8.8 (speakerguardd#153-#156 on top of RC8.7): the
  speakers' volume is kept across graph restarts and a first start begins
  at 30 % instead of 100 %; the first start after the switch test no
  longer waits 60 s; lsm2 applies MaxTemperatureAttenuation as macOS does.
  v2 stays a preview and opt-in.

* Wed Nov 11 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.40.20261111git24451b6f817d
- Release candidate 8.7 (speakerguardd#149): with nothing playing the
  speaker path powers down (amps and sense unlinked, both PCMs closed, the
  grant given back), as macOS does: about 1 W less at idle on a MacBook Air
  M2, 0.4 W on a MacBook Pro M1 Pro. The stream that wakes the speakers
  loses nothing: its first frames are held until the amps play, then
  played in order. The self-check's graph step accounts for the sink
  starting again with each first stream. v2 stays a preview and opt-in.

* Tue Nov 10 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.39.20261110gitd69f0115edc1
- Release candidate 8.6, a bug-fix release (speakerguardd#151, #152,
  #148): after a system sleep the supervisor waits for the engine to beat
  steadily before granting, and the first grant rides out the sink's
  reopen, so the speakers no longer go silent until a restart after a
  resume (M1 Pro); the supervisor's hang watch tells a frozen process
  from a hung loop and no longer restarts it after a freeze with the
  clocks running; 'run' checks that v2 really holds the speakers before
  saying there is nothing to do. Also #108, #109 (finding the MCA and the
  speaker card) and #150 (no CPU frequency floor for the pollers). v2
  stays a preview and opt-in.

* Tue Nov 10 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.38.20261110gitf3ceaa2d768a
- Release candidate 8.5, a bug-fix release (speakerguardd#145, #146):
  --check on a Mac that speakerguardd v2 already protects no longer takes
  the speakers from it (it left them at the kernel floor until a reboot),
  and a same-boot --revert lets the session open the speaker before it
  starts the legacy daemon (speakersafetyd could fail to open the sense
  PCM and restart). v2 stays a preview and opt-in.

* Mon Nov 09 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.37.20261109gitff88f9f98070
- Release candidate 8.4 (speakerguardd#143): the supervisor's own hang
  watch no longer counts a system sleep, so a sleep entered without the
  sleep unit (a direct write to /sys/power/state) cannot get it killed at
  the thaw; systemd's watchdog stays as a 10 minute last resort. Also the
  voicing parity updates merged since 8.3.

* Mon Nov 09 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.36.20261109gita561b6fbcf59
- Release candidate 8.3 (speakerguardd#142): before any switch,
  aurora-speaker-upgrade says that speakerguardd v2 is a preview, asks for
  confirmation in a terminal, and needs --i-understand-preview when it runs
  without one (otherwise exit 2, nothing changed).

* Mon Nov 09 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.35.20261109git65064d88a201
- Release candidate 8.2 (speakerguardd#134): a switch in the running boot
  grants at once (the upgrade's umask no longer makes v2's /run graph state
  unreadable to the seat user, which left the speakers silent until a
  reboot); the MacBook Neo's speaker PCM wakes on period interrupts (#133);
  voicing parity #129/#135.

* Mon Nov 09 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.34.20261109git416b1f513b9d
- Release candidate 8.1 (speakerguardd#131): the legacy units' gate runs
  privileged (speakersafetyd is a DynamicUser and could not read the upgrade's
  root-only setting, so a switched Mac started speakersafetyd, which held the
  sense PCM v2 needs: no speakers until reboot); a switched Mac gets the older
  daemons only on a stable refusal; --revert starts only the sense PCM's own
  unit; --check works on dual-interface kernels before the first switch.

* Mon Nov 09 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1.0.0~alpha.1-0.33.20261109gitf4bb2fdb4406
- Release candidate 8, back as an opt-in package: nothing in the default
  install pulls it, and on every kernel the gate keeps speakersafetyd in charge
  until aurora-speaker-upgrade has switched this Mac (it ships disabled).
- Dual-interface kernels (linux 98cb6a86): the gate reads "Speaker Protection
  Interface" (speakerguardd#117).
- speakerguardd-selfcheck verify: refuses tunings v2 renders unlike macOS
  (per-AID parity attestation, installed as parity.json) and boot-time graph
  xruns; the speaker sink wakes on period interrupts (#114).
- Parity: mstk algorithm-0 band-zero rate (#113), ToneMeister version-0
  peaks (#116), BuzzKill tracker (#120); per-macOS-release attestation
  blocks 25C56, 25G83 and 26A428 (#121).
- Dual-interface lease: the supervisor writes the interface at start, the
  switch test switches it, --revert hands the session back to the
  distribution's speaker graph (#123).
- Every graph sink is held at the PCM rate (a 44.1 kHz client during a
  re-grant no longer wedges the speakers) and the LV2 protect stage takes
  in-place ports (#121). The upgrade tool's boot unit records a refusal
  instead of retrying it every boot (#125).

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.31.20261108git5104994eda35
- Move to 5104994eda35 (Plan A release candidate 7): RC6b plus speakerguardd#101 (the
  protect input is an internal sink) and #106 (the speaker card's raw PCMs stay out of
  the desktop's device lists; pro-audio is off on the speaker card) and #107 (the amps
  and the sense form one internal link group, so wpctl lists them only under the
  protection graph). Desktops now list one built-in speaker output and one
  microphone, like macOS. No DSP, limit or volume-law change.
- Require aurora-audio >= 4.1-11: without its keep-profile rule a Mac with a headphone
  jack drops the built-in card to "off" when nothing is plugged in.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.30.20261108gitbc52fc66f51f
- Move to bc52fc66f51f (Plan A release candidate 6b): RC6 plus speakerguardd#102, the
  self-check's silent switch test runs after login in the new
  speakerguardd-v2-switchtest.service. Before login only the binding and the cheap checks
  run, so the first boot after a kernel change no longer holds the login screen for the
  switch test (J616s 11.7 s -> 0.7 s). Every session's PipeWire and WirePlumber wait for
  the test (a few seconds), which now takes 7 coded captures instead of 13; the speakers
  come up when it passes.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.29.20261108git20f6c3d8269d
- Move to 20f6c3d8269d (Plan A release candidate 6): RC5b plus the source-OS-selected
  multiband compressor band-zero law (the Neo's AID44 compressor now matches macOS) and
  Apple's speaker volume law: the voicing graph's volume dB follows the macOS HAL curve
  over the range the Mac's own tuning bundle states, so slider x% plays at the level macOS
  plays at x%. Slider 100% and the protection limits are unchanged.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.28.20261108gita60c29697ec2
- Move to a60c29697ec2 (Plan A release candidate 5b): RC5 plus speakerguardd#100, the
  regrant click fix: the sgv2 LV2 plugin mutes the program while the speakers are withdrawn
  and ramps it in after a grant. No DSP or trim change. The packaged files are unchanged.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.27.20261108git612408731383
- Move to 612408731383 (speakerguardd#99, Plan A release candidate 5): RC4b plus the ToneMeister
  Butterworth shelves in the unit's Float32 order (tmst row 13 exact) and the VirtualBass Float32
  crossover per object; trims re-derived: j413 woofers -0.043 dB, all others none. The packaged files are unchanged.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.26.20261108git7234e7015477
- Move to 7234e7015477 (speakerguardd#98, Plan A release candidate 4b): RC4 with the trims re-derived
  against the macOS chain each Mac actually runs (the M1 Pro's speaker-ID strip, the M2's LowFlow
  property strip): j316s none, j413 woofers -0.041 dB, j616s and j700 none. The packaged files are unchanged.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.25.20261108gita8bba4d0366e
- Move to a8bba4d0366e (speakerguardd#98, Plan A release candidate 4): ToneMeister peaks in the
  unit's Float32 order, the J700 first-grant heartbeat handoff, Norm algorithm 1 exact;
  trims j316s -0.097 dB, j413 woofers -0.884 dB, j616s and j700 none. The packaged files are unchanged.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.24.20261108git44a479d80e0e
- Move to 44a479d80e0e (speakerguardd#96, Plan A release candidate 3): ToneMeister fused
  cascade, ControlFreak slow release, lsid build, automatic board qualification; trims unchanged
  (j316s -0.097 dB, j413 woofers -0.883 dB, j616s and j700 none). The packaged files are unchanged.
- The provisioning, seat and self-check units now run under the gate's prepare mode.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.23.20261108git5828fe9db811
- Move to 5828fe9db811 (speakerguardd#95, Plan A release candidate 2): RC1 plus VirtualBass mono
  width, Norm algorithm 1 and ToneMeister type 17 (0 refusals, 0 stubs on every AID); trims unchanged
  (j316s -0.097 dB, j413 woofers -0.883 dB, j616s and j700 none). The packaged files are unchanged.

* Sun Nov 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.22.20261108git6506f3be5280
- Move to 6506f3be5280 (speakerguardd#94, Plan A release candidate 1): Comp, LowFlow, ControlFreak,
  Norm and VirtualBass laws at macOS parity; interim never-louder trims from the RC scans
  (j316s -0.097 dB, j413 woofers -0.883 dB, j616s and j700 none). The packaged files are unchanged.

* Sat Nov 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.21.20261107git4d6273225e0d
- Move to 4d6273225e0d (speakerguardd#92). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, lsm2, atsp; spp3: J316s, J413, J616s; lsm2: J700; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Sat Nov 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.16.20261107git6858b0c8896e
- Move to 6858b0c8896e (speakerguardd#91). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, lsm2, atsp; spp3: J316s, J413, J616s; lsm2: J700; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Sat Nov 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.15.20261107git105f503083db
- Move to 105f503083db (speakerguardd#65, #83, #88, #89, #90). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, lsm2, atsp; spp3: J316s, J413, J616s; lsm2: J700; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Sat Nov 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.14.20261107gitf5b6933fd677
- Move to f5b6933fd677 (speakerguardd#87). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, atsp; spp3: J316s, J413, J616s; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Sat Nov 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.13.20261107git6d13c704202e
- Move to 6d13c704202e (speakerguardd#77, #79, #80, #84, #85). Installs speakerguardd-sleep.service (new upstream).
- Fleet gate data (gate.json, upstream's): units at parity: spp3, atsp; spp3: J316s, J413, J616s; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Fri Nov 06 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.12.20261106git403b362efd09
- Move to 403b362efd09 (no merged pull requests). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, atsp; spp3: J316s, J413, J616s; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Fri Nov 06 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.11.20261106gitdfa9cc97023e
- Move to dfa9cc97023e (no merged pull requests). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, atsp; every board.

* Fri Nov 06 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.10.20261106gitfc227db69716
- Move to fc227db69716 (speakerguardd#74). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, atsp; spp3: J316s, J413, J616s; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Fri Nov 06 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.9.20261106git3fb558de1589
- Move to 3fb558de1589 (speakerguardd#73). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, atsp; spp3: J316s, J413, J616s; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Thu Nov 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.8.20261105git3b79d29fc800
- Move to 3b79d29fc800 (speakerguardd#72). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, atsp; spp3: J316s, J413, J616s; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Thu Nov 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.7.20261105git4b58a18fa69c
- Move to 4b58a18fa69c (speakerguardd#63, #64, #66, #67, #69, #70, #71). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, atsp; spp3: J316s, J413, J616s; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Thu Nov 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.6.20261105git64b4e2e7e084
- Move to 64b4e2e7e084 (speakerguardd#60, #61). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, atsp; spp3: J316s, J413, J616s; atsp: J274, J293, J313, J375C, J375D, J473, J474s, J475C, J475D, J493.

* Thu Nov 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.5.20261105git8d45c2a4d981
- Move to 8d45c2a4d981 (speakerguardd#58, #59). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3; spp3: J316s, J413, J616s.

* Thu Nov 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.4.20261105giteffddd1826a2
- Move to effddd1826a2 (speakerguardd#55, #56). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, lsm2; spp3: J316s, J413, J616s; lsm2: J700.

* Thu Nov 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.3.20261105git3d6dca349dfe
- Move to 3d6dca349dfe (speakerguardd#51, #52, #53, #54). The packaged files are unchanged.
- Fleet gate data (gate.json, upstream's): units at parity: spp3, lsm2; spp3: J316s, J413, J616s; lsm2: J700.

* Thu Nov 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.2.20261105gita3c66c51e70c
- Move to a3c66c51e70c (speakerguardd#48, #45, #49 and #50). Every per-board value is
  derived from the Mac's device tree and tuning at run time; machines.json
  is gone and is no longer installed, and gate.json carries the qualified
  boards per protection unit (spp3: J316s, J413, J616s).
- The self-check unit no longer takes --machines; the v2 units read their
  configuration optionally, so a board or kernel the gate skips is skipped
  cleanly instead of failing at every boot and login.
- test_provision.py passes when %%check runs as root and without
  /usr/bin/env (speakerguardd#50).
- aurora-speaker-tuning reads the installer's macOS 27 manifest fields
  (speakerguardd#49).

* Thu Nov 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.1.20261105gitebab1e0f7c4e
- Move to ebab1e0f7c4e (speakerguardd#44): automatic provisioning at boot
  (the tuning compiled and bound to board, kernel, bundle and macOS build;
  the seat user resolved by name; the configuration and the speaker graph),
  and the fleet gate, upstream's program with upstream's data.
- Install everywhere, gate by board: aurora-platform and aurora-audio
  require this package beside speakersafetyd and speakerguardd 0.1, its
  units are enabled by preset, and the gate (ExecCondition of both stacks)
  starts v2 on a gated board whose kernel has the v2 interface and the
  older daemons everywhere else. The replace-legacy opt-in is gone; rollback
  is booting a kernel without the v2 interface.
- Run upstream's test_provision.py in %%check.

* Thu Nov 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.1.20261105git3c18a3527055
- Move to the integrated v2 tree (ebab1e0f7c4e: speakerguardd#41, #42 and
  #43). Under #42 a derivable board never falls back to a hand map. Under
  #43 the closed loop relaxes only on a board proven for it (the J616s
  family) and runs capped elsewhere.: the
  engine with spp3 at parity, the supervisor, the session helper and the
  first-boot wiring self-check.
- Ship speakerguardd-v2-selfcheck.service as a hard prerequisite of the
  supervisor (Requires= and After=), and the session helper as a user unit.
- Build upstream's SELinux policy module (packaging/selinux), with this
  package's file contexts, now also for /var/lib/speakerguardd.
- The opt-in's units start only on a board that qualified on 1.0 (J616s, J316s, J413);
  elsewhere the journal says why and the kernel's safe level holds.

* Wed Nov 04 2026 Ryan Murray <ryan@aurorasilicon.org> - 1.0.0~alpha.1-0.1.20261104gitf06b9697e648
- Initial preview package of speakerguardd 1.0 (the v2 branch at
  f06b9697e648): the supervisor, the sgv2 LV2 bundle and the
  aurora-speaker-tuning reader, with its own SELinux policy module.
- It installs beside speakerguardd 0.1 and speakersafetyd and enables
  nothing; speakerguardd-v2-replace-legacy is the opt-in switch, with no
  Obsoletes or Provides, so dnf never picks it on its own.
