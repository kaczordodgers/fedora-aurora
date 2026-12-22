%global commit 9455bd7ec5649f01ac82e28694f0dd30cd99576e
%global mesa_libclc_version 22.1.8.3
%global debug_package %{nil}
# Like Fedora's own mesa.spec: upstream Mesa does not support LTO. Under
# Fedora's default -flto=auto -ffat-lto-objects each of Mesa's ~370 test
# executables ran a full LTO link, which took ~77 of the ~128 build minutes
# on an 8-vCPU arm64 runner.
%global _lto_cflags %{nil}
Name: mesa-aurora
Epoch: 1
Version: 27.0.0
Release: 18%{?dist}.aurora
Summary: Aurora OpenGL, Vulkan and VA-API drivers for Apple Silicon and PCIe eGPUs
License: MIT
URL: https://github.com/aurora-silicon/mesa
Source0: mesa-aurora-%{commit}.tar.gz
Source1: syn-2.0.87.tar.gz
Source2: quote-1.0.35.tar.gz
Source3: proc-macro2-1.0.86.tar.gz
Source4: unicode-ident-1.0.12.tar.gz
Source5: paste-1.0.14.tar.gz
Source6: rustc-hash-2.1.1.tar.gz
Source7: mesa-libclc-%{mesa_libclc_version}-spirv-mesa3d-.spv
Source8: mesa-libclc-%{mesa_libclc_version}-spirv64-mesa3d-.spv
Source9: mesa-libclc-%{mesa_libclc_version}.pc.in
Source10: mesa-libclc-%{mesa_libclc_version}.LICENSE.TXT
Patch1: 0002-compiler-rust-bindings-no-lto.patch
Patch2: 0003-intel-lto-test-fixes.patch
ExclusiveArch: aarch64
BuildRequires: gcc gcc-c++ clang clang-devel systemd-devel llvm-devel lld rust cargo bindgen-cli cbindgen
BuildRequires: meson ninja-build python3-mako python3-pyyaml python3-packaging
BuildRequires: bison flex binutils elfutils-libelf-devel opencl-headers
BuildRequires: pkgconf-pkg-config
BuildRequires: spirv-llvm-translator-devel spirv-tools-devel glslang-devel
BuildRequires: libdrm-devel libva-devel expat-devel libglvnd-devel libX11-devel libxcb-devel
BuildRequires: libXext-devel libXfixes-devel libXrandr-devel libxshmfence-devel libXxf86vm-devel
BuildRequires: wayland-devel wayland-protocols-devel vulkan-headers vulkan-loader-devel
BuildRequires: libdisplay-info-devel lm_sensors-devel zlib-ng-compat-devel libzstd-devel xcb-util-keysyms-devel

%description
Aurora's native Asahi Gallium and Honeykrisp drivers. Compiler tools are built
first; GL/Vulkan drivers do not link to LLVM or SPIRV-Tools. Rusticl OpenCL
is packaged separately with its compiler runtime dependencies.

%package -n mesa-aurora-filesystem
Summary: Aurora Mesa driver filesystem
Provides: mesa-filesystem = %{epoch}:%{version}-%{release}
Provides: mesa-filesystem%{?_isa} = %{epoch}:%{version}-%{release}
Provides: mesa-dri-filesystem = %{epoch}:%{version}-%{release}
Provides: mesa-dri-filesystem%{?_isa} = %{epoch}:%{version}-%{release}
Obsoletes: mesa-filesystem < %{epoch}:%{version}-%{release}

%description -n mesa-aurora-filesystem
Filesystem directories shared by Aurora Mesa's OpenGL and Vulkan drivers.

