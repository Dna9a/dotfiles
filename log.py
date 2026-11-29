#!/usr/bin/env python3
"""
Enhanced Logtime Tracker for 42 School - 120h target, precise hours+minutes
Fixed session time calculation and improved error handling
"""

import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

import os
import sys
import time
import json
import subprocess
import requests
from datetime import date, datetime, timedelta
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Dict, List, Tuple


@dataclass
class Config:
    API_URL = "https://logtime-med.1337.ma/api/get_log"
    TARGET_HOURS = 120
    REQUEST_TIMEOUT = 15
    MAX_RETRIES = 3
    RETRY_DELAY = 1
    HEADERS = {"Content-Type": "application/json", "User-Agent": "LogTimeTracker/2.5"}
    CACHE_FILE = Path.home() / ".logtime_cache.json"
    CACHE_DURATION = 300  # seconds


@dataclass
class Colors:
    PURPLE = "\033[95m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    ORANGE = "\033[38;5;208m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


@dataclass
class CacheEntry:
    data: Dict
    timestamp: float
    key: str


class CacheManager:
    def __init__(self, cache_file: Path, duration: int):
        self.cache_file = cache_file
        self.duration = duration
        self.cache = self._load_cache()

    def _load_cache(self) -> Dict[str, CacheEntry]:
        if not self.cache_file.exists():
            return {}
        try:
            with open(self.cache_file, "r") as f:
                raw = json.load(f)
            cache = {}
            for k, v in raw.items():
                if time.time() - v["timestamp"] < self.duration:
                    cache[k] = CacheEntry(**v)
            return cache
        except Exception as e:
            print(f"Warning: Could not load cache: {e}", file=sys.stderr)
            return {}

    def _save_cache(self):
        try:
            raw = {
                k: {"data": v.data, "timestamp": v.timestamp, "key": v.key}
                for k, v in self.cache.items()
            }
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.cache_file, "w") as f:
                json.dump(raw, f)
        except Exception as e:
            print(f"Warning: Could not save cache: {e}", file=sys.stderr)

    def get(self, key: str) -> Optional[Dict]:
        entry = self.cache.get(key)
        if entry and time.time() - entry.timestamp < self.duration:
            return entry.data
        return None

    def set(self, key: str, data: Dict):
        self.cache[key] = CacheEntry(data=data, timestamp=time.time(), key=key)
        self._save_cache()

    def clear(self):
        self.cache = {}
        if self.cache_file.exists():
            self.cache_file.unlink()


class SessionTracker:
    """Track live login sessions - FIXED to use earliest login only"""

    def __init__(self):
        self.earliest_login = self._detect_earliest_session()

    def _detect_earliest_session(self) -> Optional[datetime]:
        """Get the earliest login time from all active sessions"""
        try:
            result = subprocess.run(["who"], capture_output=True, text=True, timeout=5)
            sessions = []
            current_year = datetime.now().year

            for line in result.stdout.strip().splitlines():
                if not line:
                    continue
                parts = line.split()
                if len(parts) >= 5:
                    try:
                        month, day, time_str = parts[2], int(parts[3]), parts[4]
                        login_date = datetime.strptime(
                            f"{month} {day} {current_year} {time_str}", "%b %d %Y %H:%M"
                        )
                        sessions.append(login_date)
                    except (ValueError, IndexError):
                        continue

            return min(sessions) if sessions else None
        except Exception as e:
            print(f"Warning: Could not detect sessions: {e}", file=sys.stderr)
            return None

    def get_total_session_time(self) -> float:
        """Return hours from earliest session (fractional hours) - FIXED"""
        if not self.earliest_login:
            return 0.0

        now = datetime.now()
        total_seconds = max(0, (now - self.earliest_login).total_seconds())
        return total_seconds / 3600

    def get_session_start(self) -> Optional[str]:
        """Return formatted session start time"""
        if self.earliest_login:
            return self.earliest_login.strftime("%H:%M")
        return None


