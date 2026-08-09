import psutil
import time
import random
import string
import os
import platform
import json
from datetime import timedelta
from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

# --- LOAD CONFIG ---
CFG = {
    "system_name": "GULFSTREAM C-D OVERRIDE",
    "auth_user": "BRAGI",
    "refresh_rate": 10,
    "colors": {
        "primary": "green",
        "secondary": "bright_green",
        "alert": "red",
        "warning": "yellow"
    },
    "ekg": {"enabled": True}
}

try:
    with open("config.json", "r") as f:
        user_cfg = json.load(f)
        CFG.update(user_cfg)
except Exception:
    pass # Fallback to defaults if file missing/broken

C1 = CFG["colors"]["primary"]
C2 = CFG["colors"]["secondary"]
CA = CFG["colors"]["alert"]
CW = CFG["colors"]["warning"]

# --- GLOBALS ---
HEX_STREAM = []
LAST_NET = {"time": time.time(), "tx": 0, "rx": 0}
LAST_DISK = {"time": time.time(), "rd": 0, "wr": 0}
TICK = 0

def create_layout(term_height):
    rem_height = term_height - 3
    row1_h = rem_height // 3
    row2_h = rem_height // 3
    row3_h = rem_height - (row1_h + row2_h)

    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="row1", size=row1_h),
        Layout(name="row2", size=row2_h),
        Layout(name="row3", size=row3_h)
    )
    
    layout["row1"].split_row(
        Layout(name="sys_core", ratio=1),
        Layout(name="threads", ratio=2),
        Layout(name="network", ratio=1)
    )
    layout["row2"].split_row(
        Layout(name="memory", ratio=1),
        Layout(name="hex_dump", ratio=2),
        Layout(name="data_banks", ratio=1)
    )
    layout["row3"].split_row(
        Layout(name="telemetry", ratio=1),
        Layout(name="auth_logs", ratio=2),
        Layout(name="disk_io", ratio=1)
    )
    return layout

def random_hex(length):
    return "".join(random.choice(string.hexdigits) for _ in range(length)).upper()

def get_header():
    uptime = timedelta(seconds=time.time() - psutil.boot_time())
    uptime_str = str(uptime).split('.')[0]
    blink = f"bold {C2}" if int(time.time() * 4) % 2 == 0 else f"bold {C1}"
    
    grid = Table.grid(expand=True)
    grid.add_column(justify="left", ratio=1, no_wrap=True)
    grid.add_column(justify="center", ratio=2, no_wrap=True)
    grid.add_column(justify="right", ratio=1, no_wrap=True)
    
    sys_name = CFG["system_name"]
    grid.add_row(
        f"[{blink}]> SYS_UPLINK: ONLINE[/]", 
        f"[bold {C2}]=== {sys_name} ===[/]", 
        f"[{blink}]> CLOCK: {uptime_str}[/]"
    )
    return Panel(grid, style=C1, border_style=C2, height=3)

def fill_table(table, lines, limit):
    for i in range(min(len(lines), limit)):
        table.add_row(*lines[i])
    return table

def get_sys_core_panel(limit):
    table = Table(box=None, expand=True, show_header=False)
    table.add_column("LBL", style=f"bold {C1}", no_wrap=True)
    table.add_column("DAT", style=C2, justify="right", no_wrap=True)
    
    lines = []
    try:
        load = os.getloadavg()
        lines.append((">>> LOAD_AVG", f"{load[0]:.2f} {load[1]:.2f} {load[2]:.2f}"))
    except:
        pass
        
    stats = psutil.cpu_stats()
    lines.append((">>> CTX_SW", f"{getattr(stats, 'ctx_switches', 0):,}"))
    lines.append((">>> INTRPT", f"{getattr(stats, 'interrupts', 0):,}"))
    lines.append((">>> SYS_CALL", f"{getattr(stats, 'syscalls', 0):,}"))
    lines.append(("", ""))
    
    percents = psutil.cpu_percent(interval=None, percpu=True)
    for i, pct in enumerate(percents):
        bar = "█" * int(pct / 10) + "_" * (10 - int(pct / 10))
        lines.append((f"  CR_{i:02d}", f"{pct:05.1f}% [{bar}]"))
        
    fill_table(table, lines, limit)
    return Panel(table, title=f"[bold {C1}]< KERNEL_OPS >", border_style=C1)