%package -n mesa-aurora-dri-drivers
Summary: Aurora Mesa OpenGL, EGL and GBM
Provides: mesa-dri-drivers = %{epoch}:%{version}-%{release}
Provides: mesa-dri-drivers%{?_isa} = %{epoch}:%{version}-%{release}
Provides: mesa-libEGL = %{epoch}:%{version}-%{release}
Provides: mesa-libEGL%{?_isa} = %{epoch}:%{version}-%{release}
Provides: mesa-libGL = %{epoch}:%{version}-%{release}
Provides: mesa-libGL%{?_isa} = %{epoch}:%{version}-%{release}
Provides: mesa-libgbm = %{epoch}:%{version}-%{release}
Provides: mesa-libgbm%{?_isa} = %{epoch}:%{version}-%{release}
Provides: mesa-libglapi = %{epoch}:%{version}-%{release}
Provides: mesa-libglapi%{?_isa} = %{epoch}:%{version}-%{release}
Provides: mesa-libgallium = %{epoch}:%{version}-%{release}
Provides: mesa-libgallium%{?_isa} = %{epoch}:%{version}-%{release}
Obsoletes: mesa-dri-drivers < %{epoch}:%{version}-%{release}
Obsoletes: mesa-libEGL < %{epoch}:%{version}-%{release}
Obsoletes: mesa-libGL < %{epoch}:%{version}-%{release}
Obsoletes: mesa-libgbm < %{epoch}:%{version}-%{release}
Obsoletes: mesa-libglapi < %{epoch}:%{version}-%{release}
Obsoletes: mesa-libgallium < %{epoch}:%{version}-%{release}
Requires: mesa-aurora-filesystem%{?_isa} = %{epoch}:%{version}-%{release}
Requires: libglvnd-egl libglvnd-glx

%description -n mesa-aurora-dri-drivers
Aurora Asahi, PCIe eGPU (AMD, Intel, NVIDIA), Zink and software OpenGL drivers, plus EGL and GBM integration.

%package -n mesa-aurora-vulkan-drivers
Summary: Aurora Borealis and PCIe eGPU Vulkan drivers
Provides: mesa-vulkan-drivers = %{epoch}:%{version}-%{release}
Provides: mesa-vulkan-drivers%{?_isa} = %{epoch}:%{version}-%{release}
Obsoletes: mesa-vulkan-drivers < %{epoch}:%{version}-%{release}
Requires: mesa-aurora-filesystem%{?_isa} = %{epoch}:%{version}-%{release}
Requires: vulkan-loader

%description -n mesa-aurora-vulkan-drivers
Native Borealis and PCIe eGPU (RADV, ANV, Hasvk, NVK) Vulkan drivers for Aurora kernels.

# The replaced mesa-vulkan-drivers also shipped lavapipe, and applications
# link it directly (libvulkan_lvp.so). It needs LLVM, so it is split out to
# keep the native Vulkan driver free of the compiler runtime.
%package -n mesa-aurora-va-drivers
Summary: Aurora Mesa VA-API video acceleration drivers
Provides: mesa-va-drivers = %{epoch}:%{version}-%{release}
Provides: mesa-va-drivers%{?_isa} = %{epoch}:%{version}-%{release}
Obsoletes: mesa-va-drivers < %{epoch}:%{version}-%{release}
Requires: mesa-aurora-filesystem%{?_isa} = %{epoch}:%{version}-%{release}
Requires: mesa-aurora-dri-drivers%{?_isa} = %{epoch}:%{version}-%{release}

%description -n mesa-aurora-va-drivers
Gallium VA-API drivers (radeonsi, r600, nouveau) built from the same Mesa source.

%package -n mesa-aurora-vulkan-lavapipe
Summary: Aurora Mesa lavapipe software Vulkan driver
Requires: vulkan-loader
Obsoletes: mesa-vulkan-drivers < %{epoch}:%{version}-%{release}

%description -n mesa-aurora-vulkan-lavapipe
CPU-based Vulkan driver built from the same source as the native drivers.

# Development files used to be swept into dri-drivers, leaving Fedora's
# devel packages installed with exact Requires on the replaced runtime EVR.
%package -n mesa-aurora-devel
Summary: Aurora Mesa EGL, GL and GBM development files
Requires: mesa-aurora-dri-drivers%{?_isa} = %{epoch}:%{version}-%{release}
Requires: libglvnd-devel%{?_isa} >= 1:1.3.2
Requires: mesa-khr-devel%{?_isa}
Provides: mesa-libEGL-devel = %{epoch}:%{version}-%{release}
Provides: mesa-libEGL-devel%{?_isa} = %{epoch}:%{version}-%{release}
Provides: mesa-libGL-devel = %{epoch}:%{version}-%{release}
Provides: mesa-libGL-devel%{?_isa} = %{epoch}:%{version}-%{release}
Provides: mesa-libgbm-devel = %{epoch}:%{version}-%{release}
Provides: mesa-libgbm-devel%{?_isa} = %{epoch}:%{version}-%{release}
Obsoletes: mesa-libEGL-devel < %{epoch}:%{version}-%{release}
Obsoletes: mesa-libGL-devel < %{epoch}:%{version}-%{release}
Obsoletes: mesa-libgbm-devel < %{epoch}:%{version}-%{release}