class LogTimeTracker:
    def __init__(self, username: Optional[str] = None, debug: bool = False):
        self.username = username or self._get_user()
        self.current_user = self._get_user()
        self.is_self = self.username == self.current_user
        self.debug = debug
        self.today = date.today()
        self.config = Config()
        self.colors = Colors()
        self.cache_manager = CacheManager(
            self.config.CACHE_FILE, self.config.CACHE_DURATION
        )
        self.session_tracker = SessionTracker() if self.is_self else None

    def _get_user(self) -> str:
        methods = [
            lambda: os.getenv("USER"),
            lambda: os.getenv("LOGNAME"),
            lambda: subprocess.getoutput("whoami").strip(),
            lambda: subprocess.getoutput("id -un").strip(),
            lambda: (
                subprocess.getoutput("users").split()[0]
                if subprocess.getoutput("users").split()
                else None
            ),
        ]
        for m in methods:
            try:
                u = m()
                if u and u.strip():
                    return u.strip()
            except Exception:
                continue
        return "unknown_user"

    def _get_period_dates(self) -> Tuple[date, date]:
        """Calculate the current period (28th to 27th)"""
        today = self.today
        if today.day >= 28:
            start = date(today.year, today.month, 28)
            next_month = 1 if today.month == 12 else today.month + 1
            next_year = today.year + 1 if today.month == 12 else today.year
            end = date(next_year, next_month, 27)
        else:
            prev_month = 12 if today.month == 1 else today.month - 1
            prev_year = today.year - 1 if today.month == 1 else today.year
            start = date(prev_year, prev_month, 28)
            end = date(today.year, today.month, 27)
        return start, end

    def _make_api_request(self, start: date, end: date) -> Optional[Dict]:
        """Make API request with caching and retry logic"""
        key = f"{self.username}_{start}_{end}"
        cached = self.cache_manager.get(key)
        if cached:
            return cached

        payload = {
            "login": self.username,
            "startDate": f"{start}T00:00:00.000Z",
            "endDate": f"{end}T23:59:59.999Z",
        }

        for attempt in range(self.config.MAX_RETRIES):
            try:
                r = requests.post(
                    self.config.API_URL,
                    headers=self.config.HEADERS,
                    json=payload,
                    timeout=self.config.REQUEST_TIMEOUT,
                    verify=False,
                )
                r.raise_for_status()
                data = r.json()
                self.cache_manager.set(key, data)
                return data
            except requests.exceptions.RequestException as e:
                if attempt == self.config.MAX_RETRIES - 1:
                    print(
                        f"{self.colors.RED}Error: API request failed after {self.config.MAX_RETRIES} attempts{self.colors.RESET}",
                        file=sys.stderr,
                    )
                    return None
                time.sleep(self.config.RETRY_DELAY)
        return None

    def _extract_hours(self, data: Optional[Dict]) -> float:
        """Extract hours from API response - API returns whole hours only"""
        try:
            if not data:
                return 0.0
            members = data.get("hydra:member", [])
            if not members:
                return 0.0
            hours = float(members[0].get("totalHours", 0))
            return max(0.0, hours)
        except (KeyError, ValueError, IndexError, TypeError) as e:
            print(f"Warning: Could not extract hours: {e}", file=sys.stderr)
            return 0.0

    def _format_time(self, hours: float) -> str:
        """Format hours as 'Xh Ym'"""
        if hours < 0:
            hours = 0
        h = int(hours)
        m = int(round((hours - h) * 60))
        if m == 60:
            h += 1
            m = 0

        if m == 0:
            return f"{h}h"
        return f"{h}h {m:02d}m"

    def _calculate_days_left(self) -> Tuple[int, int, int]:
        """Calculate days, hours, minutes left in period"""
        _, end_date = self._get_period_dates()
        end_datetime = datetime.combine(end_date, datetime.max.time())
        now = datetime.now()

        if now >= end_datetime:
            return 0, 0, 0

        delta = end_datetime - now
        days = delta.days
        hours = delta.seconds // 3600
        minutes = (delta.seconds % 3600) // 60
        return days, hours, minutes

    def _progress_bar(self, current: float, target: float, width=50) -> str:
        """Generate colored progress bar"""
        percent = min(100, (current / target) * 100 if target > 0 else 100)
        filled = int(percent * width / 100)
        bar = "█" * filled + "░" * (width - filled)

        if percent >= 100:
            color = self.colors.GREEN
        elif percent >= 75:
            color = self.colors.YELLOW
        elif percent >= 50:
            color = self.colors.ORANGE
        else:
            color = self.colors.RED

        return f"{color}[{bar}]{self.colors.RESET} {percent:.1f}%"

    def run(self):
        """Main execution method"""
        start, end = self._get_period_dates()

        # Fetch data
        today_data = self._make_api_request(self.today, self.today)
        period_data = self._make_api_request(start, end)

        # DEBUG mode (optional)
        if self.debug:
            print(f"\n{self.colors.CYAN}{'='*70}")
            print(f"DEBUG: Raw API Response for TODAY ({self.today})")
            print(f"{'='*70}{self.colors.RESET}")
            print(json.dumps(today_data, indent=2))

            print(f"\n{self.colors.CYAN}{'='*70}")
            print(f"DEBUG: Raw API Response for PERIOD ({start} to {end})")
            print(f"{'='*70}{self.colors.RESET}")
            print(json.dumps(period_data, indent=2))
            print(f"\n{self.colors.CYAN}{'='*70}{self.colors.RESET}\n")

        # Extract hours
        today_hours = self._extract_hours(today_data)
        period_hours = self._extract_hours(period_data)

        # Session tracking
        session_hours = 0.0
        if self.session_tracker:
            session_hours = self.session_tracker.get_total_session_time()

        # Calculate metrics
        days_left, hours_left, minutes_left = self._calculate_days_left()
        hours_remaining = max(0, self.config.TARGET_HOURS - period_hours)
        total_time_left_hours = (
            days_left * 24 + hours_left + minutes_left / 60
        ) - session_hours
        required_daily = (
            hours_remaining / (total_time_left_hours / 24)
            if total_time_left_hours > 0
            else 0
        )

        # Header
        print(f"\n{self.colors.ORANGE}{self.colors.BOLD}{'='*70}{self.colors.RESET}")
        print(
            f"{self.colors.ORANGE}{self.colors.BOLD}🕰️  LOGTIME TRACKER - 42 School 🐪{self.colors.RESET}"
        )
        print(f"{self.colors.ORANGE}{self.colors.BOLD}{'='*70}{self.colors.RESET}\n")
        print(f"{self.colors.CYAN}User:{self.colors.RESET} {self.username}")

        if not self.is_self:
            print(
                f"{self.colors.YELLOW}⚠️  Viewing another user's data (session tracking disabled){self.colors.RESET}"
            )

        print(
            f"{self.colors.CYAN}Date:{self.colors.RESET} {self.today.strftime('%A, %B %d, %Y')}"
        )
        print(
            f"{self.colors.CYAN}Period:{self.colors.RESET} {start.strftime('%b %d')} → {end.strftime('%b %d, %Y')}"
        )

        if self.session_tracker:
            session_start = self.session_tracker.get_session_start()
            if session_start:
                print(
                    f"{self.colors.CYAN}Session started:{self.colors.RESET} {session_start}"
                )

        print(f"\n{self.colors.ORANGE}📊 LOGGED HOURS{self.colors.RESET}")
        print(f"{'─'*70}")
        print(
            f"Today's logged hours       : {self.colors.BOLD}{self._format_time(today_hours)}{self.colors.RESET}"
        )

        if self.session_tracker:
            print(
                f"Current session time       : {self.colors.BOLD}{self._format_time(session_hours)}{self.colors.RESET}"
            )

        print(
            f"Total period hours         : {self.colors.BOLD}{self._format_time(period_hours)}{self.colors.RESET}"
        )

        if self.session_tracker and session_hours > 0:
            print(
                f"Projected (with session)   : {self.colors.BOLD}{self._format_time(period_hours + session_hours)}{self.colors.RESET}"
            )

        print(
            f"Target hours               : {self.colors.BOLD}{self._format_time(self.config.TARGET_HOURS)}{self.colors.RESET}"
        )
        print(
            f"Hours remaining            : {self.colors.BOLD}{self._format_time(hours_remaining)}{self.colors.RESET}"
        )

        print(f"\n{self.colors.ORANGE}📈 PROGRESS{self.colors.RESET}")
        print(f"{'─'*70}")
        print(f"{self._progress_bar(period_hours, self.config.TARGET_HOURS)}")

        print(f"\n{self.colors.ORANGE}⏱️  TIME ANALYSIS{self.colors.RESET}")
        print(f"{'─'*70}")
        print(
            f"Time remaining in period   : {self.colors.BOLD}{days_left}d {hours_left}h {minutes_left}m{self.colors.RESET}"
        )
        print(
            f"Required daily average     : {self.colors.BOLD}{self._format_time(required_daily)}{self.colors.RESET} per day"
        )

        # Status and recommendations
        print(f"\n{self.colors.ORANGE}💡 STATUS{self.colors.RESET}")
        print(f"{'─'*70}")

        if total_time_left_hours <= 0:
            print(f"{self.colors.RED}⏰ Period has ended!{self.colors.RESET}")
        elif required_daily <= 0:
            print(
                f"{self.colors.GREEN}🎯 Congratulations! Target achieved!{self.colors.RESET}"
            )
        elif required_daily <= 4:
            print(
                f"{self.colors.GREEN}✅ Excellent! You're in great shape: {self._format_time(required_daily)}/day{self.colors.RESET}"
            )
        elif required_daily <= 6:
            print(
                f"{self.colors.YELLOW}📈 Good progress! Stay consistent: {self._format_time(required_daily)}/day{self.colors.RESET}"
            )
        elif required_daily <= 8:
            print(
                f"{self.colors.ORANGE}⚡ Attention needed! Increase focus: {self._format_time(required_daily)}/day{self.colors.RESET}"
            )
        else:
            print(
                f"{self.colors.RED}🔥 CRITICAL! Urgent action required: {self._format_time(required_daily)}/day!{self.colors.RESET}"
            )


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Enhanced Logtime Tracker for 42 School",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example: python logtime_tracker.py username",
    )
    parser.add_argument("username", nargs="?", help="Username (default: current user)")
    parser.add_argument(
        "--clear-cache", action="store_true", help="Clear the cache and exit"
    )
    parser.add_argument("--debug", action="store_true", help="Show raw API responses")
    parser.add_argument("--version", action="version", version="Logtime Tracker v2.5")
    args = parser.parse_args()

    if args.clear_cache:
        cache_file = Config.CACHE_FILE
        if cache_file.exists():
            cache_file.unlink()
            print(f"{Colors.GREEN}✓ Cache cleared successfully{Colors.RESET}")
        else:
            print(f"{Colors.YELLOW}No cache file found{Colors.RESET}")
        sys.exit(0)

    try:
        tracker = LogTimeTracker(args.username, debug=args.debug)
        tracker.run()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Interrupted by user{Colors.RESET}")
        sys.exit(0)
    except Exception as e:
        print(f"{Colors.RED}Error: {e}{Colors.RESET}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
