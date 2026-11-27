# check_vm.py — проверка и публикация ВМ для каталога Dimobox (запускается в GitHub Actions).
#
#   python tools/check_vm.py check   — разобрать заявку (переменная ISSUE_BODY), скачать архив, проверить
#   python tools/check_vm.py publish — то же + нарезать на куски в out/ и записать out/entry.json
#
# Пишет report.md (текст для комментария) и status (ok / fail). Только стандартная библиотека Python.
import hashlib, json, os, re, sys, urllib.request, zipfile

MAX_TOTAL = 6 << 30          # не больше 6 ГБ на заявку (места на машине GitHub ~14 ГБ)
PART = 1900 << 20            # лимит GitHub — 2 ГБ на файл, режем по 1900 МБ
OS_MAP = {                   # выбор в форме -> значок/шаблон в приложении
    'Linux': 'linux', 'FreeDOS': 'dos', 'ReactOS': 'xp', 'KolibriOS': 'core',
    'Haiku': 'core', 'BSD': 'core', 'Другая свободная ОС / Other free OS': 'core',
}
# только свободные ОС: Windows и прочие платные системы не принимаются
BANNED = re.compile(r'windows|\bwin ?(3\.1|9[58x]|me|2000|2k|xp|vista|7|8|8\.1|10|11)\b|microsoft|ms-?dos|mac ?os|macos', re.I)
FIELDS = {
    'Название / Title': 'title', 'ID': 'id', 'Система / OS': 'os', 'Лицензия / License': 'license',
    'Автор / Author': 'author', 'Описание / Description (RU)': 'description_ru',
    'Описание / Description (EN)': 'description', 'Ссылки на архив / Download links': 'links',
    'SHA-256 (необязательно / optional)': 'sha256',
}

report = []


def say(line=''):
    report.append(line)
    print(line)


def finish(ok):
    open('report.md', 'w', encoding='utf-8').write('\n'.join(report) + '\n')
    open('status', 'w').write('ok' if ok else 'fail')
    sys.exit(0)


def fail(text):
    say('❌ ' + text)
    finish(False)


def parse(body):
    # форма GitHub присылает текст вида "### Заголовок\n\nзначение\n\n### ..."
    data = {}
    for block in re.split(r'^### ', body.replace('\r\n', '\n'), flags=re.M)[1:]:
        head, _, value = block.partition('\n')
        key = FIELDS.get(head.strip())
        value = value.strip()
        if key and value != '_No response_':
            data[key] = value
    return data