%description -n mesa-aurora-devel
Headers, pkg-config files and GBM linker interface for the matching Aurora Mesa.

%package -n mesa-aurora-libOpenCL
Summary: Aurora Mesa Rusticl OpenCL driver
Requires: mesa-aurora-dri-drivers%{?_isa} = %{epoch}:%{version}-%{release}
Requires: (ocl-icd%{?_isa} or OpenCL-ICD-Loader%{?_isa})
Requires: opencl-filesystem
License: MIT AND (Apache-2.0 WITH LLVM-exception)
Provides: bundled(mesa-libclc) = %{mesa_libclc_version}
Provides: mesa-libOpenCL = %{epoch}:%{version}-%{release}
Provides: mesa-libOpenCL%{?_isa} = %{epoch}:%{version}-%{release}
Obsoletes: mesa-libOpenCL < %{epoch}:%{version}-%{release}

%description -n mesa-aurora-libOpenCL
Rusticl built from the same source as the native drivers. Replaces the older
OpenCL package, including its exact dependency on the old GBM version.

%package -n mesa-aurora-libOpenCL-devel
Summary: Linker interface for Aurora Mesa Rusticl
Requires: mesa-aurora-libOpenCL%{?_isa} = %{epoch}:%{version}-%{release}
Provides: mesa-libOpenCL-devel = %{epoch}:%{version}-%{release}
Provides: mesa-libOpenCL-devel%{?_isa} = %{epoch}:%{version}-%{release}
Obsoletes: mesa-libOpenCL-devel < %{epoch}:%{version}-%{release}

%description -n mesa-aurora-libOpenCL-devel
Linker interface for the matching Aurora Rusticl OpenCL library.

%prep
%autosetup -n mesa-%{commit} -p1
mkdir -p subprojects/packagecache
cp %{SOURCE1} %{SOURCE2} %{SOURCE3} %{SOURCE4} %{SOURCE5} %{SOURCE6} subprojects/packagecache/

# Use the release inputs selected by Mesa CI for this OpenCL compiler.
install -Dm644 "%{SOURCE7}" mesa-libclc/spirv-mesa3d-.spv
install -Dm644 "%{SOURCE8}" mesa-libclc/spirv64-mesa3d-.spv
sed "s|^libexecdir=.*|libexecdir=$PWD/mesa-libclc|" "%{SOURCE9}" > mesa-libclc/mesa-libclc.pc
install -pm644 "%{SOURCE10}" LICENSE.mesa-libclc

%build
# CI passes CCACHE_DIR; Fedora's ccache masquerade directory then wraps gcc,
# g++ and the gcc that rustc links with, keeping CC/CXX single words.
if [ -n "${CCACHE_DIR:-}" ] && [ -d %{_libdir}/ccache ]; then
  export PATH="%{_libdir}/ccache:$PATH"
  ccache --zero-stats
fi
# Release archives have no .git directory; stamp both Meson builds explicitly.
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
options=(--prefix=/usr --libdir=lib64 --libexecdir=libexec --buildtype=release --wrap-mode=nodownload
  -Dplatforms=x11,wayland -Dgallium-drivers=${agx_driver},radeonsi,r600,r300,iris,crocus,nouveau,zink,softpipe -Dvulkan-drivers=${agx_driver},amd,intel,intel_hasvk,nouveau
  -Damd-options= -Dgallium-va=enabled
  -Degl=enabled -Dgbm=enabled -Dglx=dri -Dgles1=enabled -Dgles2=enabled
  -Dglvnd=enabled -Dvideo-codecs=all -Dvulkan-layers=device-select
  -Dexpat=enabled -Dzstd=enabled -Dlmsensors=enabled -Dlibunwind=disabled -Dvalgrind=disabled)
