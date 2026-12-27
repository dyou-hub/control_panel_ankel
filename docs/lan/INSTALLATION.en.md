# Installing RustDesk LAN

Installation packages are published on the [project's Releases page](https://github.com/dyou-hub/control_panel_ankel/releases). A draft or a source-code ZIP is not an installable application. Use the package assets attached to a completed release.

## Windows 11 / Windows x64

1. Download the Windows `.msi`, or download the complete release ZIP and extract it.
2. Open the MSI in `Windows/Installer`, follow the installer and approve the administrator prompt.
3. Open the installed RustDesk application. This LAN customization keeps RustDesk's application and service names.
4. For unattended access, enable the background service and set your own access password.

For temporary use, run `Windows/Portable/rustdesk.exe`. Keep all DLLs, `data` and other files in that folder together. Use the installed version for background-service operation.

Windows commercial code signing is not configured for this project. Check the download source and the supplied SHA-256 checksums if Windows shows an unknown-publisher prompt.

## Android ARM64

1. Download the Android `.apk`, or find it in the release ZIP's `Android` folder.
2. Open the APK on the phone. If Android asks, allow the browser or file manager you used to install this app, then complete installation.
3. To use the phone as a controller, pair and connect to another device.
4. To control the phone remotely, start screen sharing and approve Android's screen-capture prompt locally. Enable accessibility/input control and file-access permissions as needed.

The release APK uses a fixed project signing key. An existing RustDesk or test APK signed with a different key may prevent an upgrade. Back up its settings before replacing an incompatible installation.

## Connect two devices

1. Connect both devices to a LAN that allows them to reach each other. Ethernet and Wi-Fi can be mixed.
2. On the device you want to control, copy its LAN address and complete pairing public key.
3. On the controller, select the pairing action and enter that address and public key.
4. Complete the access-password check or accept the connection on the controlled device.
5. Use the remote toolbar for file transfer. On a desktop controller, right Ctrl, the configured F12 shortcut, or the toolbar can release input.

Default ports are TCP 21118 for control and UDP 21119 for discovery. No separate fixed server is required by the LAN connection mode. Guest Wi-Fi isolation or firewall rules can prevent local devices from reaching each other.

## Preview limitations

Optimized Release builds are not a substitute for device acceptance tests. Check the release notes for actual build results. Cross-device compatibility, 2K/60 FPS performance and controlling desktop login screens after reboot still require real-device validation.

This is an independent RustDesk customization under AGPL-3.0, not an official RustDesk release. Corresponding source and license information accompany the complete release package.
