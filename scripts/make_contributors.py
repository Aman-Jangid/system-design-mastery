"""Generate one small SVG card per contributor for the README: a round avatar and their name.

Usage (from the repo root):   python scripts/make_contributors.py

GitHub strips CSS from READMEs, so an <img> of a square avatar can't be made round there.
Instead each card is an SVG with the avatar embedded and clipped to a circle. The card has its
own dark background, so it looks the same in GitHub's light and dark themes.

This script downloads each avatar from GitHub once, when you run it. Add new contributors to
CONTRIBUTORS (login, numeric user ID, display name), run it, and commit the new SVG.
"""

from __future__ import annotations

import base64
import html
import urllib.request
from pathlib import Path

CONTRIBUTORS = [
    ("mannietech15", 221562541, "Manasseh"),
    ("Codre01", 133000578, "Olaoye Paul Kolade"),
    ("techkayacodes", 74741855, "Kemal Codes"),
    ("ywxy12138", 176694876, "Ziheng Wang"),
    ("jamesyshd19-cmyk", 335269212, "James Yoshida"),
    ("cloudgpuapp", 129925370, "CloudGPU"),
    ("iyazici00", 114590000, "isodev"),
    ("omkar31official-stack", 233003730, "Omkar Thakarkar"),
    ("MMH5429", 186474709, "MMH5429"),
    ("Tejaa11", 229260707, "Tejas Dadhich"),
    ("rohit51420", 185468134, "Rohit Bhattacharyay"),
    ("Aadithya-kl", 193328253, "K L Aadithya"),
    ("Dani-Google", 112775035, "Danish Dev"),
    ("Abdulrehman1978", 209780217, "Abdulrehman Satkut"),
    ("qorud02", 74843284, "Kyunghan Bae"),
    ("haseemajaz", 41672065, "Haseem Ajaz"),
    ("8Ashwinee", 202707407, "Ashwinee Siyane"),
    ("bluzername", 12148037, "Evyatar Bluzer"),
    ("aliang5204", 288345351, "aliang"),
    ("vzorvaniy", 367418928, "vzorvaniy"),
    ("atom2558", 172835377, "atom2558"),
    ("808kirai", 323141326, "Rooney James"),
    ("zxokam", 133028949, "Zaid Coder"),
    ("princsh", 370087052, "princsh"),
    ("Genius-mu", 164032296, "Mustopha Adegbite"),
    ("limeefun", 132744350, "limeefun"),
    ("webinstudio-plugins", 339512356, "Webin Studio"),
    ("ImagineNotChetng", 82060804, "Luis A.Muniz Irizarry"),
    ("laozhej", 104217479, "Asahi Arataki"),
    ("Stephen-Agyemang", 218299657, "Stephen Agyemang"),
    ("inanitynoupcase", 84982266, "BlueDawn"),
    ("Pioneer113", 202149127, "Pioneer113"),
    ("cyber-suraj", 227524624, "cyber-suraj"),
    ("Y-Harsha-Vardhan", 178079269, "Nova_Storm07"),
    ("akshaytheflash", 218779263, "Akshay Rajhans"),
    ("Surgoz", 208219316, "Surgoz"),
    ("Pybsama", 294532706, "sama Pyb"),
    ("tolgacodes-dev", 35390723, "Tolga"),
    ("Ganeshredd", 88194629, "Ganeshredd"),
    ("santhosh210719", 198069783, "Santhosh R"),
    ("lumpenop", 68418005, "LUMPEN"),
    ("Claniel", 63687337, "Claniel"),
    ("VamikaSinghal", 61896668, "Vamika Singhal"),
    ("lschiaffino", 8329443, "Lautaro Schiaffino"),
    ("Terru03", 40764258, "Terru03"),
    ("kiqicc", 104434068, "kkki"),
    ("y-67-l", 328404377, "y-67-l"),
    ("kaanuunl", 316633996, "Kaan"),
    ("shivam-mishra-music", 187951389, "Shivam Mishra"),
    ("yyh9527J", 204536829, "yanh"),
    ("KemalG-u", 176588062, "Kemal"),
    ("rajvveer", 121601167, "Rajveer Shekhawat"),
    ("manishtiwari2", 181321074, "Manish Tiwari"),
]

OUT = Path(__file__).resolve().parent.parent / "assets" / "contributors"
CARD, LINE, TEXT = "#151A21", "#2A313B", "#ECE8E1"
SANS = "'Schibsted Grotesk', -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
W, H, R = 136, 150, 44  # card width, card height, avatar radius
CX, CY = W / 2, 16 + R + 3  # avatar centre, leaving room for the ring at the top


def avatar(user_id: int) -> tuple[str, bytes]:
    # s=200: twice the drawn size, so it stays sharp on high-density screens.
    url = f"https://avatars.githubusercontent.com/u/{user_id}?v=4&s=200"
    with urllib.request.urlopen(url, timeout=30) as response:
        data = response.read()
    # Trust the file's own first bytes, not the URL: GitHub serves PNG or JPEG.
    mime = "image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
    return mime, data


def card(login: str, name: str, mime: str, data: bytes) -> str:
    image = f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
    label = html.escape(name)
    # Long names get a smaller size so they fit the card even in a wide fallback font.
    size = 13 if len(name) <= 15 else 11.5
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" '
        f'height="{H}" role="img" aria-label="{label}">\n'
        f'<defs><clipPath id="c"><circle cx="{CX}" cy="{CY}" r="{R}"/></clipPath></defs>\n'
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="{CARD}" '
        f'stroke="{LINE}"/>\n'
        f'<image href="{image}" x="{CX - R}" y="{CY - R}" width="{2 * R}" height="{2 * R}" '
        f'clip-path="url(#c)" preserveAspectRatio="xMidYMid slice"/>\n'
        f'<circle cx="{CX}" cy="{CY}" r="{R + 1}" fill="none" stroke="{LINE}" '
        f'stroke-width="2"/>\n'
        f'<text x="{CX}" y="{H - 20}" text-anchor="middle" fill="{TEXT}" font-family="{SANS}" '
        f'font-size="{size}" font-weight="700">{label}</text>\n'
        "</svg>\n"
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for login, user_id, name in CONTRIBUTORS:
        mime, data = avatar(user_id)
        target = OUT / f"{login}.svg"
        target.write_text(card(login, name, mime, data), encoding="utf-8")
        print(f"wrote {target.relative_to(OUT.parent.parent)}")


if __name__ == "__main__":
    main()