def download(urls, path):
    total = 0
    sha = hashlib.sha256()
    with open(path, 'wb') as out:
        for url in urls:
            req = urllib.request.Request(url, headers={'User-Agent': 'Dimobox-VM-Store'})
            with urllib.request.urlopen(req, timeout=60) as r:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_TOTAL:
                        fail('Архив больше 6 ГБ — такой не принимаем. / Archive is larger than 6 GB.')
                    out.write(chunk)
                    sha.update(chunk)
    return total, sha.hexdigest()


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'check'
    d = parse(os.environ.get('ISSUE_BODY', ''))
    say('## Проверка заявки / Submission check')
    for need in ('title', 'id', 'os', 'license', 'links'):
        if not d.get(need):
            fail('Не заполнено поле «%s». / Field is empty.' % need)
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,39}', d['id']):
        fail('ID: только латиница в нижнем регистре, цифры и «-», 3–40 знаков (пример: `linux-mint-22`).')
    os_code = OS_MAP.get(d['os'])
    if not os_code:
        fail('Неизвестная система: ' + d['os'])
    text = ' '.join(d.get(k, '') for k in ('title', 'license'))
    if BANNED.search(text):
        fail('Каталог принимает только свободные ОС (Linux, FreeDOS, ReactOS, KolibriOS…). '
             'Windows и другие платные системы не принимаются. / Only free operating systems are accepted.')
    urls = [u.strip() for u in d['links'].splitlines() if u.strip()]
    if not urls or len(urls) > 8 or any(not re.fullmatch(r'https://[^\s<>"]+', u) for u in urls):
        fail('Ссылки: 1–8 прямых ссылок https://, по одной в строке (куски архива — по порядку).')

    say('- Скачиваю %d файл(ов)… / Downloading…' % len(urls))
    try:
        size, sha = download(urls, 'vm.zip')
    except Exception as e:
        fail('Не удалось скачать / Download failed: `%s`' % str(e)[:300])
    say('- Размер / Size: %.1f МБ, SHA-256: `%s`' % (size / 1048576, sha))
    want = d.get('sha256', '').strip().lower()
    if want and want != sha:
        fail('SHA-256 не совпадает с указанным в заявке. / SHA-256 mismatch.')

    try:
        z = zipfile.ZipFile('vm.zip')
    except Exception:
        fail('Это не zip-архив (или куски склеиваются неправильно). / Not a zip archive.')
    names = z.namelist()
    for n in names:
        if n.startswith('/') or '\\' in n or '..' in n.split('/') or re.match(r'^[A-Za-z]:', n):
            fail('Недопустимое имя в архиве: `%s`' % n[:200])
    cfgs = [n for n in names if n.split('/')[-1] == 'vm.cfg' and n.count('/') <= 2]
    if len(cfgs) != 1:
        fail('В архиве должна быть ровно одна папка машины с файлом vm.cfg (найдено: %d).' % len(cfgs))
    folder = cfgs[0][:-len('vm.cfg')]
    cfg = {}
    for line in z.read(cfgs[0]).decode('utf-8', 'replace').splitlines():
        k, _, v = line.partition('=')
        cfg[k.strip()] = v.strip()
    for n in names:
        base = n.split('/')[-1].lower()
        if base.startswith(('state', 'quick')) and base.endswith('.bin'):
            fail('В архиве есть сохранённое состояние машины (`%s`): выключите машину полностью и упакуйте заново.' % n)
    unpacked = sum(i.file_size for i in z.infolist())
    if unpacked > 64 << 30:
        fail('После распаковки больше 64 ГБ.')
    warn = []
    for key in ('hdd', 'cdrom', 'floppy'):
        v = cfg.get(key, '')
        if not v:
            continue
        if re.match(r'^[A-Za-z]:|^/', v):
            warn.append('`%s=%s` — абсолютный путь, на другом устройстве файла не будет; укажите имя файла из папки машины.' % (key, v))
        elif folder + v.replace('\\', '/') not in names:
            warn.append('`%s=%s` — такого файла нет в архиве.' % (key, v))
    say('- Машина / VM: `%s`, файлов %d, после распаковки %.1f МБ' % (cfg.get('name', folder.rstrip('/')), len(names), unpacked / 1048576))
    for w in warn:
        say('- ⚠️ ' + w)

    entry = {
        'id': d['id'], 'title': d['title'][:80], 'os': os_code, 'author': d.get('author', '')[:60],
        'description': d.get('description', '')[:600], 'description_ru': d.get('description_ru', '')[:600],
        'license': d['license'][:200], 'size': size, 'unpacked': unpacked, 'sha256': sha, 'parts': [],
    }
    if mode == 'publish':
        os.makedirs('out', exist_ok=True)
        with open('vm.zip', 'rb') as src:
            if size <= PART:
                entry['parts'].append(d['id'] + '.zip')
            n = 0
            while True:
                data = src.read(PART) if size > PART else src.read()
                if not data:
                    break
                n += 1
                name = d['id'] + ('.zip' if size <= PART else '.zip.%03d' % n)
                open(os.path.join('out', name), 'wb').write(data)
                if size > PART:
                    entry['parts'].append(name)
        json.dump(entry, open('out/entry.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    say()
    say('✅ Проверка пройдена. После одобрения (метка `approved`) машина появится в каталоге приложения.'
        if mode == 'check' else '✅ Опубликовано.')
    finish(True)


main()
