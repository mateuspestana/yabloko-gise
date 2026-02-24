# Author: Matheus C. Pestana
# Worker contínuo: a cada 15 segundos varre a pasta configurada em .env e ingere novos .xlsx.

import os
import sys
import time
from pathlib import Path

# Carrega .env se python-dotenv estiver instalado
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Adiciona raiz do projeto ao path
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from ingest.loader import run_ingestion


def main() -> None:
    interval_secs = int(os.environ.get("YABLOKO_WORKER_INTERVAL", "15"))
    env_watch = os.environ.get("YABLOKO_WATCH_FOLDER")
    env_file_exists = (_PROJECT_ROOT / ".env").exists()

    if env_watch:
        watch_folder = Path(env_watch)
        if not watch_folder.is_absolute():
            watch_folder = _PROJECT_ROOT / watch_folder
        if not watch_folder.exists():
            watch_folder.mkdir(parents=True, exist_ok=True)
        print(f"Worker iniciado. Pasta (de .env YABLOKO_WATCH_FOLDER): {watch_folder}. Intervalo: {interval_secs}s")
    else:
        watch_folder = _PROJECT_ROOT / "APPLE"
        if not watch_folder.exists():
            watch_folder.mkdir(parents=True, exist_ok=True)
        if env_file_exists:
            print(
                f"Aviso: .env encontrado mas YABLOKO_WATCH_FOLDER não está configurado. "
                f"Usando pasta padrão: {watch_folder}",
                file=sys.stderr,
            )
        else:
            print(
                f"Aviso: .env não encontrado. Usando pasta padrão: {watch_folder}",
                file=sys.stderr,
            )
        print(f"Worker iniciado. Pasta: {watch_folder}. Intervalo: {interval_secs}s")

    watch_folder = Path(watch_folder)
    while True:
        try:
            results = run_ingestion(watch_folder=watch_folder)
            for file_path, totals in results:
                if "_error" in totals:
                    print(f"ERRO {file_path}: {totals['_error']}", file=sys.stderr)
                else:
                    total_rows = sum(totals.values())
                    print(f"OK {file_path}: {total_rows} linhas em {list(totals.keys())}")
        except Exception as e:
            print(f"Erro no ciclo: {e}", file=sys.stderr)
        time.sleep(interval_secs)


if __name__ == "__main__":
    main()
