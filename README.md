# SQLiDumper for Termux — v2.0.0

A Python CLI rewrite of the original **SQLiDumper by AngelSecurityTeam**, redesigned for **Termux** on Android and any Linux environment. The original tool was a Windows-only .NET 4.0 WinForms binary with no source code. This version replicates and extends all core functionality in pure Python.

> **Disclaimer:** This tool is intended for **educational purposes and authorised penetration testing only**. Using it against systems you do not own or have explicit written permission to test is illegal. The authors accept no responsibility for misuse.

---

## Features

| Feature | Description |
|---|---|
| **Parallel multi-dork harvesting** | All dorks are searched across all engines simultaneously. URLs appear on-screen the instant they are found. |
| **Interactive URL selection** | After harvesting, a numbered list is shown. The user can scan all URLs, pick specific ones by number/range, or quit. |
| **Error-based SQLi detection** | Identifies injection points by matching known DB error strings in server responses. |
| **Time-based blind SQLi detection** | Detects blind injection by measuring server response delay after `SLEEP()` payloads. |
| **Multi-threaded scanning** | Configurable thread count for fast parallel scanning of large URL lists. |
| **Full DB extraction pipeline** | Automatically determines column count, finds reflected columns, then dumps: version/user/database → all databases → all tables → all columns → all row data. |
| **Per-table CSV output** | Each table is written to its own `.csv` file, organised in `<save_dir>/<host>/<database>/` folders. |
| **User-specified save path** | After finding vulnerabilities, the tool asks where to save files. On Termux the default is `/sdcard/SQLiDumper`. |
| **HTTP/SOCKS proxy support** | Load, test, and rotate through a proxy list to avoid IP blocking during dorking and scanning. |
| **JSON config file** | All settings (threads, timeout, payloads, engines) live in `config.json` for easy editing. |

---

## Installation (Termux)

```bash
# 1. Clone the repository
git clone https://github.com/MissDaze/SQLiDumper-AngelSecurityTeam
cd SQLiDumper-AngelSecurityTeam

# 2. Run the one-command installer
bash install.sh
```

### Manual Installation

```bash
pkg update && pkg upgrade -y
pkg install python -y
pip install requests beautifulsoup4
chmod +x sqldumper.py
```

---

## Usage

```
usage: sqldumper.py [-h] [-d DORK] [-l FILE] [-t URL] [-L FILE]
                    [--threads N] [--no-scan] [--no-dump]
                    [--proxy-list FILE] [--test-proxies] [--save-dir DIR]
```

### Arguments

| Argument | Description |
|---|---|
| `-d DORK` | Single dork string to search. |
| `-l FILE` | File with one dork per line (all searched in parallel). |
| `-t URL` | Single target URL to scan directly (skips dorking). |
| `-L FILE` | File with one URL per line (skips dorking). |
| `--threads N` | Override thread count from config (default: 10). |
| `--no-scan` | Harvest URLs only — save to `harvested_urls.txt` and exit. |
| `--no-dump` | Scan only — do not attempt DB extraction. |
| `--proxy-list FILE` | File with proxies in `ip:port` format. |
| `--test-proxies` | Test proxies from `--proxy-list` and exit. |
| `--save-dir DIR` | Skip the interactive save-path prompt and use this directory. |

---

## Typical Workflow

### 1. Harvest URLs from multiple dorks

```bash
python sqldumper.py -l dorks.txt
```

URLs appear on-screen as they are found across all engines simultaneously:

```
[~] [google] http://example.com/page.php?id=5
[~] [bing]   http://site.org/news.php?nid=12
...
[+] Dorking complete — 47 unique URL(s) found.
```

### 2. Select which URLs to scan

```
────────────────────────────────────────────────────────────
  HARVESTED URLS  (47 found)
────────────────────────────────────────────────────────────
  [   1]  http://example.com/page.php?id=5
  [   2]  http://site.org/news.php?nid=12
  ...
────────────────────────────────────────────────────────────

  Options:
    A  — Scan ALL URLs
    1,3,5-8  — Scan selected URLs (numbers or ranges)
    Q  — Quit

  Your choice: 1,3,5-8
```

### 3. Scanning and extraction

Confirmed vulnerabilities are shown in real-time. Once scanning completes, the tool asks where to save the dump:

```
[V] FOUND: http://example.com/page.php?id=5  [Error-based]  param=id

  ────────────────────────────────────────────────────────────
  SAVE LOCATION
  ────────────────────────────────────────────────────────────
  Default: /sdcard/SQLiDumper

  Enter save path (or press Enter for default):
```

The full extraction pipeline then runs automatically:

```
[*] Stage 1/7 — Determining column count (ORDER BY)...
[+] Column count: 3
[*] Stage 2/7 — Locating reflected column...
[+] Visible column: 1
[*] Stage 3/7 — Extracting server info...
[D]   version: 8.0.22
[D]   database: mydb
[D]   user: root@localhost
[*] Stage 4/7 — Enumerating databases...
[*] Stage 5/7 — Enumerating tables...
[*] Stage 6/7 — Enumerating columns...
[*] Stage 7/7 — Dumping data...
[+] Table dump written → /sdcard/SQLiDumper/example.com/mydb/users.csv  (42 rows)
```

---

## Output Structure

```
<save_dir>/
  <hostname>/
    summary.txt          ← server info + table/row counts
    <database>/
      <table>.csv        ← one CSV per table
      ...
```

---

## Configuration (`config.json`)

Generated automatically on first run. Key settings:

```json
{
    "threads": 10,
    "timeout": 20,
    "blind_sleep_time": 5,
    "dork_page_limit": 5,
    "search_engines": {
        "google":     "https://www.google.com/search?q={dork}&start={page}",
        "bing":       "https://www.bing.com/search?q={dork}&first={page}",
        "duckduckgo": "https://duckduckgo.com/html/?q={dork}&s={page}"
    }
}
```

---

## Credits

- Original tool: **SQLiDumper by AngelSecurityTeam**
- Termux port: Rewritten in Python for cross-platform CLI use.
