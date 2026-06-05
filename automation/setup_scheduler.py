#!/usr/bin/env python3
"""
ConversAudit - Windows Task Scheduler Registration Script
Registers a daily scheduled task to run conversaudit automatically.

Usage: python automation/setup_scheduler.py [--time HH:MM] [--input PATH] [--sheets NAME]
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Register ConversAudit as a Windows Scheduled Task."
    )
    parser.add_argument(
        "--time", default="06:00",
        help="Daily run time in HH:MM format (24h). Default: 06:00"
    )
    parser.add_argument(
        "--input", default="data\\transcripts",
        help="Relative path to transcript input directory."
    )
    parser.add_argument(
        "--output", default="reports",
        help="Relative path to reports output directory."
    )
    parser.add_argument(
        "--sheets", default="",
        help="Optional Google Sheets spreadsheet name."
    )
    parser.add_argument(
        "--task-name", default="ConversAuditDailyRun",
        help="Name for the Windows Scheduled Task. Default: ConversAuditDailyRun"
    )
    return parser


def register_task(args):
    """Register the PowerShell script as a Windows Scheduled Task."""
    project_root = Path(__file__).parent.parent.resolve()
    script_path = project_root / "automation" / "run_daily.ps1"

    if not script_path.exists():
        print(f"ERROR: Script not found: {script_path}")
        sys.exit(1)

    # Build the PowerShell command
    ps_args = f"-ExecutionPolicy Bypass -File \"{script_path}\" "
    ps_args += f"-InputDir \"{args.input}\" -OutputDir \"{args.output}\""
    if args.sheets:
        ps_args += f" -SheetsName \"{args.sheets}\""

    # schtasks command to create/replace the task
    cmd = [
        "schtasks", "/Create",
        "/TN", args.task_name,
        "/TR", f'powershell.exe {ps_args}',
        "/SC", "DAILY",
        "/ST", args.time,
        "/F",   # Force overwrite if task exists
        "/RL", "HIGHEST",  # Run with highest privileges
    ]

    print(f"Registering Windows Scheduled Task: '{args.task_name}'")
    print(f"  Schedule: Daily at {args.time}")
    print(f"  Script:   {script_path}")

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"\n✓ Task '{args.task_name}' registered successfully!")
        print(f"  Use Task Scheduler (taskschd.msc) to view or modify it.")
        print(f"\n  To run immediately: schtasks /Run /TN \"{args.task_name}\"")
        print(f"  To delete:          schtasks /Delete /TN \"{args.task_name}\" /F")
    else:
        print(f"\n✗ Failed to register task.")
        print(f"  STDOUT: {result.stdout}")
        print(f"  STDERR: {result.stderr}")
        print("\nTry running this script as Administrator.")
        sys.exit(1)


def main():
    parser = build_parser()
    args = parser.parse_args()
    register_task(args)


if __name__ == "__main__":
    main()
