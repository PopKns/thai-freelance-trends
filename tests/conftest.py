import sys
from pathlib import Path

# make `import parse`, `import trends` work without installing the package
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
