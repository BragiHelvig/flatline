# FLATLINE HUD
Welcome to the Mainframe.

![FLATLINE HUD Screenshot](screenshot.gif)

## Requirements
Ensure you have the required Python libraries installed in your environment:
`pip install rich psutil`

## Configuration
Edit `config.json` to change the colors, system name, and user alias.
Available rich color strings: `green`, `red`, `blue`, `cyan`, `magenta`, `yellow`, `white`, etc.

## Activation
Run the script directly:
`python3 flatline.py`

*Tip: Add this alias to your `~/.config/fish/config.fish` file to launch it from anywhere:*
`alias flatline="python3 ~/path/to/flatline_hud/flatline.py"`
cat << 'EOF' > README.md
# FLATLINE HUD
> *Welcome to the Mainframe.*

FLATLINE is a high-density, dynamic terminal HUD designed to replicate a 90s Hollywood cyber-deck. It monitors CPU cores, memory banks, active threads, disk I/O, network telemetry, and hardware sensors in real-time. 

Built with an armored rendering engine, the grid automatically calculates your exact terminal dimensions to scale process lists, hex dumps, and mount points without any vertical tearing or scrolling artifacts.

## Features
* **Dynamic Grid:** 9 distinct data sectors that auto-scale to your terminal window.
* **Cross-Platform:** Hardened to run on both Linux systems and Apple Silicon (M-Series) without crashing on restricted hardware sensors.
* **Live Telemetry:** Real-time network speeds, disk I/O, process tracking, and a live EKG monitor.
* **Customizable:** Fully tweakable colors, system names, and user aliases via `config.json`.

---

## Installation

1. Activate your virtual environment (e.g., `source venv/bin/activate.fish`).
2. Install the required telemetry and rendering dependencies:
   `pip install -r requirements.txt`

---

## Execution & OS-Specific Instructions

### macOS (Apple Silicon & Intel)
Apple's Darwin kernel heavily restricts access to hardware and network telemetry. 
* **Run as root (sudo)** to prevent `[DENIED]` errors in the Network Uplink panel and to ensure you can see all active system processes.
* *Note on Thermals:* macOS locks down SMC temperature readouts for non-Apple binaries. The HUD will automatically detect this and display `[ENCRYPTED]` in the telemetry panel to prevent kernel crashes.

`sudo python3 flatline.py`

### Linux (Arch, Debian, etc.)
Linux is far more permissive. You can run the script normally, but running as root grants deeper access to system-wide network sockets.

`# Standard run`
`python3 flatline.py`

`# Run as root to see ALL established network connections across all users`
`sudo python3 flatline.py`

*Note: If your hardware temperatures aren't showing up on Linux, ensure you have `lm_sensors` installed and have run `sudo sensors-detect`.*

---

## Configuration

All visual and operational settings are controlled via `config.json`. If the file is deleted or broken, the HUD will automatically fallback to default green/red hacker settings.

* `system_name`: The header title (e.g., "GULFSTREAM C-D OVERRIDE")
* `auth_user`: Your displayed handle (e.g., "BRAGI")
* `refresh_rate`: How fast the data updates (Default is `10`. Increase for more chaos, decrease to save CPU).
* `colors`: Accepts standard `rich` color tags (`green`, `red`, `cyan`, `magenta`, `bright_green`, etc.)
* `ekg`: Toggle the ASCII heart monitor animation `true` or `false`.

---

## Quick Launch Aliases

No one wants to type out the full python execution path during a cyber breach. Add an alias to your shell config so you can launch the HUD with a single word.

### Fish Shell (Arch / Custom Setup)
Open your config:
`nano ~/.config/fish/config.fish`

Add this line to the bottom (adjust the path to wherever you saved the folder):
`alias flatline="sudo python3 ~/Desktop/flatline_hud/flatline.py"`

Save, restart your terminal, and simply type `flatline` to jack into the mainframe.

### Zsh (Default macOS)
If you deploy this to a standard macOS environment using Zsh, open the config:
`nano ~/.zshrc`

Add the alias to the bottom of the file:
`alias flatline="sudo python3 ~/Desktop/flatline_hud/flatline.py"`

Save the file, then reload the terminal profile by running:
`source ~/.zshrc`

Type `flatline` to execute.
EOF
