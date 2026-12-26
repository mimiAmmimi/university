from pathlib import Path
import urllib.request
from urllib.error import HTTPError, URLError

url = "https://msk.spravker.ru/avtoservisy-avtotehcentry"
path = Path("avtoservisy.html")

def load_page(url, path):
  if path.exists():
    return path.read_text(encoding='utf-8')
  request = urllib.request.Request(url, headers={'User-Agent': 'python'})
  try:
    r = urllib.request.urlopen(request, timeout=30)
    charset = r.headers.get_content_charset() or "utf-8"
    html = r.read().decode(charset)
    path.write_text(html, encoding="utf-8")
    return html

  except HTTPError:
    print('ошибка сервера')
    return
  except TimeoutError:
    print('время ожидания истекло')
    return
  except URLError:
    print('ошибка подключения')
    return 

html = load_page(url, path)
print(f'В файле: {len(html)} символов')

import re

def split_cards(html):
  start = re.split(r'<div class="org-widget\s*">', html)
  return start[1:]

cards = split_cards(html)
print(len(cards))
print(cards[0][:600])

def parse_card(card):
    m = re.search(r'class="org-widget-header__title-link">(?P<name>[^<]+)</a>', card)

    if m:
        name = re.sub(r"\s+", " ", m.group("name")).strip()
    else:
        name = ""

    a = re.search(r'class="org-widget-header__meta org-widget-header__meta--location">(?P<address>[^<]+)</span>', card)
    
    if a:
      address = re.sub(r'\s+'," ", a.group("address")).strip()
    else:
      address = ""

    pattern = r'<span class="spec__index-inner">(?P<label>[^<]+)</span></dt>\s*<dd class="spec__value">(?P<value>[^<]+)</dd>'
    phones = ""
    hours = ""
    for i in re.finditer(pattern, card):
      label = i.group("label")
      value = i.group('value')

      if label == 'Телефон':
        phones = value
      elif label == 'Часы работы':
        hours = value
      
    return {'name': name, 'address': address, 'phones': phones, 'hours': hours}
print(parse_card(cards[2]))

def normalize_phones(text):
    phones = []

    for phone in text.split(","):
        p = re.sub(r'\D',"", phone)
        if len(p) >= 10:
          p = '+7' + p[-10:]
          phones.append(p)

    return phones

def parse_hours(text):
    daily = "ежедневно" in text.lower()
    opening = ""
    closing = ""

    if "круглосуточно" in text.lower():
        daily = True
        opening = "00:00"
        closing = "24:00"

    else:
        m = re.search(r'(\d{2}:\d{2})\s*[–-]\s*(\d{2}:\d{2})', text)
        if m:
            opening = m.group(1)
            closing = m.group(2)

    return {"daily": daily, "open": opening, "close": closing}

container = []
for card in cards:
  con = parse_card(card)
  con['phones'] = normalize_phones(con['phones'] )
  con.update(parse_hours(con["hours"]))
  del con['hours']
  container.append(con)
for con in container[:3]:
    print(con)

    import csv

fields = ["name", "address", "phones", "daily", "open", "close"]

with open("avtoservisy.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    for con in container:
        row = con.copy()
        row["phones"] = "; ".join(con["phones"])
        writer.writerow(row)
with open("avtoservisy.csv", "r", encoding="utf-8") as f:
    for line in f.readlines()[:5]:
        print(line.strip())



print(Path("avtoservisy.csv").resolve())