tools_options=("${options[@]/#-Dvulkan-drivers=*/-Dvulkan-drivers=${agx_driver},swrast}")
tools_options=("${tools_options[@]/#-Dgallium-drivers=*/-Dgallium-drivers=${agx_driver},zink,softpipe}")
tools_options=("${tools_options[@]/#-Dgallium-va=*/-Dgallium-va=disabled}")
tools_options=("${tools_options[@]/#-Dvulkan-layers=*/-Dvulkan-layers=}")
meson setup tools "${tools_options[@]}" \
  --pkg-config-path="$PWD/mesa-libclc" -Dstatic-libclc=all \
  -Dllvm=enabled -Ddraw-use-llvm=true -Dgallium-rusticl=true -Dbuild-tests=false
ninja -C tools %{?_smp_mflags} src/compiler/clc/mesa_clc src/compiler/spirv/vtn_bindgen2 "$asahi_clc" src/gallium/targets/rusticl/libRusticlOpenCL.so.1.0.0 \
  src/gallium/targets/lavapipe/libvulkan_lvp.so src/gallium/targets/lavapipe/lvp_icd.aarch64.json
printf "[binaries]\nmesa_clc = '%s'\nvtn_bindgen2 = '%s'\nasahi_clc = '%s'\n" \
  "$PWD/tools/src/compiler/clc/mesa_clc" "$PWD/tools/src/compiler/spirv/vtn_bindgen2" "$PWD/tools/$asahi_clc" > tools.ini
meson setup build "${options[@]}" --native-file tools.ini -Dgallium-rusticl=false -Dllvm=disabled -Ddraw-use-llvm=false -Dspirv-tools=disabled -Dmesa-clc=system -Dprecomp-compiler=system -Dbuild-tests=true
ninja -C build %{?_smp_mflags}
if [ -n "${CCACHE_DIR:-}" ] && [ -d %{_libdir}/ccache ]; then
  ccache --show-stats
fi

%check
# RPM phases use separate shells. meson test rebuilds the always-stale Git
# header, so retain the archive identity here as well as in the build phase.
export MESA_GIT_SHA1_OVERRIDE=%{commit}
# Permit slower builders to extend the deadline without skipping any tests.
meson test -C build --print-errorlogs --num-processes 4 --timeout-multiplier %{?mesa_test_timeout_multiplier}%{!?mesa_test_timeout_multiplier:1}

%install
DESTDIR=%{buildroot} meson install -C build --no-rebuild
# Install only Rusticl from the LLVM-enabled tree; GL/Vulkan use build/.
install -Dm755 tools/src/gallium/targets/rusticl/libRusticlOpenCL.so.1.0.0 %{buildroot}%{_libdir}/libRusticlOpenCL.so.1.0.0
ln -s libRusticlOpenCL.so.1.0.0 %{buildroot}%{_libdir}/libRusticlOpenCL.so.1
ln -s libRusticlOpenCL.so.1 %{buildroot}%{_libdir}/libRusticlOpenCL.so
install -Dm755 tools/src/gallium/targets/lavapipe/libvulkan_lvp.so %{buildroot}%{_libdir}/libvulkan_lvp.so
install -Dm644 tools/src/gallium/targets/lavapipe/lvp_icd.aarch64.json %{buildroot}%{_datadir}/vulkan/icd.d/lvp_icd.aarch64.json
grep -F '"library_path": "%{_libdir}/libvulkan_lvp.so"' %{buildroot}%{_datadir}/vulkan/icd.d/lvp_icd.aarch64.json
install -Dm644 tools/src/gallium/targets/rusticl/rusticl.icd %{buildroot}%{_sysconfdir}/OpenCL/vendors/rusticl.icd
while IFS= read -r binary; do
  # Rusticl compiles OpenCL programs and lavapipe JIT-compiles shaders at
  # runtime; both legitimately need LLVM.
  case "$binary" in */libRusticlOpenCL.so*|*/libvulkan_lvp.so) continue ;; esac
  readelf -d "$binary" > dependencies.txt
  if grep -Eq 'NEEDED.*(libLLVM|libSPIRV-Tools)' dependencies.txt; then
    echo "Compiler runtime dependency in $binary" >&2; exit 1
  fi
