"""Scenario record: GitHub katki tablosunu ORV havasinda bir SVG'ye cevirir.

Her gun bir kare. Kareler once bos, sonra hafta hafta sansurlu (■) olarak
belirir ve yavasca gercek rengine "cozulur". Toplam sayi da once ■■■ olarak
gorunur, kayit cozulunce gercek degere donusur.

GitHub Actions icinde calisir (bkz. .github/workflows/record.yml):
    GITHUB_TOKEN=... python scripts/record.py EmreYsn assets/record.svg
Yerelde ornek veriyle denemek icin:
    python scripts/record.py --ornek assets/record.svg
"""
import datetime as dt
import json
import os
import random
import sys
import urllib.request

SORGU = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}"""

# Renkler: sitedeki Takimyildiz temasi
ZEMIN, KART, KENAR = '#080918', '#10132A', '#262B55'
METIN, ALTIN, SOLUK = '#E8EAF6', '#F2C66D', '#8C93C4'
SANSUR = '#3A4178'                       # cozulmeden onceki ■ rengi
SEVIYE = {                               # katki seviyesi -> renk
    'NONE': '#161A38',
    'FIRST_QUARTILE': '#5B4A2A',
    'SECOND_QUARTILE': '#9C7A3C',
    'THIRD_QUARTILE': '#D3A551',
    'FOURTH_QUARTILE': ALTIN,
}
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SERIF = "Georgia, 'Times New Roman', serif"
AYLAR = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def veri_cek(login, token):
    istek = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps({'query': SORGU, 'variables': {'login': login}}).encode(),
        headers={'Authorization': f'bearer {token}', 'Content-Type': 'application/json',
                 'User-Agent': 'scenario-record'})
    with urllib.request.urlopen(istek, timeout=30) as yanit:
        govde = json.load(yanit)
    if 'errors' in govde:
        raise SystemExit(f"GraphQL hatasi: {govde['errors']}")
    return govde['data']['user']['contributionsCollection']['contributionCalendar']


def ornek_veri():
    """Yerel deneme icin rastgele ama gercekci bir yil."""
    random.seed(4)
    bugun = dt.date.today()
    bas = bugun - dt.timedelta(days=364 + (bugun.weekday() + 1) % 7)
    haftalar, gun, toplam = [], bas, 0
    while gun <= bugun:
        hafta = []
        for _ in range(7):
            if gun > bugun:
                break
            n = random.choice([0] * 9 + [1, 1, 2, 3, 5, 8])
            toplam += n
            sev = 'NONE' if n == 0 else ['FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE'][min(3, n // 2)]
            hafta.append({'date': gun.isoformat(), 'contributionCount': n, 'contributionLevel': sev})
            gun += dt.timedelta(days=1)
        haftalar.append({'contributionDays': hafta})
    return {'totalContributions': toplam, 'weeks': haftalar}


def svg_uret(takvim):
    haftalar = takvim['weeks']
    toplam = takvim['totalContributions']
    K, B = 11, 4                       # kare boyu, bosluk
    X0, Y0 = 56, 78                    # izgara sol ust
    W = X0 + len(haftalar) * (K + B) + 40
    H = Y0 + 7 * (K + B) + 74
    HAFTA_SURE = 0.07                  # her hafta bir oncekinden bu kadar sonra belirir
    COZ = 0.9                          # sansurden gercek renge gecis suresi
    bitis = len(haftalar) * HAFTA_SURE + COZ + 0.6

    kareler, aylar, son_ay = [], [], None
    for wi, hafta in enumerate(haftalar):
        x = X0 + wi * (K + B)
        for gun in hafta['contributionDays']:
            tarih = dt.date.fromisoformat(gun['date'])
            y = Y0 + ((tarih.weekday() + 1) % 7) * (K + B)   # Pazar ustte (GitHub gibi)
            renk = SEVIYE.get(gun['contributionLevel'], SEVIYE['NONE'])
            gecikme = wi * HAFTA_SURE + random.uniform(0, 0.25)
            kareler.append(
                f'<rect class="k" x="{x}" y="{y}" width="{K}" height="{K}" rx="2" '
                f'style="--r:{renk};animation-delay:{gecikme:.2f}s,{gecikme + 0.35:.2f}s">'
                f'<title>{gun["date"]}: {gun["contributionCount"]}</title></rect>')
            if tarih.day <= 7 and tarih.weekday() == 6 and tarih.month != son_ay:
                son_ay = tarih.month
                aylar.append(f'<text x="{x}" y="{Y0 - 10}" class="ay">{AYLAR[tarih.month - 1]}</text>')

    gunler = ''.join(f'<text x="{X0 - 10}" y="{Y0 + i * (K + B) + 9}" class="ay" text-anchor="end">{ad}</text>'
                     for i, ad in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')))
    efsane_x = W - 40 - 5 * (K + B) - 34
    efsane = ''.join(f'<rect x="{efsane_x + 34 + i * (K + B)}" y="{H - 38}" width="{K}" height="{K}" rx="2" fill="{r}"/>'
                     for i, r in enumerate(SEVIYE.values()))
    sansurlu = '■' * max(3, len(str(toplam)))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">Scenario record: {toplam} contributions in the last year.</title>
<style>
  .k {{ fill:{SANSUR}; opacity:0; animation: belir .35s ease-out forwards, coz {COZ}s ease-in-out forwards; }}
  @keyframes belir {{ to {{ opacity:1 }} }}
  @keyframes coz {{ to {{ fill:var(--r) }} }}
  .ay {{ font-family:{MONO}; font-size:11px; fill:{SOLUK}; }}
  .sansur {{ animation: kaybol .4s ease-in {bitis - 0.4:.2f}s forwards; }}
  .sayi {{ opacity:0; animation: belir .6s ease-out {bitis - 0.2:.2f}s forwards; }}
  .son {{ opacity:0; animation: belir 1s ease-out {bitis + 0.4:.2f}s forwards; }}
  @keyframes kaybol {{ to {{ opacity:0 }} }}
  @media (prefers-reduced-motion: reduce) {{
    .k {{ animation:none; opacity:1; fill:var(--r); }}
    .sansur {{ display:none; }} .sayi, .son {{ animation:none; opacity:1; }}
  }}
</style>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" fill="{KART}" stroke="{KENAR}"/>
<text x="{X0 - 30}" y="36" font-family="{MONO}" font-size="13" letter-spacing="1" fill="{ALTIN}">[ Scenario record ]</text>
<text x="{W - 40}" y="36" text-anchor="end" font-family="{MONO}" font-size="13" fill="{METIN}">
  <tspan class="sansur" fill="{SANSUR}">{sansurlu}</tspan></text>
<text x="{W - 40}" y="36" text-anchor="end" font-family="{MONO}" font-size="13" fill="{METIN}" class="sayi">{toplam} contributions in the last year</text>
{''.join(aylar)}{gunler}
{''.join(kareler)}
<text x="{X0 - 30}" y="{H - 28}" font-family="{SERIF}" font-style="italic" font-size="13" fill="{SOLUK}" class="son">[ The record has been decoded. ]</text>
<text x="{efsane_x}" y="{H - 29}" class="ay">Less</text>{efsane}
<text x="{efsane_x + 34 + 5 * (K + B) + 4}" y="{H - 29}" class="ay">More</text>
</svg>
'''


def main():
    arg = sys.argv[1:]
    if arg and arg[0] == '--ornek':
        takvim, hedef = ornek_veri(), arg[1]
    else:
        login, hedef = arg
        token = os.environ.get('GITHUB_TOKEN')
        if not token:
            raise SystemExit('GITHUB_TOKEN yok')
        takvim = veri_cek(login, token)
    random.seed(takvim['totalContributions'])   # ayni veri -> ayni dosya: gereksiz commit olmasin
    os.makedirs(os.path.dirname(hedef) or '.', exist_ok=True)
    with open(hedef, 'w', encoding='utf-8') as f:
        f.write(svg_uret(takvim))
    print(f'{hedef}: {takvim["totalContributions"]} katki, {len(takvim["weeks"])} hafta')


if __name__ == '__main__':
    main()
