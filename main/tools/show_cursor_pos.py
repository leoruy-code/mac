#!/usr/bin/env python3
"""
Simple utility to show current mouse cursor coordinates in the console.

Usage:
  python show_cursor_pos.py         # prints coordinates continuously until Ctrl+C
  python show_cursor_pos.py --interval 0.1
  python show_cursor_pos.py --once  # prints one coordinate and exits

This uses pyautogui (already in project requirements).
"""

import time
import argparse
import pyautogui


def main():
    parser = argparse.ArgumentParser(description='Show mouse cursor coordinates.')
    parser.add_argument('--interval', '-i', type=float, default=0.05,
                        help='Update interval in seconds (default: 0.05)')
    parser.add_argument('--once', action='store_true', help='Print one coordinate and exit')
    args = parser.parse_args()

    try:
        if args.once:
            x, y = pyautogui.position()
            print(f"{x},{y}")
            return

        print("Press Ctrl+C to stop. Showing cursor position (x,y):")
        while True:
            x, y = pyautogui.position()
            print(f"\r{x:>5},{y:<5}", end='', flush=True)
            time.sleep(max(0.01, args.interval))
    except KeyboardInterrupt:
        print('\nStopped.')


if __name__ == '__main__':
    main()
