# catalog.py — работа с catalog.json
#
#   python tools/catalog.py validate               — проверить формат каталога (для Pull Request)
#   python tools/catalog.py add out/entry.json URL — добавить/заменить пункт; URL — адрес релиза, куда загружены куски
import json, re, sys

ALLOWED_OS = {'dos', 'linux', 'core', 'xp'}
BANNED = re.compile(r'windows|\bwin ?(3\.1|9[58x]|me|2000|2k|xp|vista|7|8|8\.1|10|11)\b|microsoft|ms-?dos|mac ?os|macos', re.I)


def load():
    return json.load(open('catalog.json', encoding='utf-8-sig'))


def validate(cat):
    errors = []
    if not isinstance(cat.get('items'), list):
        return ['нет списка items']
    seen = set()
    for i, v in enumerate(cat['items']):
        where = 'items[%d] (%s)' % (i, v.get('id'))
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,39}', str(v.get('id', ''))):
            errors.append(where + ': плохой id')
        if v.get('id') in seen:
            errors.append(where + ': id повторяется')
        seen.add(v.get('id'))
        if not v.get('title'):
            errors.append(where + ': нет title')
        if v.get('os') not in ALLOWED_OS:
            errors.append(where + ': os должен быть одним из ' + ', '.join(sorted(ALLOWED_OS)))
        if not v.get('license'):
            errors.append(where + ': нет license')
        if BANNED.search(' '.join(str(v.get(k, '')) for k in ('title', 'license'))):
            errors.append(where + ': только свободные ОС, Windows и платные системы не принимаются')
        if not re.fullmatch(r'[0-9a-f]{64}', str(v.get('sha256', ''))):
            errors.append(where + ': sha256 — 64 шестнадцатеричных знака')
        if not isinstance(v.get('size'), int) or v['size'] <= 0:
            errors.append(where + ': size — размер скачивания в байтах')
        parts = v.get('parts')
        if not isinstance(parts, list) or not parts or any(not re.fullmatch(r'https://[^\s"<>]+', str(p)) for p in parts):
            errors.append(where + ': parts — список ссылок https://')
    return errors


def main():
    cmd = sys.argv[1]
    cat = load()
    if cmd == 'validate':
        errors = validate(cat)
        for e in errors:
            print('ОШИБКА:', e)
        print('пунктов:', len(cat.get('items', [])))
        sys.exit(1 if errors else 0)
    if cmd == 'add':
        entry = json.load(open(sys.argv[2], encoding='utf-8'))
        base = sys.argv[3].rstrip('/')
        entry['parts'] = [base + '/' + p for p in entry['parts']]
        cat['items'] = [v for v in cat['items'] if v.get('id') != entry['id']] + [entry]
        errors = validate(cat)
        if errors:
            sys.exit('\n'.join(errors))
        with open('catalog.json', 'w', encoding='utf-8', newline='\n') as f:
            json.dump(cat, f, ensure_ascii=False, indent=1)
            f.write('\n')


main()