done < <(find %{buildroot} -type f -name '*.so*')
find %{buildroot} -type f -o -type l | sed 's@%{buildroot}@@' > all.files
# Mesa renamed the Aurora Vulkan driver to libvulkan_aurora.so and
# aurora_icd.<arch>.json; older pinned commits install the asahi names.
grep -E 'libvulkan_(aurora|asahi|radeon|intel|intel_hasvk|nouveau)\.so|vulkan/icd\.d/.*(aurora|asahi|radeon|intel|intel_hasvk|nouveau).*\.json|libVkLayer_MESA_device_select\.so|vulkan/implicit_layer\.d/VkLayer_MESA_device_select\.json' all.files > vulkan.files
grep -E '/dri/.*_drv_video\.so$' all.files > va.files
grep -E '^/usr/include/|/pkgconfig/|^/usr/lib64/libgbm\.so$' all.files > devel.files
grep -vE 'libvulkan_(aurora|asahi|radeon|intel|intel_hasvk|nouveau|lvp)\.so|vulkan/icd\.d/.*(aurora|asahi|radeon|intel|intel_hasvk|nouveau|lvp).*\.json|libVkLayer_MESA_device_select\.so|vulkan/implicit_layer\.d/VkLayer_MESA_device_select\.json|/dri/.*_drv_video\.so$|libRusticlOpenCL|/OpenCL/vendors/' all.files | grep -vxF -f devel.files > dri.files
grep -Eq 'libvulkan_(aurora|asahi)\.so$' vulkan.files || { echo 'Missing Vulkan driver libvulkan_aurora.so (or libvulkan_asahi.so)' >&2; exit 1; }
for icd in radeon intel intel_hasvk nouveau; do
  grep -Eq "libvulkan_${icd}\.so$" vulkan.files || { echo "Missing Vulkan driver libvulkan_${icd}.so" >&2; exit 1; }
done
grep -Eq '/libVkLayer_MESA_device_select\.so$' vulkan.files || { echo 'Missing Vulkan layer libVkLayer_MESA_device_select.so' >&2; exit 1; }
grep -Eq '/vulkan/implicit_layer\.d/VkLayer_MESA_device_select\.json$' vulkan.files || { echo 'Missing Vulkan implicit layer manifest VkLayer_MESA_device_select.json' >&2; exit 1; }
grep -F '"library_path": "libVkLayer_MESA_device_select.so"' %{buildroot}%{_datadir}/vulkan/implicit_layer.d/VkLayer_MESA_device_select.json
grep -Eq '/dri/radeonsi_drv_video\.so$' va.files || { echo "Missing VA-API driver radeonsi_drv_video.so" >&2; exit 1; }
# Check the installed driverInfo, not just the build environment variable.
vulkan_driver=%{buildroot}%{_libdir}/libvulkan_aurora.so
[ -e "$vulkan_driver" ] || vulkan_driver=%{buildroot}%{_libdir}/libvulkan_asahi.so
strings "$vulkan_driver" | grep -F "Mesa " | grep -F "(git-$(echo %{commit} | cut -c1-10)), Borealis"

%files -n mesa-aurora-dri-drivers -f dri.files
%files -n mesa-aurora-vulkan-drivers -f vulkan.files
%files -n mesa-aurora-va-drivers -f va.files
%files -n mesa-aurora-filesystem
%dir %{_libdir}/dri
%dir %{_datadir}/drirc.d

%files -n mesa-aurora-vulkan-lavapipe
%{_libdir}/libvulkan_lvp.so
%{_datadir}/vulkan/icd.d/lvp_icd.aarch64.json
%files -n mesa-aurora-devel -f devel.files
%files -n mesa-aurora-libOpenCL
%license LICENSE.mesa-libclc
%{_libdir}/libRusticlOpenCL.so.1*
%{_sysconfdir}/OpenCL/vendors/rusticl.icd
%files -n mesa-aurora-libOpenCL-devel
%{_libdir}/libRusticlOpenCL.so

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
- Rebuild in step with mesa-aurora-fex-guest (x86 expat fix).

