# aurora-builder: x86_64
# x86_64 and i686 builds of the Aurora Mesa for x86 programs run by FEX.
# Keep commit, Version and Release identical to packages/mesa-aurora (and to
# sources.json): the guest driver must match the host driver and the kernel
# UAPI it speaks. tests/test_specs.py checks this.
#
# A host Mesa built from another recipe can be matched instead, without editing
# this file, e.g. for Fedora's mesa.spec line:
#   rpmbuild --define 'commit <40-hex>' --define 'host_epoch 0' \
#            --define 'host_version 26.3.0~devel' \
#            --define 'host_release 0.12.aurora.borealis.<12-hex>%%{?dist}' ...
# Both lines provide mesa-dri-drivers and mesa-vulkan-drivers at their own
# version-release, which is what this package requires.
%{!?commit:%global commit 9455bd7ec5649f01ac82e28694f0dd30cd99576e}
%{!?host_version:%global host_version 27.0.0}
%{!?host_release:%global host_release 18%{?dist}.aurora}
%{!?host_epoch:%global host_epoch 1}
%global debug_package %{nil}
# Fedora's x86_64 build flags carry -m64 and would turn the i686 build into a
# second x86_64 one; meson's release buildtype sets the optimisation instead.
%undefine _auto_set_build_flags
%global __strip /bin/true
%global __brp_strip %{nil}
%global __brp_strip_static_archive %{nil}
%global __brp_strip_comment_note %{nil}
%global __brp_strip_lto %{nil}
%global _binaries_in_noarch_packages_terminate_build 0
%global __requires_exclude_from ^/usr/share/guestos/
%global __provides_exclude_from ^/usr/share/guestos/
%global layer /usr/share/guestos/aurora-fex-mesa-layer
Name: mesa-aurora-fex-guest
Epoch: %{host_epoch}
Version: %{host_version}
Release: %{host_release}
Summary: Aurora Mesa (x86_64 and i686) as the FEX guest graphics provider
License: MIT
URL: https://github.com/aurora-silicon/mesa
Source0: mesa-aurora-fex-guest-%{commit}.tar.gz
Source1: aurora-fex-mesa.service
Source2: 80-aurora-fex-mesa.preset
# The payload is x86 code for an aarch64 host: it is built on an x86_64 builder
# (Fedora multilib for i686) and shipped as noarch with automatic dependencies off.
#
# The drivers link neither LLVM nor SPIRV-Tools, as in mesa-aurora. They load
# inside the guest rootfs, whose LLVM is whatever its Fedora release ships (the
# Neo's carries LLVM 23, Fedora 44 builds against LLVM 22): a driver linked to
# the builder's libLLVM.so.N fails to load there, leaving the game without a GPU
# driver. lm_sensors and libunwind are off for the same reason. LLVM is needed
# only to precompile the CL shaders, so a first native build makes those
# compilers and both driver builds use them; no i686 LLVM, clang or translator.
BuildArch: noarch
AutoReqProv: no
Requires: mesa-dri-drivers = %{epoch}:%{version}-%{release}
Requires: mesa-vulkan-drivers = %{epoch}:%{version}-%{release}
Requires: util-linux-core
BuildRequires: gcc gcc-c++ meson ninja-build pkgconf-pkg-config bison flex glslang libclc
BuildRequires: python3-mako python3-pyyaml python3-packaging python3-pycparser python3-ply
BuildRequires: spirv-headers-devel wayland-protocols-devel systemd-rpm-macros file
BuildRequires: llvm-devel(x86-64) clang-devel(x86-64)
BuildRequires: spirv-llvm-translator-devel(x86-64) spirv-tools-devel(x86-64)
BuildRequires: libdrm-devel(x86-64) libdrm-devel(x86-32)
BuildRequires: wayland-devel(x86-64) wayland-devel(x86-32)
BuildRequires: libX11-devel(x86-64) libX11-devel(x86-32)
BuildRequires: libXext-devel(x86-64) libXext-devel(x86-32)
BuildRequires: libXfixes-devel(x86-64) libXfixes-devel(x86-32)
BuildRequires: libXxf86vm-devel(x86-64) libXxf86vm-devel(x86-32)
BuildRequires: libXrandr-devel(x86-64) libXrandr-devel(x86-32)
BuildRequires: libxcb-devel(x86-64) libxcb-devel(x86-32)
BuildRequires: libxshmfence-devel(x86-64) libxshmfence-devel(x86-32)
BuildRequires: libXdamage-devel(x86-64) libXdamage-devel(x86-32)
BuildRequires: zlib-ng-compat-devel(x86-64) zlib-ng-compat-devel(x86-32)
BuildRequires: libzstd-devel(x86-64) libzstd-devel(x86-32)
BuildRequires: expat-devel(x86-64) expat-devel(x86-32) expat(x86-64) expat(x86-32) binutils
BuildRequires: elfutils-libelf-devel(x86-64) elfutils-libelf-devel(x86-32)
BuildRequires: libglvnd-devel(x86-64) libglvnd-devel(x86-32)
BuildRequires: libdisplay-info-devel(x86-64) libdisplay-info-devel(x86-32)
BuildRequires: vulkan-loader-devel(x86-64) vulkan-loader-devel(x86-32)
BuildRequires: glibc-devel(x86-64) glibc-devel(x86-32) libstdc++-devel(x86-64) libstdc++-devel(x86-32)
BuildRequires: libgcc(x86-32) libatomic(x86-64) libatomic(x86-32)
# Indirect pkg-config requirements (wayland, llvm, xcb, libdrm), named per arch:
# an unqualified pkgconfig() requirement may be satisfied by the i686 copy alone.
BuildRequires: libffi-devel(x86-64) libffi-devel(x86-32)
BuildRequires: libedit-devel(x86-64) ncurses-devel(x86-64)
BuildRequires: libxcrypt-devel(x86-64) libxcrypt-devel(x86-32)
BuildRequires: libXau-devel(x86-64) libXau-devel(x86-32)
BuildRequires: libXrender-devel(x86-64) libXrender-devel(x86-32)
BuildRequires: libpciaccess-devel(x86-64) libpciaccess-devel(x86-32)

