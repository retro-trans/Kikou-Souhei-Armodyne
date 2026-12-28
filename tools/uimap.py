"""uimap.py SHOTDIR: labelled screenshots and coordinates of the main screens -> work/ui/*.png and work/ui/ui_elements.json.
Boxes are measured on emulator captures of the English build and given in screen pixels, 640x480 (a TV line of the 640x448 picture = y * 448 / 480).
`ids` lists the records in work/translation/en whose English text the box shows (empty = built at run time or drawn as a picture)."""
import glob, json, os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = 640 / 575     # the boxes below were read off a 575x431 view
# screen: [(element, x0, y0, x1, y1, texts, what limits the text)]
U = {
 'battle_command': [('turn and mode', 0, 18, 215, 44, ['Command Mode', 'Active Mode'], 'one line'), ('terrain info', 22, 92, 108, 284, ['Height', 'Block'], 'number columns at the right'), ('command list', 318, 155, 452, 322, ['Active', 'Platoon Info', 'Mission Info', 'Suspend', 'Retry', 'Manual', 'Settings'], 'list box width'), ('turn order tags', 452, 72, 575, 335, ['Wraith'], 'about 14 letters')],
 'battle_hit': [('attack modifiers', 4, 102, 106, 246, ['Arms', 'Facing', 'Height', 'Lasting'], 'drawn as pictures'), ('defence modifiers', 470, 102, 568, 246, ['Terrain', 'Cover'], 'drawn as pictures'), ('attacker', 82, 354, 232, 418, [], 'name: 13 letters'), ('hit chance', 236, 344, 340, 416, [], 'picture'), ('defender', 366, 354, 490, 418, [], 'name: 13 letters')],
 'battle_unit': [('unit panel', 22, 332, 566, 424, ['Intercept'], 'names 13 letters, weapons 16'), ('turn order tags', 452, 72, 575, 335, ['Guerrilla Leader'], 'about 16 letters')],
 'database_list': [('title', 0, 18, 200, 44, ['Database'], 'one line'), ('entry list', 46, 70, 272, 316, ['Judith Anson', 'Stewart Somers', 'Colonel Dyson'], 'list box width')],
 'dialogue': [('speaker', 146, 300, 204, 320, ['Gary'], 'tab grows with the name'), ('dialogue', 144, 314, 554, 410, [], '424 px, 3 lines; wraps by whole words')],
 'hangar': [('unit list', 0, 106, 204, 346, ['- No unit -', '- No crew -'], '13 letters'), ('unit info', 335, 50, 552, 354, ['Not for space'], 'right column right-aligned'), ('help bar', 6, 386, 568, 420, ['Ready to sortie'], 'one line, buttons at the right')],
 'mission_info': [('mission list', 28, 138, 224, 192, ['Alhali City'], '31 letters'), ('mission info', 334, 52, 550, 354, ['Reward', 'Difficulty'], 'description: 3 lines'), ('help bar', 6, 386, 568, 420, [], 'one line')],
 'name_entry': [('given name', 172, 52, 332, 102, ['Name'], '10 letters'), ('family name', 370, 52, 530, 102, ['Family Name'], '10 letters'), ('letters', 172, 126, 546, 354, [], 'ABC, Kana, Kanji pages'), ('buttons', 22, 226, 162, 354, [], '')],
 'recruit': [('candidates', 50, 224, 300, 354, [], 'initial + family name, 13 letters'), ('member info', 334, 52, 550, 354, ['Gunner', 'Fighter', 'Sniper', 'Assist', 'Bomber'], 'labels are pictures')],
 'save_list': [('save slots', 32, 90, 548, 240, ['No save data', 'Lanka Island'], 'two lines per slot'), ('help bar', 6, 386, 568, 420, ['Choose where to save.'], 'one line')],
 'setup_menu': [('menu', 28, 84, 158, 334, ['End Setup', 'Member Rooms', 'Hangar', 'Supply', 'Stock', 'Mission Info', 'Database', 'Settings', 'Save', 'World'], 'list box width'), ('platoon info', 220, 72, 490, 162, ['Platoon Info'], 'two columns'), ('help bar', 6, 386, 568, 420, ['Go to the member rooms.'], 'one line')],
 'supply_items': [('item list', 38, 182, 306, 352, ['Repair Kit 1', 'Supply Kit', 'Heal Drink'], 'price at the right'), ('item info', 334, 52, 550, 354, [], 'description: 4 lines')],
 'training_menu': [('training list', 28, 110, 158, 240, ['Rest', 'STR Training', 'AGL Training', 'DEX Training', 'INT Training'], 'list box width'), ('member info', 334, 52, 550, 354, ['Bold', 'Loyal'], 'labels are pictures')],
}
def main():
    en = {}
    for p in glob.glob(ROOT + '/work/translation/en/*.en.json'):
        for k, v in json.load(open(p, encoding='utf-8')).items(): en.setdefault(v.strip(), []).append(k)
    out = {}; f = ImageFont.truetype('arialbd.ttf', 13); os.makedirs(ROOT + '/work/ui', exist_ok=True)
    for name, els in U.items():
        im = Image.open(f'{sys.argv[1]}/{name}.png').convert('RGB').resize((640, 480), Image.LANCZOS); d = ImageDraw.Draw(im); out[name] = []
        for i, (el, x0, y0, x1, y1, tx, note) in enumerate(els):
            x0, y0, x1, y1 = (round(v * K) for v in (x0, y0, x1, y1)); x1 = min(x1, 639); d.rectangle((x0, y0, x1, y1), outline=(255, 230, 0), width=2)
            t = f'{i + 1} {el}'; w = d.textlength(t, font=f); lx = min(x0, 636 - int(w)); ly = y0 - 16 if y0 >= 16 else y0; d.rectangle((lx, ly, lx + w + 4, ly + 16), fill=(255, 230, 0)); d.text((lx + 2, ly), t, fill=(0, 0, 0), font=f)
            out[name].append(dict(n=i + 1, element=el, x=x0, y=y0, width=x1 - x0, height=y1 - y0, limit=note, ids={t: en[t][:6] for t in tx if t in en}))
        im.save(ROOT + f'/work/ui/{name}.png')
    json.dump(dict(screen=[640, 480], source='emulator capture of the English build', screens=out), open(ROOT + '/work/ui/ui_elements.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print(len(out), 'screens', sum(map(len, out.values())), 'elements', [t for s in U.values() for e in s for t in e[5] if t not in en])
main()
