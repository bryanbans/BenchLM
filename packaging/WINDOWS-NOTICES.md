# Vulcaris for Windows x64

Extract the ZIP, then open Vulcaris.exe. For the terminal, use vulcaris-cli.exe.
Windows 10 or 11 x64 is required. Install Microsoft's current x64 Visual C++
Redistributable if needed. The desktop window uses the system WebView2 Runtime.

- Visual C++ Redistributable: https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist
- WebView2 Runtime: https://developer.microsoft.com/microsoft-edge/webview2/

## Notices

Vulcaris is MIT-licensed. See LICENSE. The licenses directory preserves the
upstream terms for bundled components. It includes the PDFium notices shipped
with pypdfium2 and the native library notices shipped with Pillow. Portions of
this software are copyright © 2026 The FreeType Project
(https://freetype.org). All rights reserved.

PyInstaller's bootloader exception applies to its embedded bootloader and
related files. Any bundled PyInstaller runtime hooks retain their upstream
terms. Source: https://github.com/pyinstaller/pyinstaller/tree/v6.22.3

The WebView2 SDK files are covered by the notice copied from Microsoft's
Microsoft.Web.WebView2 1.0.3856.49 package. Windows runtime components and the
WebView2 browser Runtime are obtained separately from Microsoft.

The inference engine and model weights download separately and retain their
upstream licenses. No engine or model weights are included in this ZIP.

## Reproduce the notice bundle

Use the Windows x64 Python 3.12.10 build environment. The packaging script expects the matching WebView2 SDK and upstream OpenSSL and proxy_tools license files as inputs:

~~~powershell
curl.exe -fL https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.3856.49/microsoft.web.webview2.1.0.3856.49.nupkg -o build/webview2.nupkg
curl.exe -fL https://raw.githubusercontent.com/openssl/openssl/openssl-3.0.16/LICENSE.txt -o build/openssl-license.txt
curl.exe -fL https://raw.githubusercontent.com/jtushman/proxy_tools/master/LICENSE.txt -o build/proxy-license.txt
.\.build-venv\Scripts\python.exe packaging/package_windows_release.py
~~~

Run these commands after building the executables. Re-audit the archive inventory and update the notice inputs when updating build dependencies.
