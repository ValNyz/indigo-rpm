# indigo-rpm

Fedora RPM packaging of the [INDIGO astronomy framework](https://github.com/indigo-astronomy/indigo)
(server, tools, libraries and drivers), built on Copr:
[valnyz/indigo](https://copr.fedorainfracloud.org/coprs/valnyz/indigo/).

```
sudo dnf copr enable valnyz/indigo
sudo dnf install indigo
```

To update to a new upstream release, bump `Version`, the `tag` macro and the
changelog in `indigo.spec`, push, and Copr rebuilds from this repository.
