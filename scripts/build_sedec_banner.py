#!/usr/bin/env python3
"""Compatibilidad: genera el banner de SEDEC.

El generador generico vive en scripts/build_banner.py.
Uso: python scripts/build_sedec_banner.py
"""

from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_banner import main  # noqa: E402

if __name__ == "__main__":
    main(["sedec"])