%description
x86_64 and i686 builds of Aurora's Asahi Gallium, Zink and Honeykrisp drivers,
laid over the stock FEX guest rootfs as a Steam graphics provider at
/usr/share/guestos/aurora-fex-mesa. Without it, x86 games run under FEX load a
guest Mesa with no Apple G17P support and every GPU job they submit is rejected.

%prep
[ "$(uname -m)" = x86_64 ] || { echo 'mesa-aurora-fex-guest must be built on x86_64 (it ships x86 code)' >&2; exit 1; }
%autosetup -n mesa-%{commit} -p1

%build
# rpm points PKG_CONFIG_PATH at the noarch %%{_libdir} (/usr/lib), which holds the
# i686 .pc files; each build below selects its own pkg-config directories.
unset PKG_CONFIG_PATH
export MESA_GIT_SHA1_OVERRIDE=%{commit}
# Mesa moves the AGX sources from src/asahi to src/aurora and prefers the
# aurora driver option name; asahi_clc keeps its binary name.
if [ -d src/aurora/clc ]; then
  agx_driver=aurora
  asahi_clc=src/aurora/clc/asahi_clc
else
  agx_driver=asahi
  asahi_clc=src/asahi/clc/asahi_clc
fi
common=(--prefix=/usr --buildtype=release -Db_ndebug=true --wrap-mode=nodownload
  -Dplatforms=x11,wayland -Dgallium-drivers=${agx_driver},radeonsi,r600,r300,iris,crocus,nouveau,zink,softpipe -Dvulkan-drivers=${agx_driver},amd,intel,intel_hasvk
  -Damd-options= -Ddraw-use-llvm=false
  -Dvulkan-layers= -Dglx=dri -Degl=enabled -Dgbm=enabled -Dgles1=disabled -Dgles2=enabled -Dopengl=true
  -Dglvnd=enabled -Dgallium-rusticl=false -Dtools= -Dbuild-tests=false
  -Dvalgrind=disabled -Dvideo-codecs= -Dmicrosoft-clc=disabled -Dlibunwind=disabled -Dlmsensors=disabled)
