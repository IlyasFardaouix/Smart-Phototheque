from phototheque.config import load_settings
from phototheque.db import get_connection, init_db
from phototheque.pipeline.ai import AIEngines
from phototheque.pipeline.indexer import index_folder


def main() -> None:
    settings = load_settings()
    init_db(settings.database_path)
    conn = get_connection(settings.database_path)
    ai = AIEngines(settings)
    stats = index_folder(settings.images_dir, conn, ai)
    print("Indexation terminee")
    print(stats)


if __name__ == "__main__":
    main()
