

from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime


# =========================
# Project Configuration
# =========================

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

STEPS = [
    ("Date Processing", "dates.py"),
    ("Egyptian League Transformation", "transformation.py"),
    ("Team Name Cleaning", "cleaning.py"),
    ("Team Season Dataset", "team_season.py"),
    ("Match Integration", "integration.py"),
    ("Data Validation", "validation.py"),
    ("Data Visualization", "visualization.py"),
    ("Project 15 Requirement Diagnostics", "bonus_requirements.py"),
    ("Unified Interactive Project Dashboard", "project_dashboard.py"),
    ("Final Datasets and Data Dictionary", "finalization.py"),
]


# =========================
# Pipeline Execution
# =========================

def run_step(step_name, script_name):

    script_path = SRC / script_name

    print("\n" + "=" * 60)
    print(f"STARTING: {step_name}")
    print("=" * 60)

    if not script_path.exists():
        print(f"ERROR: File not found: {script_path}")
        return False

    start_time = time.time()

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=ROOT
    )

    elapsed = time.time() - start_time

    if result.returncode != 0:
        print(f"\nFAILED: {step_name}")
        print(f"Script: {script_name}")
        print(f"Time: {elapsed:.2f} seconds")
        return False

    print(f"\nSUCCESS: {step_name}")
    print(f"Execution time: {elapsed:.2f} seconds")

    return True


# =========================
# Main Pipeline
# =========================

def main():

    pipeline_start = time.time()

    print("\n" + "#" * 60)
    print("FOOTBALL DATA WRANGLING PIPELINE")
    print("#" * 60)

    print(f"Project directory: {ROOT}")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    successful_steps = 0

    for step_name, script_name in STEPS:

        success = run_step(step_name, script_name)

        if not success:
            print("\n" + "#" * 60)
            print("PIPELINE STOPPED DUE TO AN ERROR")
            print(f"Successful steps: {successful_steps}/{len(STEPS)}")
            print("#" * 60)
            sys.exit(1)

        successful_steps += 1

    total_time = time.time() - pipeline_start

    print("\n" + "#" * 60)
    print("PIPELINE COMPLETED SUCCESSFULLY!")
    print("#" * 60)

    print(f"Successful steps: {successful_steps}/{len(STEPS)}")
    print(f"Total execution time: {total_time:.2f} seconds")
    print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()

