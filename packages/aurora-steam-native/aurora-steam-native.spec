# Aurora's Steam: the aurora-steam-native launcher for Valve's native ARM64
# Linux client, plus `steam` so that `dnf install steam` installs it. Valve's
# client is downloaded per user on the first start; nothing from Valve ships.
%global commit 7bec4f582d95d266be343339aa74dc8735aa16d0
%global lib %{_libexecdir}/aurora-steam-native
Name: aurora-steam-native
Version: 0
Release: 17.git7bec4f5%{?dist}
Summary: Valve's native ARM64 Steam client in a 4 KiB page process tree
License: MIT
URL: https://github.com/aurora-silicon/aurora-steam-native
Source0: aurora-steam-native-%{commit}.tar.gz
Source1: steam
Source2: steam.desktop
Source3: aurora-play
Source4: proton-env
Source5: test-play.py
Source6: test-installer.py
Source7: prepare-proton
Patch0: native-proton.patch
ExclusiveArch: aarch64
BuildRequires: gcc make pkgconf-pkg-config binutils
BuildRequires: pkgconfig(libavcodec) pkgconfig(libavutil) pkgconfig(libva) pkgconfig(gbm)
BuildRequires: python3 desktop-file-utils
Requires: aurora-userpages
Requires: python3
# Optional: Steam and Play prepare it only when it is installed (~620 MiB
# download and ~2 GiB per user on first launch).
Recommends: aurora-proton
# Remote Play needs FFmpeg's native VA-API H.264 decoder.
Recommends: aurora-avd-codecs
Requires: python3-gobject gtk4 libadwaita
# Steam's UI modules link against GTK 2 and OpenAL (vgui2_s.so -> libopenal.so.1).
Requires: gtk2
Requires: openal-soft
# Valve's runtime carries libibus and lsof for x86 only; the ARM64 client takes
# them from the host (steamwebhelper links libibus-1.0.so.5, the client runs
# lsof for its web UI transport).
Requires: ibus-libs
Requires: lsof
# flock(1) holds the Aurora Proton use lease for a Steam or Play session.
Requires: util-linux-core
# x86 Linux titles run through FEX; their GPU driver is the guest Mesa.
Requires: fex-emu
Recommends: fex-emu-thunks
Recommends: mesa-aurora-fex-guest
Recommends: mesa-vulkan-drivers
# Aurora Play
Recommends: mangohud
Recommends: libnotify

%description
Starts Valve's native ARM64 Linux Steam client through `userpages 4k`, so
Steam, its runtime, Proton, FEX and the games it starts get the 4 KiB pages
they assume on Aurora's 16 KiB page kernels. Includes Aurora Play, a small
launcher for the installed games.

%package -n steam
Summary: Steam for Aurora (native ARM64 client)
Requires: %{name} = %{version}-%{release}
# `steam` registers each process Steam tracks for a game with GameMode (an
# inotify watcher on the client's gameprocess_log.txt, busctl from systemd);
# aurora-gamemode brings gamemoded and Aurora's settings.
# AURORA_STEAM_GAMEMODE=0 turns it off.
Recommends: aurora-gamemode

%description -n steam
`steam` for Aurora on Apple Silicon. The first start installs Valve's native
ARM64 Linux client for the current user from Valve's CDN, checked against
Valve's manifest, then starts it in a 4 KiB page process tree. The kernel
must not be booted with user4k=off.
Games it starts run under GameMode when gamemoded is available; set
AURORA_STEAM_GAMEMODE=0 in the environment to start them without it.

%prep
%autosetup -p1 -n aurora-steam-native-%{commit}
find . -name __pycache__ -prune -exec rm -rf {} +
sed -e 's,@LIBDIR@,%{lib},' -e 's,@USERPAGES@,%{_bindir}/userpages,' \
    -e 's|@USER4K_HINT@|remove user4k=off with sudo grubby --update-kernel=ALL --remove-args=user4k=off and reboot|' %{SOURCE1} > steam
sed 's|@LIBDIR@|%{lib}|g' %{SOURCE3} > aurora-play
sed 's|@PROTON@|%{_datadir}/aurora-proton/current|g' %{SOURCE7} > prepare-proton

%build
%make_build -C remote-play
%make_build -C shader-cache