def get_threads_panel(limit):
    table = Table(box=None, expand=True, show_header=True)
    table.add_column("PID", style=C1, no_wrap=True)
    table.add_column("USER", style=C1, no_wrap=True)
    table.add_column("S", style=CW, no_wrap=True)
    table.add_column("CPU%", justify="right", style=f"bold {C2}", no_wrap=True)
    table.add_column("MEM%", justify="right", style=C1, no_wrap=True)
    table.add_column("COMMAND", style=C2, no_wrap=True)

    procs = []
    for p in psutil.process_iter(['pid', 'username', 'status', 'cpu_percent', 'memory_percent', 'name']):
        try:
            info = p.info
            if info['cpu_percent'] is None: info['cpu_percent'] = 0.0
            if info['memory_percent'] is None: info['memory_percent'] = 0.0
            procs.append(info)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
            
    procs = sorted(procs, key=lambda p: p['cpu_percent'], reverse=True)
    
    max_rows = max(0, limit - 1)
    for p in procs[:max_rows]:
        user = str(p['username'])[:6] if p['username'] else "SYS"
        status = str(p['status'])[:1].upper() if p['status'] else "U"
        table.add_row(
            f"{p['pid']:05d}", 
            user, status,
            f"{p['cpu_percent']:04.1f}", f"{p['memory_percent']:04.1f}",
            str(p['name'])
        )
        
    return Panel(table, title=f"[bold {C1}]< ACTIVE_THREADS >", border_style=C1)

def get_network_panel(limit):
    global LAST_NET
    table = Table(box=None, expand=True, show_header=False)
    table.add_column("1", style=f"bold {C1}", no_wrap=True)
    table.add_column("2", style=C2, justify="right", no_wrap=True)
    
    net = psutil.net_io_counters()
    now = time.time()
    elapsed = now - LAST_NET["time"]
    
    tx_speed = (net.bytes_sent - LAST_NET["tx"]) / elapsed if elapsed > 0 else 0
    rx_speed = (net.bytes_recv - LAST_NET["rx"]) / elapsed if elapsed > 0 else 0
    LAST_NET = {"time": now, "tx": net.bytes_sent, "rx": net.bytes_recv}
    
    lines = [
        (">>> TX_RATE", f"{tx_speed / 1024 / 1024:.2f} MB/s"),
        (">>> RX_RATE", f"{rx_speed / 1024 / 1024:.2f} MB/s"),
        (">>> PKT_SENT", f"{net.packets_sent:,}"),
        (">>> PKT_RECV", f"{net.packets_recv:,}"),
        (">>> ERR_IN", f"{net.errin}"),
        (">>> ERR_OUT", f"{net.errout}"),
        ("", ""),
        (">>> CONNECTIONS", "")
    ]
    
    try:
        conns = [c for c in psutil.net_connections('inet')]
        est = len([c for c in conns if c.status == 'ESTABLISHED'])
        wait = len([c for c in conns if c.status == 'TIME_WAIT'])
        lines.append(("  ESTABLISHED", f"{est}"))
        lines.append(("  TIME_WAIT", f"{wait}"))
        for c in conns:
            if c.status == 'ESTABLISHED' and c.raddr:
                lines.append((f"  {c.laddr.port} ->", f"{c.raddr.ip[-7:]}"))
    except (psutil.AccessDenied, PermissionError, OSError):
        lines.append(("  ROOT_REQ", f"[{CA}]DENIED[/]"))

    fill_table(table, lines, limit)
    return Panel(table, title=f"[bold {C1}]< SATELLITE_UPLINK >", border_style=C1)

def get_memory_panel(limit):
    table = Table(box=None, expand=True, show_header=False)
    table.add_column("L", style=f"bold {C1}", no_wrap=True)
    table.add_column("D", style=C2, justify="right", no_wrap=True)
    
    mem = psutil.virtual_memory()
    swp = psutil.swap_memory()
    
    lines = [
        (">>> RAM_ALLOC", f"{mem.percent:05.1f}% [{random_hex(4)}]"),
        ("  TOTAL", f"{mem.total / (1024**3):.1f}G"),
        ("  USED", f"{mem.used / (1024**3):.1f}G"),
        ("  FREE", f"{mem.free / (1024**3):.1f}G"),
        ("  BUFFERS", f"{getattr(mem, 'buffers', 0) / (1024**3):.1f}G"),
        ("  CACHED", f"{getattr(mem, 'cached', 0) / (1024**3):.1f}G"),
        ("", ""),
        (">>> SWP_ALLOC", f"{swp.percent:05.1f}% [{random_hex(4)}]"),
        ("  TOTAL", f"{swp.total / (1024**3):.1f}G"),
        ("  USED", f"{swp.used / (1024**3):.1f}G"),
        ("  PAGE_IN", f"{swp.sin / (1024**2):.1f}M"),
        ("  PAGE_OUT", f"{swp.sout / (1024**2):.1f}M"),
    ]
    fill_table(table, lines, limit)
    return Panel(table, title=f"[bold {C1}]< MEMORY_BANKS >", border_style=C1)

