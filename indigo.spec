Name:           indigo
Version:        3.0.11
Release:        2%{?dist}
Summary:        INDIGO astronomy framework, tools, and drivers
License:        LicenseRef-INDIGO-2.0
URL:            https://github.com/indigo-astronomy/indigo

%global         tag 3.0-11
%global 		indigo_sharedir  %{_datadir}/indigo
Source0:        %{url}/archive/refs/tags/%{tag}.tar.gz#/indigo-%{tag}.tar.gz

BuildRequires:  automake
BuildRequires:  autoconf
BuildRequires:  cmake
BuildRequires:  libtool
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  git
BuildRequires:  pkgconfig
BuildRequires:  curl
BuildRequires:  libcurl-devel
BuildRequires:  zlib-devel
BuildRequires:  libusb-compat-0.1-devel
BuildRequires:  avahi-compat-libdns_sd-devel
BuildRequires:  libudev-devel
BuildRequires:  systemd-devel
BuildRequires:  patchelf
BuildRequires:  LibRaw-devel
BuildRequires:  systemd-rpm-macros
# Optional, keeps linkers targeting system libs where possible
BuildRequires:  libjpeg-turbo-devel
BuildRequires:  libtiff-devel

BuildConflicts: libraw1394-devel

Requires:       %{name}-libs = %{version}-%{release}
Requires:       %{name}-drivers = %{version}-%{release}
Requires:       libusb-compat-0.1
Requires:       avahi-compat-libdns_sd
Requires:       libcurl

%description
INDIGO framework with server, CLI tools, shared libraries, and a large set of
loadable drivers for astronomical devices.

# ---- subpackages
%package libs
Summary:        INDIGO shared libraries and bundled vendor SDKs
%description libs
Shared libraries used by INDIGO tools and drivers.

%package drivers
Summary:        INDIGO loadable and executable drivers plus driver lists
Requires:       %{name}-libs = %{version}-%{release}
# udev rules upload camera firmware with /sbin/fxload
Requires:       fxload
%description drivers
All loadable (*.so) and executable drivers and the driver list files.

%package devel
Summary:        Headers, pkg-config, and static libs for INDIGO
Requires:       %{name}-libs = %{version}-%{release}
%description devel
Headers under /usr/include/indigo and indigo.pc for building against INDIGO.

%prep
%autosetup -n %{name}-%{tag}

%build
# build LibRaw first to avoid header race
# make -j1 -C indigo_libs/externals/libraw || :
export CFLAGS="%{build_cflags} -I$PWD/indigo_libs/externals/libraw/libraw"
export CXXFLAGS="%{build_cxxflags} -I$PWD/indigo_libs/externals/libraw/libraw"
%make_build all -j1 all

%install
# ---- binaries (skip jpeg/tiff utils)
install -d %{buildroot}%{_bindir}
for b in indigo_server indigo_prop_tool indigo_driver_metadata \
         indigo_list_usbserial indigo_raw_crop indigo_raw_to_fits \
         indigo_scan_drivers indigo_drivers \
         indigo_solver indigo_solver_indexer; do
  [ -x build/bin/$b ] && install -m0755 build/bin/$b %{buildroot}%{_bindir}/$b
done

# ---- shared libs
install -d %{buildroot}%{_libdir}
cp -a build/lib/lib*.so* %{buildroot}%{_libdir}/

# ---- drivers: indigo_server dlopen()s them by bare name and execs the
# executable ones from PATH, so they must live in the default search dirs
# (ld.so.cache only indexes lib*.so.N, ld.so.conf.d cannot help here)
: > drivers.files
for f in build/drivers/indigo_*.so; do
  install -m0755 "$f" %{buildroot}%{_libdir}/
  echo "%{_libdir}/$(basename "$f")" >> drivers.files
done
find build/drivers -maxdepth 1 -type f -name 'indigo_*' -perm /111 ! -name '*.so' ! -name '*.a' |
while read -r f; do
  install -m0755 "$f" %{buildroot}%{_bindir}/
  echo "%{_bindir}/$(basename "$f")" >> drivers.files
done

# ---- driver lists
install -d %{buildroot}%{_datadir}/indigo
( cd build/drivers && ls -1 indigo_*.so | sed 's/\.so$//' | sort -u ) \
  > %{buildroot}%{_datadir}/indigo/indigo_linux_drivers
cp -a %{buildroot}%{_datadir}/indigo/indigo_linux_drivers \
      %{buildroot}%{_datadir}/indigo/indigo_drivers

# ---- udev rules (USB permissions, firmware upload), named like upstream
install -d %{buildroot}%{_udevrulesdir}
for d in indigo_drivers/*/ indigo_linux_drivers/*/; do
  drv=indigo_$(basename "$d")
  find "$d" -name '*.rules' | sort | while read -r r; do
    install -m0644 "$r" %{buildroot}%{_udevrulesdir}/99-$drv.rules
  done
done

