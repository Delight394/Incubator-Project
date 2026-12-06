import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

project_dir = str(ROOT / "dbt_projects")
command = ["dbt", *sys.argv[1:], "--project-dir", project_dir, "--profiles-dir", project_dir]
sys.exit(subprocess.call(command))