def get_hex_dump_panel(limit):
    global HEX_STREAM
    prefix = random.choice([
        f"> 0x{random_hex(12)}", 
        f"> SEG_FAULT 0x{random_hex(4)}",
        f"> TRK_{random.randint(10,99)}.{random.randint(100,999)}"
    ])
    new_line = " ".join(random_hex(4) for _ in range(8))
    HEX_STREAM.append(f"{prefix}: {new_line}")
    
    if len(HEX_STREAM) > limit:
        HEX_STREAM = HEX_STREAM[-limit:]
        
    text = Text("\n".join(HEX_STREAM), style=f"bold {C2}")
    text.no_wrap = True
    return Panel(text, title=f"[bold {C1}]< DECRYPT_MATRIX >", border_style=C1)

def get_databanks_panel(limit):
    table = Table(box=None, expand=True, show_header=False)
    table.add_column("1", style=f"bold {C1}", no_wrap=True)
    table.add_column("2", style=C2, justify="right", no_wrap=True)
    
    lines = [(">>> MOUNT_POINTS", "USAGE")]
    try:
        partitions = psutil.disk_partitions(all=False)
        for p in partitions:
            if platform.system() == "Darwin" and p.mountpoint.startswith("/System/Volumes") and p.mountpoint != "/System/Volumes/Data":
                continue
            try:
                usage = psutil.disk_usage(p.mountpoint)
                mnt = p.mountpoint if p.mountpoint != '/' else 'ROOT'
                color = CA if usage.percent > 90 else C2
                lines.append((f"  {mnt[:10]}", f"[{color}]{usage.percent}%[/]"))
            except:
                pass
    except:
        pass
        
    fill_table(table, lines, limit)
    return Panel(table, title=f"[bold {C1}]< DATA_BANKS >", border_style=C1)

def get_telemetry_panel(limit):
    table = Table(box=None, expand=True, show_header=False)
    table.add_column("1", style=f"bold {C1}", no_wrap=True)
    table.add_column("2", style=C2, justify="right", no_wrap=True)
    
    lines = []
    
    # EKG Heart Monitor Component
    if CFG["ekg"]["enabled"]:
        ekg_pattern = r"___/\___/|\___/\_________"
        width = 25
        ekg_display = (ekg_pattern * 5)[TICK % len(ekg_pattern) : TICK % len(ekg_pattern) + width]
        
        colored_ekg = ""
        for char in ekg_display:
            if char in "/\\|":
                colored_ekg += f"[{CA}]{char}[/]"
            else:
                colored_ekg += f"[{C1}]{char}[/]"
                
        heart_icon = f"[{CA}]<3[/]" if TICK % 4 < 2 else ""
        lines.append((">>> VITAL_MONITOR", heart_icon))
        lines.append((colored_ekg, ""))
        lines.append(("", ""))
    
    lines.append((">>> HARDWARE", ""))
    if hasattr(psutil, "sensors_temperatures"):
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    for entry in entries[:1]:
                        lines.append((f"  TMP_{name[:4].upper()}", f"{entry.current}°C"))
            elif platform.system() == "Darwin":
                lines.append(("  SMC_TMP", f"[{CA}]ENCRYPTED[/]"))
        except Exception:
            lines.append(("  SENSORS", f"[{CA}]OFFLINE[/]"))
    elif platform.system() == "Darwin":
        lines.append(("  SMC_TMP", f"[{CA}]ENCRYPTED[/]"))
                    
    lines.append(("", ""))
    lines.append((">>> OS_ENVIRONMENT", ""))
    lines.append(("  SYS", platform.system()))
    lines.append(("  REL", platform.release()[:12]))
    lines.append(("  ARCH", platform.machine()))

    fill_table(table, lines, limit)
    return Panel(table, title=f"[bold {C1}]< TELEMETRY >", border_style=C1)

