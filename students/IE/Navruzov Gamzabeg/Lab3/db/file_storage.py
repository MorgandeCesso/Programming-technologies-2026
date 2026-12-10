import shutil
from pathlib import Path

from config import STORAGE_IMAGES_DIR


class LocalImageStorage:
    def __init__(self, base_dir: Path = STORAGE_IMAGES_DIR) -> None:
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save_image(self, source_path: Path) -> str:
        target = self.base_dir / source_path.name
        shutil.copy2(source_path, target)
        return f"images/{source_path.name}"

    def get_image_path(self, filename: str) -> Path:
        return self.base_dir / Path(filename).name
