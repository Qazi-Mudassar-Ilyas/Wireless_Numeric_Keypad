# Wireless Numeric Keypad

**Developed by Qazi Mudassar Ilyas + ChatGPT**

A Windows desktop application that turns an Android phone or iPhone into a wireless numeric keypad. The phone connects through its web browser over the same local Wi-Fi network as the Windows computer.

## Features

- Windows desktop interface with Start Server and Stop controls
- Automatically detected local network address
- QR code for opening the keypad on a phone
- Copy Address control
- Simple and Calculator keypad modes
- Numeric keys, decimal point, arithmetic operators, Enter, Backspace, Delete, Escape, Tab, and arrow navigation
- Phone connection and keypad activity indicators
- Mobile interface based on HTML, CSS, and JavaScript

## Download the Windows application

Open the [Releases page](https://github.com/Qazi-Mudassar-Ilyas/Wireless_Numeric_Keypad/releases) and download `WirelessNumericKeypad.exe` from the latest release.

The executable is built on a GitHub-hosted Windows runner. Python does not need to be installed on the computer that runs the packaged executable.

## Run the application

1. Download `WirelessNumericKeypad.exe` from the latest GitHub Release.
2. Run it on the Windows computer.
3. If Windows Firewall asks for permission, allow access on **Private networks only**.
4. Select **Start server**.
5. Connect the phone and Windows computer to the same Wi-Fi network.
6. Scan the QR code with the phone camera, or open the displayed address in Safari (iPhone) or Chrome (Android).
7. On the Windows computer, select the target cell or text field before pressing keys on the phone.

Keep the Windows application open while using the mobile keypad.

## Build from source (Windows)

### Requirements

- Windows 10 or Windows 11
- Python 3.10 or later

### Build steps

Open PowerShell or Command Prompt in the project folder and run:

```powershell
py -m venv .venv
.venv\\Scripts\\activate
py -m pip install --upgrade pip
py -m pip install -r requirements-build.txt
py -m PyInstaller --noconfirm --clean --onefile --windowed --name WirelessNumericKeypad --collect-all qrcode --collect-all PIL wireless_keypad.py
```

The executable will be created at:

```text
dist/WirelessNumericKeypad.exe
```

## Automated Windows build and release

The workflow in `.github/workflows/build-windows.yml` builds the executable on GitHub Actions.

- A manual workflow run or a normal workflow trigger creates a downloadable workflow artifact.
- Pushing a version tag such as `v4.3.0` builds the executable and attaches it to a GitHub Release.

## Network and security considerations

The application runs a small HTTP server on the Windows computer, using port `8765`. The phone and computer must be reachable on the same local network.

**This version does not use authentication or HTTPS.** Anyone who can reach the server on the local network may be able to send keystrokes to the currently active Windows application. Use it only on a trusted private Wi-Fi network. Do not expose port `8765` to the public internet, and do not allow access through Windows Firewall on public networks.

Some managed, guest, or client-isolated Wi-Fi networks prevent devices from communicating with one another. In that situation, the phone may not be able to connect even when both devices show the same Wi-Fi name.

## Compatibility

- **Windows:** desktop host application
- **Android:** modern mobile browser
- **iPhone:** modern iOS Safari

The mobile interface uses standard browser technologies. Device-specific testing is recommended before wider distribution. Vibration feedback is optional and may not be supported by iOS.

## Project files

- `wireless_keypad.py` — application source code (Version 4.3.1)
- `requirements-build.txt` — dependencies used to package the executable
- `.github/workflows/build-windows.yml` — automated Windows build and release workflow
- `.gitignore` — excludes temporary files and generated build output
