# Афіші «Спасіння» · коротка API-шпаргалка

## Швидкий старт

У чаті можна написати «Хрещення Господнє. Зроби всі три формати. Кінематографічний стиль. Йордан на світанку».

Для локального запуску відкрий розпакований пакунок у терміналі. Скрипту потрібні Python 3 і Pillow. Створи `spec.json`.

```json
{
  "preset": "baptism",
  "format": "all",
  "visual_style": "cinematic",
  "prompt_scene": "the River Jordan at dawn, slight mist and golden light over the water",
  "texts": {
    "title": "Хрещення Господнє"
  }
}
```

1. Запусти `python tools/compose.py --prompt spec.json`. Команда поверне англомовний промпт і розмір для кожного вибраного формату.
2. Згенеруй чистий фон за кожним промптом. Для одного формату запиши шлях до PNG у `background`. Для трьох додай до `spec.json` таке поле з власними шляхами: `"backgrounds": {"16:9": "projector.png", "4:5": "post.png", "9:16": "story.png"}`.
3. Запусти `python tools/compose.py spec.json`. Скрипт накладе текст, оригінальний знак і потрібне оформлення та поверне шляхи до PNG і прев’ю шириною 320 px.

| `format` | Призначення | Точний розмір |
|---|---|---|
| `projector` або `16:9` | Проєктор | 1920 × 1080 |
| `instagram_post` або `4:5` | Допис Instagram | 1080 × 1350 |
| `instagram_story` або `9:16` | Instagram Stories | 1080 × 1920 |
| `all` | Три формати вище | Три окремі PNG |
| `youtube` | Прев’ю YouTube | 1280 × 720 |

## Параметри

- `preset` задає макет. Повний перелік є в розділі `presets` файлу `spasinnia-config.json`.
- `visual_style` задає характер фону. `cinematic` — кінематографічне фото, `editorial_collage` — фактурний фотоколаж, `painterly` — живописний реалізм.
- `prompt_scene` задає власний сюжет англійською. Приклади сцен і повних промптів є в `PROMPTS.md`. Якщо поле відсутнє, використовується сюжет пресету.
- `texts` приймає український заголовок `title` і поля відповідного пресету. Для звичайної афіші додавай `when` та `place`, якщо відомі. Для YouTube використовуй `date` і `time`. Для `weekly_events` передай `schedule` окремо, наприклад `[{"day":"Неділя","items":["Зібрання · 11:00"]}]`.
- `out` задає шлях до фінального PNG. Для `all` скрипт додає суфікси `-16x9`, `-4x5` і `-9x16`.
- У Python використовуй `build_prompts(spec)` і `compose(spec)` з модуля `tools.compose`. Для одного формату функції повертають словник, для `all` — список словників.

## Який скіл обрати

| Скіл | Для чого | Типові пресети |
|---|---|---|
| `spasinnia-seasonal-posters` | Розклад «Події тижня» й сезонні фони | `weekly_events` |
| [`spasinnia-seasonal-stickers`](skills/spasinnia-seasonal-stickers/SKILL.md) | Круглі наліпки з QR, сезонні або з фірмовими хвилями | Окремий скрипт `sticker.py` |
| `spasinnia-illustrated-invitations` | Святкові обкладинки та привітання | `harvest`, `christmas`, `floral_greeting` |
| `spasinnia-worship-posters` | Богослужіння, біблійні свята, хрещення | `biblical_feast`, `baptism`, `independence` |
| `spasinnia-community-outings` | Виїзди, ретрити, волонтерство | `outing`, `retreat`, `volunteer`, `fundraiser` |
| `spasinnia-youtube-thumbnails` | Прев’ю й анонси трансляцій | `youtube` |

## Стікери з QR

Команди для вбудованих ілюстрацій запускай із каталогу скіла. Для нової ілюстрації та зміни адреси дивись [інструкцію](skills/spasinnia-seasonal-stickers/SKILL.md).

```bash
cd skills/spasinnia-seasonal-stickers
python -m pip install -r requirements.txt
python scripts/sticker.py --theme waves waves-print.png
python scripts/sticker.py --theme waves --compact waves-digital.png
python scripts/sticker.py --theme spring spring-print.png
python scripts/sticker.py --theme christmas christmas-print.png
```

Для друку залишай чотири модулі чистого поля. Параметр `--compact` зменшує поле для екрана. Типова адреса QR — `https://www.instagram.com/salvation_church.rv/`.

## Цільові збори коштів

Використовуй `fundraiser`, а не `volunteer`, для збору з визначеною потребою. Дата не потрібна. Приклад `examples/fundraiser.json`:

```json
{
  "preset": "fundraiser",
  "format": "instagram_post",
  "texts": {
    "title": "Збір на генератор",
    "recipient": "Для центру допомоги",
    "description": "Резервне живлення",
    "fundraising_goal": "80 000 грн"
  }
}
```

`goal_label` додається автоматично лише за наявності суми. Без суми цей блок пропускається. Макет `fundraiser_panel` адаптує висоту фото до фактично виміряних текстів; звичайний `photo_panel` не змінюється. У `layout_metrics` звіту є частка фото, заповнення текстової панелі, межі тексту та розмір шрифту суми. Це евристики для рев’ю, а не заміна візуальної перевірки.

`qr_code` — шлях до наданого квадратного PNG QR з повною білою тихою зоною, не скриншота всієї банківської сторінки. За замовчуванням QR додається лише в 16:9; `show_qr: false` вимикає його в усіх форматах, `show_qr: true` явно дозволяє в обраному форматі. Скрипт не створює і не декодує QR, тому `qr_scan_verified` залишається `false` до окремої ручної перевірки. Для Instagram посилання подай у профілі або описі, а не на постері.

Регресійні тести: `python -m unittest discover -s tests -v`.