# ---- device firmware loaded by fxload from the udev rules
install -d %{buildroot}%{_prefix}/lib/firmware/qhy
find indigo_drivers/ccd_qhy/bin_externals/qhyccd/firmware -maxdepth 1 -type f \
  -exec install -m0644 {} %{buildroot}%{_prefix}/lib/firmware/qhy/ \;
find indigo_drivers indigo_linux_drivers \( -path '*/bin_externals/*/firmware/*' -o -name '*.hex' \) \
  -type f ! -path '*/ccd_qhy/*' -exec install -m0644 {} %{buildroot}%{_prefix}/lib/firmware/ \;

# ---- devel
install -d %{buildroot}%{_includedir}/indigo
cp -a build/include/* %{buildroot}%{_includedir}/indigo/ 2>/dev/null || :
cp -a build/lib/libindigo.a %{buildroot}%{_libdir}/ 2>/dev/null || :
cp -a build/lib/libindigocat.a %{buildroot}%{_libdir}/ 2>/dev/null || :
install -d %{buildroot}%{_libdir}/pkgconfig
sed -e 's|^prefix=.*|prefix=%{_prefix}|' \
    -e 's|^exec_prefix=.*|exec_prefix=%{_prefix}|' \
    -e 's|^libdir=.*|libdir=%{_libdir}|' \
    -e 's|^includedir=.*|includedir=%{_includedir}/indigo|' \
    indigo.pc > %{buildroot}%{_libdir}/pkgconfig/indigo.pc

# ---- scrub RPATH/RUNPATH
while IFS= read -r -d '' f; do
  patchelf --remove-rpath "$f" 2>/dev/null || :
done < <(find %{buildroot} -type f \( -perm /111 -o -name "*.so*" \) -print0)

find %{buildroot}%{_libdir} -name "*.la" -delete 2>/dev/null || :

%post drivers
/sbin/ldconfig
%{?udev_rules_update}

%postun drivers
/sbin/ldconfig
%{?udev_rules_update}
%post libs -p /sbin/ldconfig
%postun libs -p /sbin/ldconfig

%check
# no upstream tests

%files
%license LICENSE.md
%doc README.md CHANGELOG.md
%{_bindir}/indigo_server
%{_bindir}/indigo_prop_tool
%{_bindir}/indigo_driver_metadata
%{_bindir}/indigo_list_usbserial
%{_bindir}/indigo_raw_crop
%{_bindir}/indigo_raw_to_fits
%{_bindir}/indigo_scan_drivers
%{_bindir}/indigo_drivers
%{_bindir}/indigo_solver
%{_bindir}/indigo_solver_indexer

%files libs
%{_libdir}/lib*.so*

%files drivers -f drivers.files
%dir %{_datadir}/indigo
%config(noreplace) %{_datadir}/indigo/indigo_drivers
%config(noreplace) %{_datadir}/indigo/indigo_linux_drivers
%{_udevrulesdir}/99-indigo_*.rules
%{_prefix}/lib/firmware/qhy/
%{_prefix}/lib/firmware/*.hex
%{_prefix}/lib/firmware/stfga.bin

%files devel
%{_includedir}/indigo/
%{_libdir}/libindigo.a
%{_libdir}/libindigocat.a
%{_libdir}/pkgconfig/indigo.pc

%changelog
* Thu Dec 10 2026 Valentin Nyzam <valentin.nyzam@gmail.com> - 3.0.11-2
- Install drivers in %{_libdir} and executable drivers in %{_bindir}: indigo_server
  dlopen()s drivers by bare name, which ld.so.conf.d could not satisfy.
- Drop /etc/ld.so.conf.d/indigo.conf.
- Ship the udev rules and the QHY/SBIG/DSI firmware; require fxload.

* Thu Dec 10 2026 Valentin Nyzam <valentin.nyzam@gmail.com> - 3.0.11-1
- Update to upstream 3.0-11 (indigo_agent_astap and indigo_agent_snoop removed upstream).
- Package the new standalone indigo_solver and indigo_solver_indexer tools.
- Build from git (ValNyz/indigo-rpm) on Copr instead of uploaded SRPMs.

* Fri Sep 12 2025 Valentin Nyzam <valentin.nyzam@gmail.com> - 2.0.340-4
- Install drivers under %{_libdir}/indigo/drivers.
- Generate driver lists with basenames; ship both indigo_drivers and indigo_linux_drivers.
- Add /etc/ld.so.conf.d/indigo.conf so basename dlopen() works.
* Fri Sep 12 2025 Valentin Nyzam <valentin.nyzam@gmail.com> - 2.0.340-3
- Install plugins to %{_libdir}/indigo/drivers.
- Ship generated driver lists under /usr/share/indigo.
* Fri Sep 12 2025 Valentin Nyzam <valentin.nyzam@gmail.com> - 2.0.340-2
- Use system LibRaw headers.
- Exclude JPEG/TIFF utilities to avoid file conflicts.
- Add RPATH scrub. Package tools, libs, drivers, driver lists, headers, pc.
* Fri Sep 12 2025 Valentin Nyzam <valentin.nyzam@gmail.com> - 2.0.340-1
- Initial Fedora packaging with binaries, drivers, libs, headers, mans, docs.
