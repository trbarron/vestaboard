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
   - Edit API endpoints and quiet hours in `vestaboard.py`. Change the scheduled interval in `vestaboard.timer`. The Python interval only affects the manual loop.

## Running Tests

```bash
python -m unittest test_vestaboard
```

## Running the Script

**Manual Start**:
```bash
python vestaboard.py          # continuous loop
python vestaboard.py --once   # single update cycle
```

**Automatic Scheduling (systemd timer)**:

Install `vestaboard.service` and `vestaboard.timer` so systemd runs a single
update every 20 minutes (`TimeoutStartSec=60` aborts any hung network call) and
captures logs in `journald`. The timer stays active between runs. The service
exits successfully after cloud acceptance or a quiet-hours skip. A failed
submission exits with status 1 and the timer tries again at its next interval.

```bash
sudo install -m 644 vestaboard.service vestaboard.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now vestaboard.timer
```

Check logs with:
```bash
journalctl -u vestaboard.service -n 50 --no-pager
```

## Deployment (`trb-nuc`)

This project runs on **`trb-nuc`** under `/home/trb/Vestaboard` as a git checkout of `trbarron/vestaboard` (`main`). `config.py` (API keys) lives only on `trb-nuc` (mode `600`, git-ignored).

For current host details, monitoring, and troubleshooting steps, see `~/docs/home-lab/trb-nuc.md`, `~/docs/home-lab/pi2-catfinder-vestaboard.md`, and `~/docs/home-lab/runbook.md`.

### Deploying changes

Push to `main`, then pull on `trb-nuc` and trigger a test run:

```bash
ssh nuc 'cd ~/Vestaboard && git pull --ff-only && sudo systemctl start vestaboard.service'
```