* Mon Dec 21 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-15
- Track aurora-wip at 5670561c7f70: Borealis now reports Apple vendor ID 0x106b instead of 0x10005 (mesa#3276; triggers one-time Vulkan pipeline cache rebuild; MESA_VK_DEVICE_SELECT=10005: stops matching); includes mesa#3396 (32-bit VkDeviceMemory size_t truncation fix), mesa#3378/#3385 (Gen1 RT ray flags & compact SCS), mesa#3358/#3377/#3379/#3383/#3384/#3386-#3392, plus mesa#3240, mesa#3287, mesa#3330, mesa#3339, mesa#3343, mesa#3348, mesa#3356, mesa#3361, mesa#3363, mesa#3368-#3371, mesa#3373-#3375, mesa#3380.

* Mon Dec 21 2026 Ryan Murray <81541646+RyanTheTide@users.noreply.github.com> - 1:27.0.0-14
- Move in lockstep with aurora-flatpak-gl; same Mesa source.

* Mon Dec 21 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-13
- Track aurora-wip at 6ef90e980423 for FS2CS scratch spills, direct
  barycentrics and G18G texture staging fixes.

* Mon Dec 21 2026 Ryan Murray <ryan@aurorasilicon.org> - 27.0.0-12
- Build without LTO, as Fedora's mesa.spec does; LTO-linking every unit
  test made the arm64 build take over two hours.
- Use ccache in the build phase when the builder provides CCACHE_DIR.

* Sun Dec 20 2026 Ryan Murray <ryan@aurorasilicon.org> - 27.0.0-11
- Track aurora-wip at ff856dd1b10b: HDR WSI: separate Wayland alpha/opaque
  modifiers and direct-display HDR alpha fallbacks (mesa#3207), plus the AGX3,
  Borealis and compiler work merged on 2026-12-20 (mesa#3086-#3218).

* Sun Dec 20 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-10
- Track aurora-wip at 8cbfbe740bd5: Mesa 27.0.0 aurora-agx support for
  drm/aurora, mesa#3083 (keep display fd when no other GPU preferred), and
  GPU memory/performance fixes (mesa#3052-mesa#3084).

* Fri Dec 18 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-9
- Track rtb-1 at bf3dbbe67b2d: mesa#2947 (AGX3C 8-slot ALU encoder ov[] buffers)
  and mesa#2958 (G17G general varyings with unused VS exports; M5 text fix).

* Thu Dec 17 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-8
- Track rtb-1 at e26a82586e19: 64e8a270a705 plus mesa#2930, which sizes
  multisample passes without attachments from their draws (mesa#2922; fixes
  lost devices in vkd3d-proton rasterizer-ordered-view passes), and mesa#2934,
  which drops dead control flow in the Honeykrisp preprocess loop (mesa#2913;
  fixes vkCreate*Pipelines hangs on unroll-hinted do-while loops).

* Wed Dec 16 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-7
- Track rtb-1 at 64e8a270a705: 76276c815f2e plus mesa#2885, which disables
  compact 88B AGX3B ray-query SCS selection (RT acceleration structure update fix).

* Wed Dec 16 2026 Aurora Silicon <hey@djdev.me> - 1:27.0.0-6
- Track aurora-wip at 76276c815f2e for VM unbind and srsqrt fixes.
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
- Build and ship Mesa's Vulkan device-select implicit layer in
  mesa-aurora-vulkan-drivers so Wayland/X11 desktop clients prefer the
  display GPU (Borealis) when an eGPU is attached (aurora-silicon/mesa#1868,
  aurora-silicon/linux#4736).

* Thu Dec 10 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-46
- Track https://github.com/aurora-silicon/mesa aurora-wip at e186063.
- Upstream head: Merge pull request #2299; includes #1581, #2237, #2238, #2239, #2240, #2244, #2247, #2249, #2251, #2254, #2255, #2272, #2298, #2299 and the G13G/G17G/G18G feature enables #2259-#2291

* Wed Dec 09 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-45
- Track https://github.com/aurora-silicon/mesa aurora-wip at 07d1abe.
- Upstream head: Merge pull request #2235; includes #2220, #2223, #2225, #2231, #2234, #2235

* Wed Dec 09 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-44
- Track https://github.com/aurora-silicon/mesa aurora-wip at 5e5271b.
- Upstream head: Merge pull request #2227 (M5 64-bit task payload atomics); includes #2224 (partitioned subgroup reduce fix) and #2228 (fp32 RTZ ffma fix)

* Wed Dec 09 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:26.3.0-43
- Track aurora-silicon/mesa aurora-wip at ed8956b9e (includes mesa#2185 GCC test build fix).
- Borealis geometry heap slot growth for hi-res passes (mesa#2009, Fallout 4 3456x2234).
- i686 FEX guest query-copy/push-descriptor/packing fix (mesa#2055).
- Host alias/compute-pair (#2112), zink default (#2129), NVK Pascal fixes (#2136-#2139), AGX3B compute/LOD hoisting (#2141).

* Tue Dec 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:26.3.0-42
- Accept the Vulkan driver under Mesa's new names (libvulkan_aurora.so,
  aurora_icd.aarch64.json) or the asahi names, the new name first, and check
  the driverInfo of whichever is installed. No change for the pinned commit.

* Mon Dec 07 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:26.3.0-41
- Track aurora-silicon/mesa aurora-wip at 73256d5c5.
- M3/M4 compute fix (#1974, mesa#1964) and queue tests that work with LTO (#1975).
- M5 compute occupancy fix (#1999, mesa#1984) and 64-bit M5 BLAS addresses in 32-bit builds (#1986).
- Fix the hk_g17p_mesh_ioto_cache_test link in release builds (#2006).
- M1/M2 AGX2 performance (#1655, #1665, #1668), M3/M4 (#1660-#1673, #1685, #1686), M5 Pro/Max RT and OpenCL (#1658, #1659).

* Fri Dec 04 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-40
- Track aurora-silicon/mesa fix/release-d1c183b2-compressed-upload-628 at 932669a.
- Upstream head: asahi: stage compressed buffer uploads on A18 Pro

* Fri Dec 04 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:26.3.0-39
- Build Rusticl with the patched Mesa libclc release to fix OpenCL program linking.

* Wed Dec 02 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-38
- Pin aurora-silicon/mesa aurora-wip at d1c183b2.

* Tue Dec 01 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-37
- Track aurora-silicon/mesa aurora-wip at 8a40c21.
- Upstream head: Revert the shader-upload size reduction (mesa#1464).

* Tue Dec 01 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-36
- Track aurora-silicon/mesa aurora-wip at 2f9ebad.
- Include the padded-RGB copy fix from mesa#1451.

* Tue Dec 01 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-35
- Track aurora-silicon/mesa aurora-wip at 0f7256e.
- Upstream head: Merge pull request #1430 from aurora-silicon/feat/agx-cmat-k-relabel
- Includes mesa#1121: a depth load after a clear-only render pass waits for the clear.

* Sat Nov 28 2026 Ryan Murray <ryan@aurorasilicon.org> - 1:26.3.0-34
- Enable PCIe eGPU Gallium (radeonsi, r600, r300, iris, crocus, nouveau), Vulkan (RADV, ANV, Hasvk, NVK) and VA-API drivers alongside Asahi/Borealis, LLVM-free via ACO.
- Carry the 16 KiB CPU-page-size RADV VM pad-page fix (radv_amdgpu_bo.c).
- Add mesa-aurora-va-drivers subpackage providing/obsoleting mesa-va-drivers.

* Thu Nov 26 2026 DjDeveloperr <hey@djdev.me> - 1:26.3.0-33
- Mount the FEX guest graphics provider (mesa-aurora-fex-guest) ro,nosuid,nodev.

* Thu Nov 26 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-32
- Track aurora-silicon/mesa aurora-wip at 36623c0.
- Upstream head: Merge pull request #1115

* Thu Nov 26 2026 Aurora Silicon <hey@djdev.me> - 1:26.3.0-31
- Track aurora-silicon/mesa aurora-wip at 0539df0.
- Upstream head: Merge pull request #1106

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

* Tue Nov 03 2026 Aurora Silicon <noreply@aurorasilicon.org> - 1:26.3.0-18
- Follow the Fedora 44 recipe at 05ddb00 (mesa-aurora-filesystem included); Fedora 45 keeps
  epoch 1 and pkgconfig(libclc).

* Tue Nov 03 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-18
- Track aurora-silicon/mesa aurora-wip at 05ddb00.
- Upstream head: Merge pull request #155 from aurora-silicon/fix/agx-ro-addr-const

* Tue Nov 03 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-17
- Track aurora-silicon/mesa aurora-wip at 1fec357.
- Upstream head: Merge pull request #154 from aurora-silicon/fix/hk-sparse-alias-lto

* Mon Nov 02 2026 Ryan Murray <ryan@aurorasilicon.org> - 26.3.0-16
- Also provide the arch-specific mesa-filesystem(aarch-64), which libva
  requires, so mesa-aurora-filesystem can replace Fedora's package in the
  KDE and GNOME images.

* Sat Oct 31 2026 Ryan Murray <ryan@aurorasilicon.org> - 26.3.0-14
- Track aurora-silicon/mesa aurora-wip at c208afc.
- Upstream head: Merge pull request #126 from aurora-silicon/aurora/kernel-identity
- Accept the "aurora" kernel DRM name next to "asahi" and ship aurora_dri.so.

* Sun Nov 01 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-15
- Own the Mesa driver filesystem and replace Fedora's stock mesa-filesystem.

* Sat Oct 31 2026 Ryan Murray <ryan@aurorasilicon.org> - 26.3.0-13
- Rebuild in lockstep with the mesa-aurora-fex-guest upgrade fix.

* Sat Oct 31 2026 Ryan Murray <ryan@aurorasilicon.org> - 26.3.0-12
- Ship lavapipe as mesa-aurora-vulkan-lavapipe. The replaced
  mesa-vulkan-drivers carried libvulkan_lvp.so and installed applications
  require it, so the migration otherwise removes them.
- Build on Fedora 45, where libclc pkg-config data comes from libclc22-devel.

* Sat Oct 31 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-11
- Embed the pinned Mesa commit in native driverInfo.
- Replace legacy OpenCL/devel packages with matching functional subpackages.

* Fri Oct 30 2026 Ryan Murray <ryan@aurorasilicon.org> - 26.3.0-10
- Track aurora-silicon/mesa aurora-wip at cf4e081.
- Upstream head: Merge pull request #102 from aurora-silicon/feat/borealis-driver-id
- Borealis reports VK_DRIVER_ID_AURORA_BOREALIS and conformanceVersion 0.0.0.0.

* Fri Oct 30 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-9
- Track aurora-silicon/mesa aurora-wip at 14b6b0c.
- Upstream head: Merge pull request #110 from aurora-silicon/fix/agx3-cube-scratch-validate

* Wed Oct 28 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-8
- Track aurora-silicon/mesa aurora-wip at 108c721.
- Upstream head: Merge pull request #93 from aurora-silicon/fix/hk-sparse-scratch-reservation-release

* Mon Oct 26 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-7
- Track aurora-silicon/mesa aurora-wip at f2c9dc3.
- Upstream head: Merge pull request #62 from aurora-silicon/perf/g17-finalized-submit-20261024

* Fri Oct 23 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-6
- Track aurora-silicon/mesa aurora-wip at 2e0bdb2.
- Upstream head: Merge pull request #54 from aurora-silicon/perf/agx2-refmac-parity-20261023

* Thu Oct 22 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-4
- Track aurora-silicon/mesa aurora-wip at c4e3095, matched to the Linux 7.3 kernel.
- Link the driver tests that replace functions with --wrap without LTO.

* Tue Oct 20 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-3
- Pair the current Aurora userspace with the integration kernel.
- Use the merged sampler-bias test fix.

* Sun Oct 18 2026 Aurora Silicon <hey@djdev.me> - 26.3.0-1.aurora
- Initial native Fedora Aurora graphics stack.