drivers=(-Dllvm=disabled -Dspirv-tools=disabled -Dmesa-clc=system -Dprecomp-compiler=system
  --native-file tools.ini)
# The CL compilers run on the build machine and need LLVM.
PKG_CONFIG_LIBDIR=/usr/lib64/pkgconfig:/usr/share/pkgconfig meson setup tools "${common[@]}" --libdir=lib64 -Dllvm=enabled
ninja -C tools %{?_smp_mflags} src/compiler/clc/mesa_clc src/compiler/spirv/vtn_bindgen2 "$asahi_clc"
cat > tools.ini <<X
[binaries]
mesa_clc = '$PWD/tools/src/compiler/clc/mesa_clc'
vtn_bindgen2 = '$PWD/tools/src/compiler/spirv/vtn_bindgen2'
asahi_clc = '$PWD/tools/$asahi_clc'
X
PKG_CONFIG_LIBDIR=/usr/lib64/pkgconfig:/usr/share/pkgconfig meson setup b64 "${common[@]}" "${drivers[@]}" --libdir=lib64
ninja -C b64 %{?_smp_mflags}
cat > i686.cross <<X
[binaries]
c = ['gcc', '-m32']
cpp = ['g++', '-m32']
ar = 'ar'
strip = 'strip'
pkg-config = 'pkg-config'
[properties]
pkg_config_libdir = '/usr/lib/pkgconfig:/usr/share/pkgconfig'
[host_machine]
system = 'linux'
cpu_family = 'x86'
cpu = 'i686'
endian = 'little'
X
meson setup b32 "${common[@]}" "${drivers[@]}" --libdir=lib --cross-file i686.cross
ninja -C b32 %{?_smp_mflags}

%install
L=%{buildroot}%{layer}
DESTDIR=$L meson install -C b64 --no-rebuild
DESTDIR=$L meson install -C b32 --no-rebuild
rm -rf $L/usr/include $L/usr/lib64/pkgconfig $L/usr/lib/pkgconfig
echo %{commit} > $L/.aurora-mesa-commit
# The drivers link the builder's expat, which can be newer than the one in
# the stock x86 image (Fedora 45's drivers need LIBEXPAT_2.9.0, its FEX image
# from 2026-09-20 has 2.8.0). The loader then refuses libgallium and x86 OpenGL
# finds no driver. Ship the builder's expat in the layer: same soname, and
# expat keeps old symbol versions, so programs built against the image's copy
# still load.
for d in lib64 lib; do
  cp -P /usr/$d/libexpat.so.1 /usr/$d/libexpat.so.1.* $L/usr/$d/
done
mkdir -p %{buildroot}/usr/share/guestos/aurora-fex-mesa
install -Dm644 %{SOURCE1} %{buildroot}%{_unitdir}/aurora-fex-mesa.service
install -Dm644 %{SOURCE2} %{buildroot}%{_presetdir}/80-aurora-fex-mesa.preset

%check
# Mesa renamed libvulkan_asahi.so to libvulkan_aurora.so; check whichever
# the pinned commit installs.
vk64=%{buildroot}%{layer}/usr/lib64/libvulkan_aurora.so
[ -e "$vk64" ] || vk64=%{buildroot}%{layer}/usr/lib64/libvulkan_asahi.so
for f in %{buildroot}%{layer}/usr/lib64/libgallium-*.so "$vk64"; do
  file -L "$f" | grep -q 'ELF 64-bit LSB shared object, x86-64'
