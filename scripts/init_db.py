from phototheque.config import load_settings
from phototheque.db import init_db


def main() -> None:
    settings = load_settings()
    init_db(settings.database_path)
    print(f"Base initialisee: {settings.database_path}")


if __name__ == "__main__":
    main()
