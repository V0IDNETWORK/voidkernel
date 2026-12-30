# Firefox in VOID OS

Firefox is the selected default browser for the Linux Desktop track. The target
package inventory recorded firefox 162.0.2-1 on 2026-12-30. This is installed package
metadata, not proof of guest startup or a permanent latest-version declaration.
The native research kernel's PE subset cannot execute Firefox.

## Current integration

The desktop profile installs Firefox. Target configuration assigns firefox.desktop
to HTTP, HTTPS and HTML MIME handling. VOID Glass Control has a bounded launcher
for Firefox and https://example.com/. The live user is a regular user; do not run
the browser as root or disable its sandbox to hide a failure.

After a working guest session exists, verify inside VOID:

    firefox --version
    xdg-mime query default x-scheme-handler/https
    xdg-open https://example.com/

A launcher request or MIME configuration is not an observed successful browser
window. Independent guest GUI/input and navigation tests remain required.

## Acceptance test implementation

distro/guest_qa.sh contains a real Firefox test executed as the live user during
explicit QA boot. It starts a temporary headless profile with local Marionette,
requests acceptInsecureCerts=false and checks the resulting capability, final HTTPS
URL, expected Example Domain title and page content before saving a PNG. This
avoids accepting a certificate/network error page merely because a screenshot
exists. The browser process/profile are cleaned up after the test.

The script then requests an interactive Wayland Firefox window. The marker
FIREFOX_GUI_LAUNCH_REQUESTED means a request was issued, not that GUI acceptance
passed. Preserve actual serial results, browser output and framebuffer/input
observations from the tested image. Headless HTTPS acceptance and interactive
window acceptance are separate checks, both pending until recorded by guest QA.

## Remaining gates

Verify certificate trust and failures, downloads and file integration, default URL
handling, profile persistence, privacy defaults, extensions and update behavior.
Updates currently follow the signed native package backend; a separately curated
VOID browser update channel is not deployed. Do not bypass TLS verification to
make a connectivity test pass. Live overlay files/screenshots disappear when the
VM is discarded unless evidence is explicitly collected.

See [desktop](VOID_DESKTOP.md), [networking](VOID_NETWORKING.md),
[build/launch guide](BUILD_GUIDE.md) and [QA report](VOID_QA_REPORT.md).
