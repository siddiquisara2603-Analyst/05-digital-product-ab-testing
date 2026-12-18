from pathlib import Path
from common import run
from project import CONFIG, generate, prepare, analyze
if __name__ == "__main__":
    run(Path(__file__).resolve().parent, CONFIG, generate, prepare, analyze)
