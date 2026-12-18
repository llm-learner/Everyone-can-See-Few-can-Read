# -*- coding: utf-8 -*-
"""Encoding straight from kana: keep the vowels + っ(Q) + ん(N), delete the remaining consonants."""

BASE = {
 # 'a' row
 'あ':'a','い':'i','う':'u','え':'e','お':'o',
 'か':'ka','き':'ki','く':'ku','け':'ke','こ':'ko',
 'さ':'sa','し':'shi','す':'su','せ':'se','そ':'so',
 'た':'ta','ち':'chi','つ':'tsu','て':'te','と':'to',
 'な':'na','に':'ni','ぬ':'nu','ね':'ne','の':'no',
 'は':'ha','ひ':'hi','ふ':'fu','へ':'he','ほ':'ho',
 'ま':'ma','み':'mi','む':'mu','め':'me','も':'mo',
 'や':'ya','ゆ':'yu','よ':'yo',
 'ら':'ra','り':'ri','る':'ru','れ':'re','ろ':'ro',
 'わ':'wa','ゐ':'i','ゑ':'e','を':'o',
 'が':'ga','ぎ':'gi','ぐ':'gu','げ':'ge','ご':'go',
 'ざ':'za','じ':'ji','ず':'zu','ぜ':'ze','ぞ':'zo',
 'だ':'da','ぢ':'ji','づ':'zu','で':'de','ど':'do',
 'ば':'ba','び':'bi','ぶ':'bu','べ':'be','ぼ':'bo',
 'ぱ':'pa','ぴ':'pi','ぷ':'pu','ぺ':'pe','ぽ':'po',
 'ゔ':'vu',
 'ぁ':'a','ぃ':'i','ぅ':'u','ぇ':'e','ぉ':'o',
}
# yōon digraphs (2 characters = 1 mora)
DIGRAPH = {
 'きゃ':'kya','きゅ':'kyu','きょ':'kyo',
 'しゃ':'sha','しゅ':'shu','しょ':'sho',
 'ちゃ':'cha','ちゅ':'chu','ちょ':'cho',
 'にゃ':'nya','にゅ':'nyu','にょ':'nyo',
 'ひゃ':'hya','ひゅ':'hyu','ひょ':'hyo',
 'みゃ':'mya','みゅ':'myu','みょ':'myo',
 'りゃ':'rya','りゅ':'ryu','りょ':'ryo',
 'ぎゃ':'gya','ぎゅ':'gyu','ぎょ':'gyo',
 'じゃ':'ja','じゅ':'ju','じょ':'jo',
 'びゃ':'bya','びゅ':'byu','びょ':'byo',
 'ぴゃ':'pya','ぴゅ':'pyu','ぴょ':'pyo',
}
# katakana -> hiragana
def to_hira(s):
    out=[]
    for ch in s:
        o=ord(ch)
        if 0x30A1 <= o <= 0x30F6: out.append(chr(o-0x60))
        else: out.append(ch)
    return ''.join(out)

SPECIAL = {'っ':'Q','ん':'N','ッ':'Q','ン':'N'}

def split_morae(kana):
    hira = to_hira(kana)
    morae=[]
    i=0
    while i < len(hira):
        ch = hira[i]
        if ch in SPECIAL:
            morae.append(SPECIAL[ch]); i+=1; continue
        if ch in 'ー':
            morae.append('ー'); i+=1; continue
        if i+1 < len(hira) and (hira[i+1] in 'ゃゅょぁぃぅぇぉ') and (ch+hira[i+1]) in DIGRAPH:
            morae.append(DIGRAPH[ch+hira[i+1]]); i+=2; continue
        if ch in BASE:
            morae.append(BASE[ch]); i+=1; continue
        raise ValueError(f'未知字符: {ch!r} in {kana}')
    return morae

VOWELS='aiueo'

def decompose(m):
    """mora -> (consonant, vowel); Q/N/ー are special"""
    if m in ('Q','N','ー'): return (m, None)
    v = m[-1]
    c = m[:-1]
    assert v in VOWELS, m
    return (c, v)

def encode_J_E2(morae):
    """Keep the vowels + Q/N."""
    out=[]
    for m in morae:
        if m=='Q': out.append('Q')
        elif m=='N': out.append('N')
        elif m=='ー': out.append('ー')
        else: out.append(m[-1])
    return out

def encode_J_E2V(morae):
    """Mirror image: keep the consonant skeleton (a vowel standing alone as its own mora gets swallowed, so · is used as a placeholder)."""
    out=[]
    for m in morae:
        if m=='Q': out.append('Q')
        elif m=='N': out.append('N')
        elif m=='ー': out.append('ー')
        else:
            c=m[:-1]
            out.append(c if c else '·')
    return out

LINES = [
 ("吾輩は猫である", "わがはいはねこである", "夏目漱石『吾輩は猫である』冒頭"),
 ("春はあけぼの",   "はるはあけぼの",         "清少納言『枕草子』冒頭"),
 ("祇園精舎の鐘の声","ぎおんしょうじゃのかねのこえ","『平家物語』冒頭"),
 ("古池や蛙飛びこむ水の音","ふるいけやかわずとびこむみずのおと","松尾芭蕉"),
 ("国境の長いトンネルを抜けると雪国であった",
  "くにざかいのながいトンネルをぬけるとゆきぐにであった","川端康成『雪国』冒頭"),
]

for jp, kana, src in LINES:
    morae = split_morae(kana)
    e2  = encode_J_E2(morae)
    e2v = encode_J_E2V(morae)
    print("="*78)
    print(f"原句  {jp}")
    print(f"读法  {kana}")
    print(f"出处  {src}")
    print(f"摩拉  {len(morae)}   分解: {' '.join(morae)}")
    print(f"J-E2  {' '.join(e2)}   ({len(e2)} tokens)")
    print(f"J-E2V {' '.join(e2v)}")
    assert len(e2)==len(morae)