def get_auth_logs_panel(limit):
    table = Table(box=None, expand=True, show_header=False)
    table.add_column("1", style=f"bold {C1}", no_wrap=True)
    table.add_column("2", style=C2, justify="left", no_wrap=True)
    table.add_column("3", style=C1, justify="right", no_wrap=True)
    
    lines = [(">>> USERS_LOGGED", "", "")]
    try:
        users = psutil.users()
        for u in users:
            term = u.terminal or "tty"
            host = u.host or "localhost"
            started = time.strftime("%H:%M", time.localtime(u.started))
            lines.append((f"  {u.name}", f"{term} @ {host[:10]}", started))
    except:
        lines.append(("  AUTH_ERR", "UNABLE TO READ", ""))
        
    lines.append(("", "", ""))
    lines.append((">>> SYS_INTEGRITY", "VERIFIED", f"[{C2}][OK][/]"))
    lines.append((">>> FIREWALL", "STRICT_DROP", f"[{C2}][OK][/]"))
    
    auth_usr = CFG["auth_user"]
    lines.append((">>> PRIMARY_USER", f"[{C2}]{auth_usr}[/]", ""))
    
    alert = f"[bold {CA}]!!! INTRUSION DETECTED !!![/]" if random.random() > 0.97 else f"[{C1}]ALL SYSTEMS NOMINAL[/]"
    lines.append(("", "", ""))
    lines.append((">>> ALERT_STATE", alert, ""))

    for i in range(min(len(lines), limit)):
        table.add_row(*lines[i])
        
    return Panel(table, title=f"[bold {C1}]< AUTH_LOGS >", border_style=C1)

def get_disk_io_panel(limit):
    global LAST_DISK
    table = Table(box=None, expand=True, show_header=False)
    table.add_column("1", style=f"bold {C1}", no_wrap=True)
    table.add_column("2", style=C2, justify="right", no_wrap=True)
    
    lines = []
    try:
        io = psutil.disk_io_counters()
        now = time.time()
        elapsed = now - LAST_DISK["time"]
        rd_speed = (io.read_bytes - LAST_DISK["rd"]) / elapsed if elapsed > 0 else 0
        wr_speed = (io.write_bytes - LAST_DISK["wr"]) / elapsed if elapsed > 0 else 0
        LAST_DISK = {"time": now, "rd": io.read_bytes, "wr": io.write_bytes}
        
        lines.append((">>> READ_RATE", f"{rd_speed / 1024 / 1024:.2f} MB/s"))
        lines.append((">>> WRITE_RATE", f"{wr_speed / 1024 / 1024:.2f} MB/s"))
        lines.append((">>> READ_OP", f"{io.read_count:,}"))
        lines.append((">>> WRITE_OP", f"{io.write_count:,}"))
        lines.append((">>> READ_TOT", f"{io.read_bytes / (1024**3):.1f} GB"))
        lines.append((">>> WRITE_TOT", f"{io.write_bytes / (1024**3):.1f} GB"))
    except:
        lines.append((">>> IO_STATS", f"[{CA}]UNAVAILABLE[/]"))

    fill_table(table, lines, limit)
    return Panel(table, title=f"[bold {C1}]< DISK_IO >", border_style=C1)

def main():
    global TICK
    try:
        term_size = os.get_terminal_size()
        term_height = term_size.lines
    except OSError:
        term_height = 30 
        
    layout = create_layout(term_height)
    psutil.cpu_percent(interval=0.1, percpu=True) 
    
    rf_rate = CFG.get("refresh_rate", 10)
    with Live(layout, refresh_per_second=rf_rate, screen=True):
        while True:
            try:
                current_height = os.get_terminal_size().lines
            except OSError:
                current_height = term_height

            if current_height != term_height:
                term_height = current_height
                layout = create_layout(term_height)
            
            rem_height = term_height - 3
            limit1 = max(1, (rem_height // 3) - 2)
            limit2 = max(1, (rem_height // 3) - 2)
            limit3 = max(1, (rem_height - (rem_height // 3) * 2) - 2)

            layout["header"].update(get_header())
            layout["sys_core"].update(get_sys_core_panel(limit1))
            layout["threads"].update(get_threads_panel(limit1))
            layout["network"].update(get_network_panel(limit1))
            layout["memory"].update(get_memory_panel(limit2))
            layout["hex_dump"].update(get_hex_dump_panel(limit2))
            layout["data_banks"].update(get_databanks_panel(limit2))
            layout["telemetry"].update(get_telemetry_panel(limit3))
            layout["auth_logs"].update(get_auth_logs_panel(limit3))
            layout["disk_io"].update(get_disk_io_panel(limit3))
            
            TICK += 1
            time.sleep(1.0 / rf_rate)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
