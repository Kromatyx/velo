from ..config import CONFIG_FILE, DEFAULT_CONFIG, save_config


def init(force=False):
    if CONFIG_FILE.exists() and not force:
        print("Configuration déjà existante.")
        return

    save_config(DEFAULT_CONFIG)
    print("Configuration créée :", CONFIG_FILE)
    