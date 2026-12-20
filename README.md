# Vestaboard Display Controller

A Python-based controller for Vestaboard that displays personalized real-time information including weather, time tracking, and custom counters. Saves $7/month by avoiding Vestaboard's subscription service

![Vestaboard Display](vestaboard_display.jpg)

## What It Does

This script updates the Vestaboard every 20 minutes:
- **Current Weather**: Temperature and UV index for your location
- **Work/Activity Time**: Fetches time data from [cat work tracker](https://tylerbarron.com/CatTracker). When the cats have logged more than 30 minutes and one cat accounts for 80%+ of that time, the line credits that cat by name (`Tuni:` / `Checo:`) instead of the generic `Cats:`.
- **Custom Date Counter**: Tracks time since a specified date (months or weeks format)
- **Quiet Hours**: Automatically pauses updates during nighttime (11 PM - 6 AM)

## Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure API Keys**:
   Create a `config.py` file in the same directory (you can copy `config.example.py`):

3. **Get API Keys**:
   - **Vestaboard**: Get your Read/Write key from [Vestaboard API](https://www.vestaboard.com/)
   - **Weather**: Sign up for a free API key at [OpenWeatherMap](https://openweathermap.org/api). The UV index comes from [Open-Meteo](https://open-meteo.com/), which needs no key.

4. **Customize Your Display**:
   - Date tracking: Edit your dates, counter label, and format (months/weeks) in `config.py`
   - Custom API endpoints, update interval, and quiet hours: Edit the constants near the top of `vestaboard.py`

## Running Tests

```bash
python -m unittest test_vestaboard
```

## Running the Script

**Manual Start**:
```bash
python vestaboard.py
```

**Automatic Monitoring** (using the included monitor script):
```bash
chmod +x monitor_script.sh
./monitor_script.sh
```

Add to crontab so it starts after a reboot and restarts if it dies or hangs (the script restarts the service if its log hasn't grown in 2 hours):
```bash
* * * * * /path/to/monitor_script.sh
```

The script logs to stderr; `monitor_script.sh` appends that to `vestaboard.log`. To rotate the log, install the included logrotate config:
```bash
sudo cp vestaboard.logrotate /etc/logrotate.d/vestaboard
```

## Deployment (Raspberry Pi)

This project runs on **`pi2` (`raspberrypi2.local`)** under `/home/admin/Vestaboard` as a git checkout of `trbarron/vestaboard` (`main`). `config.py` (API keys) lives only on the Pi (mode `600`, git-ignored).

For current host details, IPs, watchdogs, monitoring, and full troubleshooting steps, see `~/docs/home-lab/pi2-catfinder-vestaboard.md` and `~/docs/home-lab/runbook.md`.

### Deploying changes

Push to `main`, then pull on `pi2` and restart the process (cron restarts `vestaboard.py` within a minute):

```bash
ssh pi2 'cd ~/Vestaboard && git pull --ff-only && pkill -f "Vestaboard/vestaboard.py"'
```
