#!/usr/bin/env python3
"""Rename the Linux deb (build.py --package) from `rustdesk` to the branded app name.

Run from the repo root after apply.py. src/platform/linux.rs derives the systemd unit, the
`<name> --server` process match, config dir and .desktop name from get_app_name().to_lowercase(),
so the package has to install everything under that lower-case name for the service to work.
The binary itself must be shipped as ./Release/<lower> by the workflow.
"""
import base64
import re
import sys

name = sys.argv[1] if len(sys.argv) > 1 else ""
display = sys.argv[2] if len(sys.argv) > 2 else name
if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", name):
    sys.exit(f"bad app name: {name!r}")
low = name.lower()


def rewrite(path, fn):
    with open(path, encoding="utf-8") as f:
        s = f.read()
    t = fn(s)
    if t == s:
        sys.exit(f"{path}: nothing changed")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(t)


# Packaging: every path, unit and desktop name.
def build_py(s):
    s = s.replace("usr/share/rustdesk", f"usr/share/{low}")
    s = s.replace("tmpdeb/usr/bin/rustdesk", f"tmpdeb/usr/bin/{low}")
    s = s.replace("apps/rustdesk.", f"apps/{low}.")
    s = s.replace("applications/rustdesk.desktop", f"applications/{low}.desktop")
    s = s.replace("applications/rustdesk-link.desktop", f"applications/{low}-link.desktop")
    s = re.sub(r"(cp \.\./res/rustdesk\.service \S+/files/systemd/)'\)", rf"\1{low}.service')", s)
    s = s.replace("Package: rustdesk\n", f"Package: {low}\n")
    s = s.replace("Description: A remote control software.", f"Description: {name} remote support client.")
    return s


rewrite("build.py", build_py)

for p in ["res/DEBIAN/postinst", "res/DEBIAN/prerm", "res/DEBIAN/postrm", "res/DEBIAN/preinst",
          "res/rustdesk.service"]:
    rewrite(p, lambda s: s.replace("rustdesk", low).replace("RustDesk", name))

for p in ["res/rustdesk.desktop", "res/rustdesk-link.desktop"]:
    rewrite(p, lambda s: re.sub(r"^Name=RustDesk$", f"Name={display}", s, flags=re.M)
            .replace("rustdesk", low))

# Sciter runtime library location.
rewrite("src/ui.rs", lambda s: s.replace("/share/rustdesk/libsciter-gtk.so", f"/share/{low}/libsciter-gtk.so"))

# Scalable icon: the upstream svg is the RustDesk logo; wrap our png instead.
png = base64.b64encode(open("res/128x128@2x.png", "rb").read()).decode()
with open("res/scalable.svg", "w", encoding="utf-8") as f:
    f.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'width="256" height="256" viewBox="0 0 256 256">'
            f'<image width="256" height="256" xlink:href="data:image/png;base64,{png}"/></svg>\n')

print(f"linux package -> {low} ({display})")
