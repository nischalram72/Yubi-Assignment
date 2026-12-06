"""One-command offline submission demo. Run from the repository root."""
import subprocess
import sys

if __name__ == "__main__":
    subprocess.run([sys.executable, "-m", "compileall", "-q", "src"], check=True)
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], check=True)
    subprocess.run([sys.executable, "-m", "src.run", "--benchmark", "10000"], check=True)