done
vk32=%{buildroot}%{layer}/usr/lib/libvulkan_aurora.so
[ -e "$vk32" ] || vk32=%{buildroot}%{layer}/usr/lib/libvulkan_asahi.so
for f in %{buildroot}%{layer}/usr/lib/libgallium-*.so "$vk32"; do
  file -L "$f" | grep -q 'ELF 32-bit LSB shared object, Intel'
done
# Every expat symbol version the drivers need must come from the shipped expat.
for d in lib64 lib; do
  have=$(readelf -VW %{buildroot}%{layer}/usr/$d/libexpat.so.1 | sed -n 's/.*Name: \(LIBEXPAT_[0-9.]*\).*/\1/p' | sort -u)
  for v in $(find %{buildroot}%{layer}/usr/$d -name '*.so*' -type f ! -name 'libexpat*' -exec readelf -VW {} + |
             sed -n 's/.*Name: \(LIBEXPAT_[0-9.]*\).*/\1/p' | sort -u); do
    grep -qx "$v" <<<"$have" || { echo "$d: the layer's expat lacks $v" >&2; exit 1; }
  done
done
# Nothing in the layer may need a runtime whose soname follows the guest's release.
if find %{buildroot}%{layer} -name '*.so*' -type f -exec readelf -d {} + |
    grep -E 'NEEDED.*(libLLVM|libSPIRV-Tools|libsensors|libunwind)'; then
  echo 'guest driver needs a release-specific runtime' >&2
  exit 1
fi

# The service mounts a read-only overlay on the packaged mount point, and RPM
# cannot relabel a directory on a read-only mount, so an upgrade fails while it
# is mounted. Unmount for the upgrade and mount the new layer afterwards.
%pre
if [ $1 -gt 1 ] && [ -d /run/systemd/system ]; then
  if systemctl -q is-active aurora-fex-mesa.service; then
    # Abort before unpacking if an in-use overlay cannot be unmounted. Its
    # units may have changed on disk earlier in this transaction (fex-emu's
    # drop-in); stopping the loaded unit is what is meant, without a warning.
    systemctl --no-warn stop aurora-fex-mesa.service || exit 1
    if mountpoint -q /usr/share/guestos/aurora-fex-mesa; then
      echo 'FEX overlay remains mounted after stopping its service' >&2
      exit 1
    fi
    touch /run/aurora-fex-mesa.upgrade
  elif mountpoint -q /usr/share/guestos/aurora-fex-mesa; then
    echo 'FEX overlay is mounted without an active service; unmount it before upgrading' >&2
    exit 1
  fi
fi
%post
%systemd_post aurora-fex-mesa.service
if [ $1 -eq 1 ] && [ -d /run/systemd/system ]; then
  systemctl start aurora-fex-mesa.service >/dev/null 2>&1 || :
fi
%preun
%systemd_preun aurora-fex-mesa.service
%postun
%systemd_postun_with_restart aurora-fex-mesa.service
%posttrans
if [ -e /run/aurora-fex-mesa.upgrade ]; then
  # systemd reloads changed units only after every %%posttrans; start the new
  # unit, not the definition loaded before this upgrade.
  systemctl daemon-reload || :
  # Keep the marker on failure so a failed remount remains visible.
  systemctl start aurora-fex-mesa.service || exit 1
  rm -f /run/aurora-fex-mesa.upgrade
fi

%files
%{layer}
%dir /usr/share/guestos/aurora-fex-mesa
%{_unitdir}/aurora-fex-mesa.service
%{_presetdir}/80-aurora-fex-mesa.preset

