"""Open a local, opt-in access check in a fresh Windows browser profile."""
import argparse
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
from urllib.parse import unquote, urlencode, urlsplit

PAGE = Path(__file__).resolve().with_name("pku_check.html")


def page_url(doi="", *, direct=False):
    if not PAGE.is_file():
        raise ValueError("缺少同目录下的 pku_check.html。")
    value = doi.strip()
    fields = {}
    if value:
        value = re.sub(r"^doi\s*[:：]\s*", "", value, flags=re.I)
        if re.match(r"^https?://(?:dx\.)?doi\.org/", value, re.I):
            value = unquote(urlsplit(value).path[1:])
        if (not re.fullmatch(r"10\.[0-9]{4,9}/\S+", value) or not value.isprintable()
                or re.search(r"[?#&][^#?&=]*=", value) or ".." in value.split("/")
                or "\ufffd" in value or "\\" in value or len(value) > 2048):
            raise ValueError("请输入有效 DOI 或 doi.org 论文链接，也可以留空。")
        fields["doi"] = value
    if direct:
        fields["mode"] = "direct"
    return PAGE.as_uri() + ("#" + urlencode(fields) if fields else "")


def _browsers():
    # Use absolute installation paths only, never search the working directory.
    custom = Path(os.environ.get("PAPER_FIREFOX") or "")
    if custom.is_absolute() and custom.name.lower() == "firefox.exe" and custom.is_file():
        yield "Firefox", custom
    for name, rel in (("Firefox", "Mozilla Firefox/firefox.exe"),
                      ("Edge", "Microsoft/Edge/Application/msedge.exe")):
        for key in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "LOCALAPPDATA"):
            path = Path(os.environ.get(key) or "") / rel
            if path.is_absolute() and path != custom and path.is_file():
                yield name, path
                break


def _remove(profile, original):
    # Only remove the exact directory we created, never its replacement or a junction.
    try:
        current = profile.lstat()
        if (original.st_ino and os.path.samestat(original, current)
                and stat.S_ISDIR(current.st_mode)
                and not getattr(current, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            shutil.rmtree(profile)
    except OSError:
        pass  # Locked or inaccessible files are left alone.


def _on_exit(process, profile, original):
    process.wait()
    _remove(profile, original)


def launch_direct(doi="", *, keep_alive=False):
    """Called only by an explicit GUI action or --direct. Never wait in the GUI."""
    if sys.platform != "win32":
        raise ValueError("独立直连窗口仅支持 Windows 本机。")
    url = page_url(doi, direct=True)
    root = Path(os.environ.get("LOCALAPPDATA") or "") / "Temp"
    if not root.is_absolute() or not root.is_dir():
        raise ValueError("找不到当前用户的本地临时目录。")
    for name, exe in _browsers():
        # Avoid TemporaryDirectory's automatic deletion while a window is still open.
        profile = Path(tempfile.mkdtemp(prefix="CfdPku-", dir=root))
        original = profile.lstat()
        try:
            if name == "Firefox":
                with (profile / "user.js").open("x", encoding="ascii") as f:
                    f.write('user_pref("network.proxy.type", 0);\n')
                args = ["-no-remote", "-wait-for-browser", "-profile", str(profile),
                        "-private-window", url]
            else:
                args = ["--user-data-dir=" + str(profile), "--no-proxy-server",
                        "--no-first-run", "--no-default-browser-check", "--inprivate", url]
            process = subprocess.Popen([str(exe), *args],
                                       creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
        except OSError:
            _remove(profile, original)
            continue
        threading.Thread(target=_on_exit, args=(process, profile, original),
                         daemon=not keep_alive).start()
        return (f"已请求 {name} 打开独立无代理窗口。系统 VPN 或 TUN 仍可能接管流量。"
                "请在检查页核实出口与北大授权，使用后先关闭独立窗口。")
    raise ValueError("未能启动 Firefox 或 Edge，请检查浏览器安装和临时目录权限。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--direct", action="store_true", required=True, help="打开独立无代理窗口")
    parser.add_argument("doi", nargs="?", default="")
    args = parser.parse_args(argv)
    try:
        print(launch_direct(args.doi, keep_alive=True), flush=True)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
