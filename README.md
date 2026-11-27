# Dimobox VM Store — каталог готовых машин

Каталог готовых виртуальных машин для эмулятора [Dimobox Virtual PC](https://github.com/Dimobox-official/Dimobox-Virtual-PC).
В приложении (Android: боковое меню → «Магазин ОС»; Windows: кнопка «Магазин ОС») виден список машин отсюда:
«Скачать и создать» — и машина готова к запуску.

Здесь нет исходного кода эмулятора: только список машин (`catalog.json`), форма заявки и проверка.

## Правила

- **Только свободные ОС**: Linux, FreeDOS, ReactOS, KolibriOS, Haiku, BSD и т. п.
- **Windows, MS-DOS, macOS и другие платные системы не принимаются** — даже «урезанные» сборки и «пробные» версии.
- Без личных данных, паролей, пиратских программ и вредоносного кода.
- Машина должна быть полностью выключена (без сохранённого состояния), пути к дискам — внутри папки машины.
- Архив — до 6 ГБ. Решение о публикации принимает владелец каталога.

## Как добавить свою машину

1. Полностью выключите машину, удалите личные файлы.
2. Запакуйте папку машины (`vm.cfg` + образы дисков) в `.zip`; больше 2 ГБ — разрежьте на куски по 1900 МБ.
3. Выложите zip туда, где есть прямая ссылка (например, релиз в своём репозитории GitHub).
4. Откройте [форму заявки](../../issues/new?template=submit-vm.yml) (или кнопку «Загрузить свою ВМ» в магазине приложения).

Робот скачает архив, проверит формат, размер и SHA-256 и напишет результат в заявку. После одобрения
архив копируется в релиз этого репозитория, а машина появляется в каталоге приложения.

## Формат catalog.json

```json
{
  "name": "Dimobox",
  "items": [
    {
      "id": "linux-mint-22-live",
      "title": "Linux Mint 22.3 Cinnamon (Live)",
      "os": "linux",
      "author": "Dimobox",
      "license": "GPL-2.0",
      "description": "…", "description_ru": "…",
      "size": 3091661000, "unpacked": 3091661000,
      "sha256": "…64 hex…",
      "parts": ["https://github.com/…/releases/download/vm-linux-mint-22-live/linux-mint-22-live.zip.001", "…"]
    }
  ]
}
```

`parts` — куски одного zip по порядку; приложение скачивает их с продолжением после обрыва и проверяет SHA-256 целиком.
Правки каталога через Pull Request проверяются автоматически (`tools/catalog.py validate`).

---

**English.** A catalog of ready-to-run virtual machines for Dimobox Virtual PC. Only free operating systems are accepted
(no Windows, MS-DOS, macOS or other paid systems). To add a VM, pack the VM folder into a zip, host it with a direct link and
fill in the [submission form](../../issues/new?template=submit-vm.yml); a bot verifies it, and after approval it is mirrored
to this repository's releases and listed in the app.