%install
# Keep the backend's system library path ahead of Steam's bundled FFmpeg.
# Permit only the standard-directory warning from check-rpaths.
export QA_RPATHS=0x0001
make -C remote-play install DESTDIR=%{buildroot} libexecdir=%{lib}/libexec
make -C shader-cache install DESTDIR=%{buildroot} libexecdir=%{lib}/libexec
install -Dm755 install-steam-arm64.py %{buildroot}%{lib}/install-steam-arm64.py
install -Dm755 bin/steam-native4k %{buildroot}%{lib}/bin/steam-native4k
install -Dm755 bin/aurora-play %{buildroot}%{lib}/bin/aurora-play
install -Dm755 bin/aurora-fex-vk %{buildroot}%{lib}/bin/aurora-fex-vk
install -Dm755 bin/aurora-core-pin %{buildroot}%{lib}/bin/aurora-core-pin
install -Dm755 libexec/steam-native4k-launch-loop.sh %{buildroot}%{lib}/libexec/steam-native4k-launch-loop.sh
install -Dm755 libexec/aurora-core-pinner %{buildroot}%{lib}/libexec/aurora-core-pinner
# The installer copies these next to itself when it sets up a user.
install -Dm644 share/applications/steam-native-arm64.desktop %{buildroot}%{lib}/share/applications/steam-native-arm64.desktop
install -Dm644 share/applications/org.aurorasilicon.Play.desktop %{buildroot}%{lib}/share/applications/org.aurorasilicon.Play.desktop
install -Dm644 share/icons/hicolor/scalable/apps/org.aurorasilicon.Play.svg %{buildroot}%{lib}/share/icons/hicolor/scalable/apps/org.aurorasilicon.Play.svg
install -Dm755 steam %{buildroot}%{_bindir}/steam
mkdir -p %{buildroot}%{_bindir}
install -Dm755 aurora-play %{buildroot}%{_bindir}/aurora-play
ln -s ../libexec/aurora-steam-native/bin/aurora-fex-vk %{buildroot}%{_bindir}/aurora-fex-vk
ln -s ../libexec/aurora-steam-native/bin/aurora-core-pin %{buildroot}%{_bindir}/aurora-core-pin
install -Dm644 %{SOURCE4} %{buildroot}%{lib}/proton-env
install -Dm755 prepare-proton %{buildroot}%{lib}/prepare-proton
install -Dm644 %{SOURCE2} %{buildroot}%{_datadir}/applications/steam.desktop
install -Dm644 share/applications/org.aurorasilicon.Play.desktop %{buildroot}%{_datadir}/applications/org.aurorasilicon.Play.desktop
install -Dm644 share/icons/hicolor/scalable/apps/org.aurorasilicon.Play.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/org.aurorasilicon.Play.svg

%check
make -C remote-play check
make -C shader-cache check
test -x %{buildroot}%{lib}/libexec/remote-play.so
test -x %{buildroot}%{lib}/libexec/steam-shader-cache.so
readelf -d %{buildroot}%{lib}/libexec/remote-play-va.so | grep '(RPATH)' | grep -F '[%{_libdir}/ffmpeg:%{_libdir}]'
desktop-file-validate %{buildroot}%{_datadir}/applications/steam.desktop
desktop-file-validate %{buildroot}%{_datadir}/applications/org.aurorasilicon.Play.desktop
bash -n %{buildroot}%{_bindir}/steam
for f in %{buildroot}%{_bindir}/steam %{buildroot}%{_bindir}/aurora-play %{buildroot}%{lib}/prepare-proton; do
  bash -n "$f"
  if grep -n '@[A-Z0-9_]*@' "$f"; then exit 1; fi
done
bash -n %{buildroot}%{lib}/proton-env
grep -q '^userpages=${AURORA_USERPAGES_LAUNCHER:-%{_bindir}/userpages}$' %{buildroot}%{_bindir}/steam
grep -q '^lib=%{lib}$' %{buildroot}%{_bindir}/steam
for t in tests/test-steam-native4k-launch-env.py tests/test-offline-installer.py tests/test-steam-helper-modes.py tests/test-aurora-play-settings.py tests/test-aurora-core-pinner.py tests/test-aurora-fex-vk.py tests/test-steam-default-proton.py; do
  python3 -I "$t"
done
test -x %{buildroot}%{_bindir}/aurora-fex-vk
test -x %{buildroot}%{_bindir}/aurora-core-pin
%{buildroot}%{_bindir}/aurora-fex-vk --help >/dev/null
%{buildroot}%{_bindir}/aurora-core-pin --help >/dev/null
python3 %{SOURCE5} bin/aurora-play
python3 %{SOURCE6} install-steam-arm64.py

%files
%license LICENSES/MIT.txt
%doc README.md docs/fex-vulkan-thunks.md docs/heterogeneous-core-pinner.md
%{lib}/
%{_bindir}/aurora-play
%{_bindir}/aurora-fex-vk
%{_bindir}/aurora-core-pin
%{_datadir}/applications/org.aurorasilicon.Play.desktop
%{_datadir}/icons/hicolor/scalable/apps/org.aurorasilicon.Play.svg

%files -n steam
%{_bindir}/steam
%{_datadir}/applications/steam.desktop