%changelog
* Tue Dec 22 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-18
- Pin Mesa at 9455bd7ec564. Fullscreen Wayland apps on KWin can be shown
  without compositing (mesa#3572), batched draws in DXVK games cost
  less CPU time (mesa#3573), and a D3D texture coordinate fix (mesa#3574).
- M3 Max and M3 Ultra no longer offer VK_EXT_mesh_shader, which their
  kernel refuses (mesa#3559).

* Tue Dec 22 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:27.0.0-17
- Pin Mesa at ede6b1ff5d1e. 3D games: cut-out textures such as leaves
  and fences no longer show wrong colours in the gaps.

* Tue Dec 22 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:27.0.0-16
- Ship the builder's x86 expat in the FEX guest layer: x86 OpenGL failed
  to load on images with an older expat (LIBEXPAT_2.9.0 missing).

* Mon Dec 21 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-15
- Follow host Mesa at 5670561c7f70 (includes mesa#3276 Apple vendor ID 0x106b replacing 0x10005 and mesa#3396 32-bit allocation size_t fix).

* Mon Dec 21 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1:27.0.0-14
- Move in lockstep with aurora-flatpak-gl; same Mesa source.

* Mon Dec 21 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-13
- Follow host Mesa at 6ef90e980423.

* Mon Dec 21 2026 Ryan Murray <ryan@aurorasilicon.org> - 27.0.0-12
- Move in lockstep with mesa-aurora 27.0.0-12 (host build flags only).

* Sun Dec 20 2026 Ryan Murray <ryan@aurorasilicon.org> - 27.0.0-11
- Follow host Mesa at ff856dd1b10b.

* Sun Dec 20 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-10
- Follow host Mesa at 8cbfbe740bd5.

* Fri Dec 18 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-9
- Follow host Mesa at bf3dbbe67b2d.

* Thu Dec 17 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-8
- Follow host Mesa at e26a82586e19.

* Wed Dec 16 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-7
- Follow host Mesa at 64e8a270a705.

* Wed Dec 16 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-6
- Follow host Mesa at 76276c815f2e.
- Drop the RADV padding patch now that Mesa uses the device VA alignment.

* Tue Dec 15 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:27.0.0-5
- Track aurora-silicon/mesa aurora-wip at e3d005e4749b (post src/asahi -> src/aurora cutover).

* Mon Dec 14 2026 DjDeveloperr <hey@djdev.me> - 1:27.0.0-4
- Track aurora-silicon/mesa aurora-wip at b1866b40098c.

* Sun Dec 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:27.0.0-3
- Track aurora-silicon/mesa aurora-wip at 53d0ae50e045.

* Sun Dec 13 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-2
- Keep Mesa builds in sync with the Flatpak driver search path fix.

* Sun Dec 13 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-1
- Track Mesa a4a28276bee9 with device selection retained.

* Sun Dec 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:26.3.0-47
- Move with mesa-aurora 1:26.3.0-47 (device-select implicit Vulkan layer).

* Thu Dec 10 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-46
- Move with mesa-aurora 1:26.3.0-46 (aurora-wip e186063e4).

* Wed Dec 09 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-45
- Move with mesa-aurora 1:26.3.0-45 (aurora-wip 07d1abe6e); 26.3.0-44 moved with aurora-wip 5e5271b3e.

* Wed Dec 09 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:26.3.0-43
- Move with mesa-aurora 1:26.3.0-43 (aurora-wip ed8956b9e).

* Tue Dec 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:26.3.0-42
- Move with mesa-aurora 26.3.0-42: check the x86 Vulkan driver as
  libvulkan_aurora.so or, before Mesa's rename, libvulkan_asahi.so.

* Sun Nov 15 2026 Diljit Singh <hey@djdev.me> - 26.3.0-30
- Pin aurora-silicon/mesa cts/b11-rc30 d4ad4a4dce6 (3 first-parent commits since 3b511dc1592):
  - st/mesa: reject links mixing GLSL and SPIR-V shaders in either order
    (d4ad4a4dce6)
  - mesa: a SPIR-V shader given GLSL source is no longer compiled
    (70018200ff9)
  - mesa: don't let a compile free shader state another context is linking
    (737fc35f257)

* Sat Nov 14 2026 Diljit Singh <hey@djdev.me> - 26.3.0-29
- Pin aurora-silicon/mesa cts/b10-rc29 3b511dc1592 (17 first-parent commits since bbad52187b6):
  - hk: G17P: place large unlinked vertex shaders' varyings when linking
    (3b511dc1592)
  - Neo b9 candidate = Mesa -29 release tree: aurora-wip 5fe9c10c6f9 +
    pr346 pr351 (3b3e6a2e082)
  - mesa#342 agx: G17P ray queries: skip the sweep for threads that
    launched nothing, store launch state once per thread
  - mesa#349 asahi: select native RT capabilities without an environment
    switch
  - mesa#348 asahi: enable implemented GPU paths without feature opt-ins
  - mesa#340 hk: alternate the G17P buffer fill's sweep direction
  - mesa#339 hk: upload plain G17P tiled images in memory order
  - mesa#300 hk: VK_EXT_attachment_feedback_loop_dynamic_state
  - mesa#319 agx, hk: M4 Pro compute fixes (pack_64_4x16, f32 rsqrt
    widening, cooperative matrix default on G17P)
  - mesa#338 hk: advertise VK_EXT_nested_command_buffer on G17S
  - mesa#341 hk: encode only the leaf jobs in AGX3 AS updates
  - mesa#335 hk: G17P: skip the mesh row decode for grids that fit one
    launch
  - mesa#336 Reapply #327 and #328 (the AS CTS crash is pre-existing)
  - mesa#334 Revert #328 and #327 pending an AS CTS crash attribution
  - mesa#320 hk: fix stores to one-layer array views of compressed images
    on M5
  - mesa#328 vulkan, hk: use the shuffle neighbour search for small H-PLOC
    builds
  - mesa#327 hk: unroll the AGX3 envelope's descriptor loops

* Sat Nov 14 2026 Diljit Singh <hey@djdev.me> - 26.3.0-28
- Pin aurora-silicon/mesa aurora-wip bbad52187b6 (20 first-parent commits since f54acc022c8):
  - mesa#315 hk: mesh and task shaders by default on G17P
  - mesa#325 hk: advertise VK_EXT_nested_command_buffer on G17P
  - mesa#324 hk: VK_EXT_descriptor_buffer on G17P
  - mesa#323 hk: test that the vertex texture-heap shift keeps ray-query
    state in place
  - mesa#321 hk: dispatch ray tracing continuations through balanced
    searches
  - mesa#314 agx: end G17P ray-query compute kernels with the SCS sweep
  - mesa#310 hk: spread independent G17P compute submissions over sibling
    kernel queues
  - mesa#329 hk: restore the runtime's pipeline stage record after meta
  - mesa#322 hk: keep G17P ray-query state out of the vertex texture-heap
    shift
  - mesa#317 asahi: keep M5 tessellation on the CPU path when it can
    tessellate
  - mesa#318 asahi,hk: M5: one coverage update for per-sample kills
  - mesa#309 agx: flatten small uniform ifs that load, and issue M5 compute
    loads ahead of their uses
  - mesa#308 agx: retire pending loads at M5 workgroup barriers
  - mesa#316 agx: admit the M5 cube-array comparison with a per-lane level
  - mesa#301 hk: VK_EXT_primitives_generated_query on G17P
  - mesa#251 hk: raise the G18G compute batch default from 8 to 64
  - mesa#296 G17P: per-sample kills go into the one coverage update (killed
    samples keep their contents)
  - mesa#313 asahi: neutral wording for the AGX3 encoding-table comments
  - mesa#312 hk, agx: remove the M5 captured-runtime ray query route
  - mesa#297 agx: keep G18G per-lane levels and biases as 16-bit scalars
    (mpv scalers render solid blue on the M6)

* Fri Nov 13 2026 Aurora Silicon <ryan@aurorasilicon.org> - 26.3.0-27
- Track aurora-silicon/mesa aurora-wip at f54acc02: G17P no longer
  compresses storage images, which read back wrong texels when bound to
  reused memory (mesa#311), VK_NV_cooperative_matrix2 is advertised only
  on the M5 (mesa#304), the M5 programs custom primitive restart indices
  (mesa#307), stores through a linear window past its 3D store slice
  limit (mesa#303), page-aligns the layers of mipmapped writeable arrays
  (mesa#302) and keeps the VDM stream link context-relative, fixing a GPU
  fault with many small draws (mesa#276), the 8x8 cooperative matrix on
  AGX3B behind ASAHI_AGX3B_COOPERATIVE_MATRIX (mesa#275), and G18G CDM
  barriers (mesa#295).

* Fri Nov 13 2026 Aurora Silicon <ryan@aurorasilicon.org> - 26.3.0-26
- Track aurora-silicon/mesa aurora-wip at 5ccdc3f8: G17P tests a
  per-sample fragment's coverage once, fixing GPU stalls beside a
  second client (mesa#294), G17P admits queues before consuming
  submission payloads (mesa#293), the M5 draws GL tessellation natively
  (mesa#292), tiny positive LOD clamps stay above zero (mesa#289),
  VK_NV_cooperative_matrix2 on the M5 (mesa#244, mesa#246, mesa#291),
  VK_EXT_memory_priority and VK_EXT_pageable_device_local_memory
  (mesa#243), the hk_compute_timeout_ms option (mesa#259), G17P ray
  tracing with recursion depth 31, pipeline caching, more vertex
  formats, subgroups and faster opaque ray queries (mesa#270-mesa#274,
  mesa#278, mesa#286, mesa#288), batched and overlapped acceleration
  structure builds (mesa#283), M5 fixes for bfloat16 rounding,
  device-scope barriers, barrier memory scope, layered storage images,
  occlusion queries, empty compute work and command-memory reaping
  (mesa#264, mesa#266-mesa#269, mesa#277, mesa#284), a second compute
  queue on the M5 Max (mesa#260), earlier G13/G14 tiling overlap
  (mesa#265), fused fp32 ffma under DenormPreserve (mesa#280), shader
  object binaries independent of depthClipControl (mesa#279), the 10-bit
  X2 formats (mesa#282) and G17P staged renders (mesa#281).

* Fri Nov 13 2026 Aurora Silicon <ryan@aurorasilicon.org> - 1:26.3.0-25
- Track aurora-silicon/mesa aurora-wip at 8f013bf9: the M5 family caches
  its native graphics programs per linked shader (mesa#257), AGX3 keeps
  the move after a projective multiply, fixing G17S mediump varyings
  (mesa#258), G17P software tessellation stages batched per render
  (mesa#228), G17P depth clip control, restart state and storage image
  compression (mesa#225, mesa#227, mesa#253), single-level depth array
  compression on the M4 Pro (mesa#229), M5 compute: matrix multiply
  operands, instruction selection and dispatch overlap (mesa#238,
  mesa#239, mesa#240, mesa#241), VK_EXT_external_memory_host with
  GEM_USERPTR (mesa#242), cheaper signed-zero fmin/fmax (mesa#231), an
  i386 struct layout fix (mesa#214) and the Honeykrisp driver ID for ggml-
  vulkan (mesa#252).

* Thu Nov 12 2026 Aurora Silicon <ryan@aurorasilicon.org> - 1:26.3.0-24
- Track aurora-silicon/mesa aurora-wip at 33cf8cfc: GL stages writes to
  busy buffers and copies them on the GPU instead of waiting for the GPU
  (mesa#254, the Minecraft GL stutter), M5-family uniform ranges laid out
  in dwords so the native fragment program builder takes every GL draw
  (mesa#256), M5 G17G submission and CPU-path fixes (mesa#207, mesa#219),
  G17P stage uniforms, layered RGBA8 renders, state-0 images and mesh
  shaders (mesa#215, mesa#210, mesa#224, mesa#223), AGX3 packer fixes
  (mesa#230, mesa#216), Honeykrisp fragment shader interlock (mesa#226),
  coherent images on multi-cluster G13/G14 (mesa#247), resumed render pass
  ordering (mesa#249) and kills with subgroup ops (mesa#245).

* Thu Nov 12 2026 Aurora Silicon <ryan@aurorasilicon.org> - 1:26.3.0-23
- Track aurora-silicon/mesa aurora-wip at be147e36: transform feedback
  keeps a captured point size (mesa#211), revert of the varying
  optimisation that broke fast-linked pipeline libraries with viewport
  arrays (mesa#212), no signext optimisation over an abs source in the
  AGX compiler (mesa#232, OpenCL 64-bit multiplies).

* Wed Nov 11 2026 Aurora Silicon <ryan@aurorasilicon.org> - 1:26.3.0-22
- Track aurora-silicon/mesa aurora-wip at 7f7a7ffa: G13/G14 buffer device
  address capture/replay (mesa#222), G13/G14 sparse texel buffer residency
  and strict residency for vkd3d-proton only (mesa#235), divergent subgroup
  shuffles in vertex shaders (mesa#234), G17 occlusion query results with
  wait and no colour attachments (mesa#233), AGX3 uniform TCS image atomics
  (mesa#213), ray tracing hit-object parser tests (mesa#220).

* Wed Nov 11 2026 Aurora Silicon <ryan@aurorasilicon.org> - 1:26.3.0-21
- Track aurora-silicon/mesa aurora-wip at 10161a78: shader constant order
  independent of the build host and 32-bit unit tests fixed (mesa#209),
  native Gallium GL on the M5 Pro and M5 Max with CPU maps waiting for
  writers on other contexts (mesa#194), G17G perspective varyings (mesa#208),
  M5 Max admission and G17P/M5 fixes (mesa#195 #202-#206, #157, #125).

* Tue Nov 10 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-20
- Track aurora-silicon/mesa aurora-wip at 51b0b650: render ray-query scratch
  only on queues that use it (mesa#200), diagnostic environment switches read
  once (mesa#201), G17P end-only timestamps, small uploads, rematerialised
  preamble steps, 4-texel image-to-buffer copies and command memory retirement.
- Keep native, FEX guest and Flatpak Mesa sources and releases coordinated.

* Thu Nov 05 2026 Michal S. <michal_stopyra@icloud.com> - 1:26.3.0-19
- Include the merged Wayland drawable lifetime fix and unmatched-release
  handling (mesa#138).
- Keep native, FEX guest and Flatpak Mesa sources and releases coordinated.

* Tue Nov 03 2026 Aurora Silicon <noreply@aurorasilicon.org> - 1:26.3.0-18.aurora
- Follow the Fedora 44 recipe; Fedora 45 keeps the host epoch 1.

* Mon Nov 02 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-16.aurora
- Move in lockstep with mesa-aurora 26.3.0-16.

* Sun Nov 01 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-15.aurora
- Move in lockstep with mesa-aurora 26.3.0-15.

* Sat Oct 31 2026 Ryan Murray <ryan@aurorasilicon.org> - 26.3.0-14.aurora
- Move in lockstep with mesa-aurora 26.3.0-14.

* Sat Oct 31 2026 Ryan Murray <ryan@aurorasilicon.org> - 26.3.0-13.aurora
- Unmount the guest overlay during upgrades; RPM cannot relabel its mount point.

* Sat Oct 31 2026 Ryan Murray <ryan@aurorasilicon.org> - 26.3.0-12.aurora
- Move in lockstep with mesa-aurora 26.3.0-12.

* Tue Oct 20 2026 Ryan Murray <ryan@aurorasilicon.org> - 26.3.0-2.aurora
- x86_64/i686 guest graphics provider for FEX, in lockstep with mesa-aurora.
