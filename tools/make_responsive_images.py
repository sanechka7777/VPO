"""Проверяет наличие готовых изображений для адаптивной подмены в HTML."""
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent / 'static' / 'img' / 'source'
IMAGE_NAMES = ('logo.png', 'logo_adapt.png', 'ad.png', 'ad_adapt.png')


def main():
    """Не создаёт дополнительные версии: все четыре PNG уже подготовлены."""
    for name in IMAGE_NAMES:
        path = SOURCE_DIR / name
        if not path.is_file():
            raise FileNotFoundError(f'Не найдено изображение: {path}')
        print(f'Изображение готово: {path}')


if __name__ == '__main__':
    main()