%changelog
* Mon Dec 21 2026 DjDeveloperr <hey@djdev.me> - 0-17.git7bec4f5
- Use Aurora Proton for Windows games unless another tool is chosen in Steam.
- Link the x86 Steam SDK directories before each start, for native x86 games.
- Start host programs such as xdg-open without the client's libraries.
- Give Steam the caller's umask and cut its console log to 8 MiB at each start.

* Sun Dec 20 2026 DjDeveloperr <hey@djdev.me> - 0-16.git048670c
- Restore executable shader helpers on existing Steam installations.

* Sun Dec 20 2026 DjDeveloperr <hey@djdev.me> - 0-15.git3c5f21f
- Enable Steam Vulkan shader pre-caching for Borealis and preserve runtime symlinks.

* Sat Dec 19 2026 DjDeveloperr <hey@djdev.me> - 0-14.gitb7ab8f1
- Ship the native Remote Play H.264 adapter for Apple AVD.

* Sat Dec 19 2026 DjDeveloperr <hey@djdev.me> - 0-13.git44e9365
- Align the shared source with aurora-proton's GE-Proton11-9 ntdll patches.

* Sat Dec 19 2026 DjDeveloperr <hey@djdev.me> - 0-12.git88e471c
- Refresh aurora-steam-native pin to aurora-silicon/aurora-steam-native 88e471cfc8
  (PRs #58-#60: Debian ICD support in aurora-fex-vk, win32u Vulkan VR NULL
  guard patch for aurora-proton, and ~/.steam/bin32/bin64 + arm64 overlay layer
  registration in steam-native4k).

* Sat Dec 19 2026 DjDeveloperr <hey@djdev.me> - 0-11.gite5b26ca
- Refresh aurora-steam-native pin to aurora-silicon/aurora-steam-native e5b26cafd8
  (PRs #53-#57: aurora-fex-vk, aurora-core-pin/aurora-core-pinner, Apple Silicon
  UMA/SLR4/Proton launch defaults, and updated Borealis vkd3d-desc-gather patch).
- Install aurora-fex-vk, aurora-core-pin, and aurora-core-pinner, expose
  aurora-fex-vk and aurora-core-pin on PATH, and run their upstream test suites in %%check.

* Tue Dec 15 2026 Ryan Murray <ryan@aurorasilicon.org> - 0-10.git5f0eff1
- Refresh aurora-steam-native pin to aurora-silicon/aurora-steam-native 5f0eff14ef (stable linuxarm64 default and sdk64 check).

* Sun Dec 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 0-9.git911fe1f
- Track aurora-silicon/aurora-steam-native main at 911fe1fc5b4a (#45).

* Sun Dec 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 0-8.gitd435b60
- Refresh aurora-steam-native pin to aurora-silicon/aurora-steam-native d435b60da6.

* Sat Dec 05 2026 Ryan Murray <ryan@aurorasilicon.org> - 0-6.git9054e3a
- The kernel offers 4 KiB process pages by default; the hint now names
  user4k=off as the thing to remove.

* Sun Nov 29 2026 Aurora Silicon <hey@djdev.me> - 0-5.git9054e3a
- Prepare a writable native Aurora Proton tool when aurora-proton is installed
  (Recommends, not Requires), retain owner compatibility-tool overrides and
  settings, and discover native tools in Play. If preparation fails, Steam and
  Play still start, without the tool.
- Require Play's actual GTK dependencies; offer Stats only with native MangoHud.

* Wed Nov 25 2026 Ryan Murray <ryan@aurorasilicon.org> - 0-4.git9054e3a
- Refresh to aurora-steam-native 9054e3a1.

* Fri Nov 20 2026 Ryan Murray <ryan@aurorasilicon.org> - 0-3.gitc06f610
- `steam` runs games under GameMode: a watcher follows the client's
  logs/gameprocess_log.txt through inotify and registers every PID Steam
  tracks for a game with gamemoded (RegisterGameByPID), so GameMode is on
  only while a game runs. Recommends aurora-gamemode.
  AURORA_STEAM_GAMEMODE=0 turns it off.

* Thu Nov 19 2026 Ryan Murray <ryan@aurorasilicon.org> - 0-2.gitc06f610
- Require ibus-libs and lsof: the native client needs libibus-1.0.so.5 for
  steamwebhelper and lsof for its web UI transport, and Valve's runtime
  carries them for x86 only (aurora-silicon/aurora-steam-native#13).

* Tue Nov 03 2026 Ryan Murray <ryan@aurorasilicon.org> - 0-1.gitc06f610
- Package aurora-steam-native at c06f610 and ship `steam`, which installs
  Valve's native ARM64 client per user and starts it in a 4 KiB page tree.
