# Fil: Script/ikoner.py — Skarpa duotone-vektorikoner v3 för hela GUI:t
# © Copyright Tokke2 - All rights reserved
#
# Enhetligt ikonsystem v3 i appens brandpalett (djupblå #1E3A5F + accent
# #F6A03C + kritvit #FFFFFF) på 24×24 pixel-grid. Alla ikoner är rena
# redigerbara SVG:er:
#   • Skrivs lokalt till assets/ikoner/*.svg vid behov — och skriver ALDRIG
#     över användarens egna redigerade ikon-SVG:er (§5b; gitignore:ade).
#   • Oförändrade äldre inbyggda ikoner uppgraderas automatiskt till v3.
#   • Renderas med 4× supersampling + kantskärpning vid exakta pixelmått
#     (1x + 2x HiDPI) — knivskarpt på 100 %, 125 %, 150 % och 4K-skärmar.
#   • Variant "on_accent" byter #F6A03C → #FFFFFF och #1E3A5F → #10233B
#     så att ikoner på fyllda orangea #accent-knappar får maximal kontrast.

from __future__ import annotations

import hashlib
import io
import re
from pathlib import Path
from typing import Dict, Optional, Tuple

try:
    from Script import logotyp as _LogoModule
except ImportError:
    import logotyp as _LogoModule  # type: ignore[no-redef]

PRIMARY = "#1E3A5F"
ACCENT = "#F6A03C"

# Exakta SHA-256 (LF + CRLF) för oförändrade inbyggda v2-ikoner (v1.17.0–v1.18.1)
_LEGACY_V2_ICON_HASHES = frozenset({
    "01377025462e9f3bc6bc3e7f15f83a1409927c2addea7091866075b00b7909101"[:64],
    "01377025462e9f3bc6bc3e7f15f83a140927c2addea7091866075b00b7909101",
    "037cc95bae4dae52d505401641737eb7b46157c167e2013ca19e62bd95cbcddc",
    "03d60dff72629c294ec36d5e8b3c1b7451d12b154c5c42ee1c4c92ef02f23237",
    "084f4b6e9ccf262b042f54c69b6df48058dc622ceba5d0a33b8f05cd092d37e5",
    "0b0184136c9e7a4673a2ba29ccbd2e03b61784f32ca94037bb17102d8b3edcf9",
    "0e96ce9fcc823d3d19ea1f14f06fa1e62df86e5950372e1bcadce3d85a0480fc",
    "13f7ee3092f9ac152c8cdc129ccb99aaa195bb012c81f025fe8b67fdf9bd6b66",
    "14430f0ee264846a219330df84c367e8859cda46cb5d67a256fba109cd10af82",
    "1cdbbd803204ce86fd079a75b10c8a6b1053ba3094db65a31cb8d237d4fc66d1",
    "1ce3785f794ae1de53b5acefebe67871bc6ac15eeede93364ecb2f6b4fe0442e",
    "214e47b041b1dc83cfc50e587756bee20a2de26b5e30c99d7c582977b3255de3",
    "251055b245dda6d650fa598b0711d2044d6acf16188ff7ade18b3c87b24233ea",
    "30797bdbda3569953455edd213b1fce64dab30364eff06717e2da9f99f42e41f",
    "33e32aa08e6720ae98ef9ab347913e0debbefb52b94ab6edd1e15a96ce768cd9",
    "3bafe0a20525aa9dcc9210d82331c16f59976df41ddb436b362aec87ba9dbe2f",
    "3c8b6d874f4bbabb6480c7cf37a3751938a2c0bc8c485f1ed35e27dc70612f38",
    "3e8084cafec658b058ce1a1250c454a98a06433fe8a4541cfa2807f641fefd5e",
    "41007fcc3fc6518ae2125f90de4dc9ca62a80b9e6a14297f7a7eaa059f25d0dd",
    "417d3fc20feadd3ee734ec377633a190bd1a9468791ddecda4c1877e0248ec43",
    "418a062162b39d68038ddfe49238e43ceef7e4a8c28a444e313f182aa5e93594",
    "467e14d556bf0c55f2d8bf35aa7035668acb14827540deb10300d6841385af37",
    "4c0024a756b700536654fadba64a61417bce3e3a84e7228c235f72bdb389efe9",
    "50f7184aeb16a21dffd123219c19eee044a779555c3d011c39b9b12abbad0820",
    "647da89691fbe2badbfb015aec8a98e41f8884e16242c7c0e6c597e8ad22de3a",
    "692512d418c830d84bc9a76cb4e45d3836fb30c5b9015902db1ad4c3d5475402",
    "6a92890c1c8754600219ad0f5b24c87f4490bc60fb0daf5f8ea65f1ac3ba2ddf",
    "6b01106d2f914dc7948770f658f65055120d65116bad0afe5b47707859d020eae"[:64],
    "6b01106d2f914dc794874f658f65055120d65116bad0afe5b47707859d020eae",
    "6b1f9138618cac3e29ae32fdcfab4116f5a252d8be2d9eb033f3a6b636651606",
    "6f286903a0989f9bab714e563c1a08644c66559ffebf9307c50f900c1fc4738d",
    "7416a80c3e6bfc19e426ab856c00bca7d4b10494d7612baa8b97fd0dd7ab1e19",
    "7a20f0ddeb07e4f68d097fb8b4584c0b5ce3deac9ee78922118cc855f4942d69",
    "7d9ce3b4ecff774827394a03ed5c5c2c62a5be316bb4b04965c7693dea0fac96",
    "8009e82ca6cab706cb5a638cf165e77db152027fa2588c9d20d357ba064f82fb",
    "8385cbe0f291df3c15a42274b76651edf1faf440db97ad36aaeecd07429ee69e",
    "85477d5c79b36c77d25ac89a88d9e602a2e2f03068219d2d93d13a04011f3c10",
    "87656180c0b67dd03ce846baebfc97e6a248f38f2b29663c3efc6b68657f6e41",
    "87c1eb29cfa23b3f627c52cf0203268e100462d29be08723980a6cd783951475",
    "8aeac4aa4f38acd4eb200c53b11bef465b4ced5009f7341cf7cd6c2171268159",
    "9ee5844a0b45d3fdafb13e461fd87f25505f8c9e138b328011ca4038fbcc75f3",
    "9f69d78b9556b89cd4c6e927bc68ed3b965e12cea90a5f9a5b06e5222a8a143e",
    "aea368fdf8e1f3792eae5ea74a5bf8e349aea567dcacdf487765e42ac29c1639",
    "b2a46c6f886856136ca414b9eded7fcc7b963a3768ee6b96b31dd8c951815308",
    "b326df139a7754dd9fb9f38f4d710a0ccfce5510692d823522c1eaabeb487461",
    "b5dac4043739388e845bcd88a850f20b7cdc89a3069d94361095128060f2faaa",
    "c5b8f743854f1ea06d3d35f89f83e3652e219c762c7a50aa5c87ea14a6dd4726",
    "c7a44fbe30de9b2c601a211a2bca5d02d5a412a37d03371b9f0b61d187eb8fd7",
    "c996586e67337c953e3faaf1338079e76c05a86b2e0cfe6d0fb4c205cbcacc9d",
    "ca54f3910ab3d82c9cf93f6f80ddb4ba7769f54f217761a39a1609c5842d1d44",
    "cd8f3faaa3fb517704d019881a2076bcb6e1d0594b3dd26ed5ba8b0f447a71a6",
    "ce8b5de9fb0592c3fbfaf5f472f98865a9e70adc3ecd847c4a1eae18e0950277",
    "cf5ab548bbde38f97462654ecdbc04985b44a1d94abd839ed04514dee4230903",
    "d1d81b7cfbfd087a96dd5bb8bc038c871e4cf564c2ba83c0fd5d5e5df2e95745",
    "d566e8b2c6463b70419dc7cf370f83da3d7fae33ea505596f9d0031f1bd941c7",
    "d570c09596f75150afb351f63623c4ce021f411d18d5b0a9075baa42a37638d4",
    "d7afbf337dfeef80074cffc1d689740e6d80c106714846684e017d93054a5a89",
    "ddd81945c324ff08a5d484159f1014b317ed3cb5c44a929d0f47c69b64436451",
    "e2bbf4160e181e5f50a5acc33c4f0658c2e20071e9a6b2cacaf1536a21e1169e",
    "e7fcbe689304587964bc905d07af47c16fc59c2d72e6d09fac456cd7389b2baa",
    "e84fbe89f1de4797a8980ed3cbe95ec986196197a51183633d52bca54894d5ea",
    "eecb5634a3919d1c8535c43b38a91131bca60a156f5059dc0bbb79dcdd11e7ea",
    "f7852405710c8ab6e0066a52ef156722b16640acef6510e2a63626905b40261c",
    "f96516c16a4123d92c284ae98cf99d507dc5b5d9787cdd580808790923e82b3a",
    "fa2d58a0c3564add238c5ec6e9d734bdca013ff467c4196583bcb09723fa7978",
    "fd42228c6a6a1feac74befd50398050155604524b9d25f8705fdf1c2f712e887",
    "fd7c305a83f0a65d894bc4ba431ce30cee363171746eb85abc501a4ea4a0d20f",
    "ff71cf5ece3681f87bab2eea9a821c36cb632d19c6e6c7ecd99f437eee7dfd93",
})


def _svg(body: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        'viewBox="0 0 24 24" fill="none">\n'
        f"{body}\n"
        "</svg>\n"
    )


ICON_SVGS: Dict[str, str] = {
    # ── Flikar (tydliga, skarpa silhuetter) ──────────────
    "tab_generator": _svg(
        f'  <rect x="18" y="4.5" width="3.5" height="5.5" rx="1.2" fill="{ACCENT}"/>\n'
        '  <rect x="18" y="11.5" width="3" height="5" rx="1.1" fill="#2563EB"/>\n'
        f'  <rect x="3" y="2" width="15.5" height="20" rx="2.8" fill="{PRIMARY}"/>\n'
        '  <rect x="6.5" y="4.5" width="9.5" height="10.2" rx="1.5" fill="#FFFFFF"/>\n'
        f'  <rect x="8" y="6" width="6.5" height="2.2" rx="0.9" fill="{ACCENT}"/>\n'
        f'  <rect x="8" y="9.5" width="6.5" height="1.8" rx="0.8" fill="{PRIMARY}"/>\n'
        '  <circle cx="11.2" cy="18" r="2.2" fill="#FFFFFF"/>\n'
        f'  <circle cx="11.2" cy="18" r="1.1" fill="{PRIMARY}"/>'
    ),
    "tab_settings": _svg(
        f'  <path d="M3.5 6.5H20.5M3.5 12H20.5M3.5 17.5H20.5" stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <circle cx="8.5" cy="6.5" r="2.8" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.8"/>\n'
        f'  <circle cx="15.5" cy="12" r="2.8" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <circle cx="10" cy="17.5" r="2.8" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.8"/>'
    ),
    "tab_help": _svg(
        f'  <circle cx="12" cy="12" r="9.5" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M9.5 9.2C9.8 7.6 11 6.8 12.4 6.8C14 6.8 15.1 7.8 15.1 9.2C15.1 10.5 14.1 11.2 13 11.8C12.3 12.2 12 12.7 12 13.6" '
        f'stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <circle cx="12" cy="17" r="1.6" fill="{ACCENT}"/>'
    ),
    "tab_logs": _svg(
        f'  <rect x="3.5" y="2.8" width="17" height="18.4" rx="2.8" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <rect x="6.5" y="6.2" width="11" height="2.4" rx="1" fill="{ACCENT}"/>\n'
        f'  <path d="M6.8 11.8H16.8M6.8 15.6H12.8" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <circle cx="16.4" cy="15.8" r="2.4" fill="{ACCENT}"/>'
    ),

    # ── Logotyp & tryckvektor ────────────────────────────
    "refresh": _svg(
        f'  <path d="M19.8 12.2A7.8 7.8 0 1 1 17.5 6.6" stroke="{PRIMARY}" stroke-width="2.4" stroke-linecap="round"/>\n'
        f'  <path d="M18.5 3.2V7.6H14.1" stroke="{ACCENT}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "inkscape_link": _svg(
        f'  <path d="M9.6 14.4L14.4 9.6" stroke="{ACCENT}" stroke-width="2.6" stroke-linecap="round"/>\n'
        f'  <path d="M8.5 11.2L6.4 13.3A3.8 3.8 0 0 0 11.8 18.7L13.9 16.6" stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <path d="M15.5 12.8L17.6 10.7A3.8 3.8 0 0 0 12.2 5.3L10.1 7.4" stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round"/>'
    ),
    "inkscape_unlink": _svg(
        f'  <path d="M8.2 11.8L6.4 13.6A3.6 3.6 0 0 0 11.5 18.7L13.3 16.9" stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <path d="M15.8 12.2L17.6 10.4A3.6 3.6 0 0 0 12.5 5.3L10.7 7.1" stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <path d="M4.8 4.8L19.2 19.2" stroke="{ACCENT}" stroke-width="2.5" stroke-linecap="round"/>'
    ),
    "folder_image": _svg(
        f'  <path d="M2.8 7.2C2.8 6 3.8 5 5 5H9.4L11.5 7.2H19C20.2 7.2 21.2 8.2 21.2 9.4V17.8C21.2 19 20.2 20 19 20H5C3.8 20 2.8 19 2.8 17.8V7.2Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <circle cx="8.8" cy="11.8" r="2" fill="{ACCENT}"/>\n'
        f'  <path d="M6.2 17.5L10.8 13.2L13.8 15.8L16.2 13.8L18.8 17.5" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "star_logo": _svg(
        f'  <path d="M12 2.5L14.9 8.2L21.2 9.1L16.6 13.5L17.7 19.8L12 16.8L6.3 19.8L7.4 13.5L2.8 9.1L9.1 8.2L12 2.5Z" '
        f'fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="2" stroke-linejoin="round"/>'
    ),
    "vector_print": _svg(
        f'  <path d="M5.5 18.5C5.5 11.5 10.5 6.5 18.5 6.5" stroke="{PRIMARY}" stroke-width="2.4" stroke-linecap="round"/>\n'
        f'  <path d="M5.5 11.5H13.5" stroke="{ACCENT}" stroke-width="2" stroke-linecap="round" stroke-dasharray="2.2 2.2"/>\n'
        f'  <rect x="3" y="16" width="5" height="5" rx="1.2" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.8"/>\n'
        f'  <rect x="16" y="4" width="5" height="5" rx="1.2" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.8"/>\n'
        f'  <circle cx="15.5" cy="16.5" r="3.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>'
    ),
    "folder_open": _svg(
        f'  <path d="M3 6.8C3 5.7 3.9 4.8 5 4.8H9.2L11.2 6.8H19C20.1 6.8 21 7.7 21 8.8V10.2H5.4L3 17.8V6.8Z" fill="{ACCENT}"/>\n'
        f'  <path d="M3 18.2L5.6 10.2H21.4L18.8 18.2C18.5 19 17.8 19.5 16.9 19.5H4.5C3.5 19.5 2.8 19 3 18.2Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.1" stroke-linejoin="round"/>'
    ),
    "clear_x": _svg(
        f'  <circle cx="12" cy="12" r="9.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M8.8 8.8L15.2 15.2M15.2 8.8L8.8 15.2" stroke="{ACCENT}" stroke-width="2.6" stroke-linecap="round"/>'
    ),

    # ── PDF, utskrift, arkivindex & verifikat ────────────
    "pdf_create": _svg(
        f'  <path d="M5.8 2.5H14.2L19.5 7.8V19.5C19.5 20.6 18.6 21.5 17.5 21.5H5.8C4.7 21.5 3.8 20.6 3.8 19.5V4.5C3.8 3.4 4.7 2.5 5.8 2.5Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2" stroke-linejoin="round"/>\n'
        f'  <path d="M14 2.8V8H19.2" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'  <rect x="6.8" y="11.8" width="9.8" height="6" rx="1.6" fill="{ACCENT}"/>\n'
        f'  <path d="M7.5 8.8H11.8" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>'
    ),
    "printer": _svg(
        f'  <rect x="6.5" y="2.8" width="11" height="5.2" rx="1.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <rect x="2.8" y="8" width="18.4" height="8.6" rx="2.4" fill="{PRIMARY}"/>\n'
        f'  <circle cx="17.4" cy="11.2" r="1.5" fill="{ACCENT}"/>\n'
        f'  <rect x="6.5" y="14" width="11" height="7.2" rx="1.3" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2"/>\n'
        f'  <path d="M9 17.5H15" stroke="{ACCENT}" stroke-width="2.2" stroke-linecap="round"/>'
    ),
    "archive_index": _svg(
        f'  <rect x="3.2" y="2.8" width="17.6" height="18.4" rx="2.6" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <rect x="6.2" y="6.2" width="3.8" height="2.6" rx="0.9" fill="{ACCENT}"/>\n'
        f'  <path d="M12 7.5H17.6" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <rect x="6.2" y="10.7" width="3.8" height="2.6" rx="0.9" fill="{ACCENT}"/>\n'
        f'  <path d="M12 12H17.6" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <rect x="6.2" y="15.2" width="3.8" height="2.6" rx="0.9" fill="{ACCENT}"/>\n'
        f'  <path d="M12 16.5H17.6" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>'
    ),
    "export_box": _svg(
        f'  <path d="M3.8 13.8V18.6C3.8 19.8 4.7 20.8 5.9 20.8H18.1C19.3 20.8 20.2 19.8 20.2 18.6V13.8" '
        f'stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <path d="M12 15.2V3.8" stroke="{ACCENT}" stroke-width="2.6" stroke-linecap="round"/>\n'
        f'  <path d="M7.6 8.2L12 3.8L16.4 8.2" stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "voucher": _svg(
        f'  <path d="M4.8 2.8H19.2V21.2L16.6 19.3L14.3 21.2L12 19.3L9.7 21.2L7.4 19.3L4.8 21.2V2.8Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2" stroke-linejoin="round"/>\n'
        f'  <rect x="7.8" y="6" width="8.4" height="3" rx="1.1" fill="{ACCENT}"/>\n'
        f'  <path d="M8 11.8H16M8 15.2H13.6" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>'
    ),

    # ── Diagnostik & logghantering ───────────────────────
    "diagnostics": _svg(
        f'  <rect x="4.8" y="4.5" width="14.4" height="16.8" rx="2.4" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <rect x="8.2" y="2.3" width="7.6" height="4.2" rx="1.5" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.8"/>\n'
        f'  <path d="M7.8 13.2H10L11.4 10L13.1 15.8L14.5 13.2H16.4" '
        f'stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "save_export": _svg(
        f'  <path d="M5 3.8H16.2L19.8 7.4V19C19.8 20.2 18.8 21.2 17.6 21.2H5C3.8 21.2 2.8 20.2 2.8 19V6C2.8 4.8 3.8 3.8 5 3.8Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2" stroke-linejoin="round"/>\n'
        f'  <rect x="6.8" y="3.8" width="7.8" height="5.2" rx="1.1" fill="{ACCENT}"/>\n'
        f'  <rect x="6.6" y="13" width="9.8" height="8.2" rx="1.3" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="1.9"/>'
    ),
    "trash": _svg(
        f'  <path d="M4.2 6.5H19.8" stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round"/>\n'
        f'  <path d="M8.8 6.5V4.4C8.8 3.8 9.3 3.3 9.9 3.3H14.1C14.7 3.3 15.2 3.8 15.2 4.4V6.5" stroke="{ACCENT}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <path d="M6.4 6.5L7.3 19.3C7.4 20.3 8.2 21 9.2 21H14.8C15.8 21 16.6 20.3 16.7 19.3L17.6 6.5" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2" stroke-linejoin="round"/>\n'
        f'  <path d="M10.2 10.5V16.8M13.8 10.5V16.8" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round"/>'
    ),
    "search": _svg(
        f'  <circle cx="10.6" cy="10.6" r="6.6" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.3"/>\n'
        f'  <path d="M15.8 15.8L20.4 20.4" stroke="{ACCENT}" stroke-width="2.8" stroke-linecap="round"/>'
    ),

    # ── Menyer, donationer, system & tray ────────────────
    "update_download": _svg(
        f'  <circle cx="12" cy="12" r="9.4" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M12 6.5V14.8" stroke="{ACCENT}" stroke-width="2.5" stroke-linecap="round"/>\n'
        f'  <path d="M8.4 11.6L12 15.2L15.6 11.6" stroke="{PRIMARY}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'  <path d="M8.2 17.6H15.8" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>'
    ),
    "clock_auto": _svg(
        f'  <circle cx="12" cy="12" r="9.4" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M12 6.8V12L15.6 14.2" stroke="{ACCENT}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'  <circle cx="12" cy="12" r="1.5" fill="{PRIMARY}"/>'
    ),
    "rocket_autostart": _svg(
        f'  <path d="M13.6 4C17 3.4 19.6 4 20.2 4.6C20.8 5.2 21.4 7.8 20.8 11.2L14.2 17.8L7 10.6L13.6 4Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2" stroke-linejoin="round"/>\n'
        f'  <circle cx="15.2" cy="9.5" r="2.1" fill="{ACCENT}"/>\n'
        f'  <path d="M6.8 14.2L3.8 20.2L9.8 17.2" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.9" stroke-linejoin="round"/>'
    ),
    "shortcut_pin": _svg(
        f'  <rect x="3.2" y="3.8" width="17.6" height="13.2" rx="2.4" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M8.2 20.6H15.8M12 17V20.6" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <path d="M9.4 12.6L14.6 7.4M10.4 7.4H14.6V11.6" stroke="{ACCENT}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "globe_lang": _svg(
        f'  <circle cx="12" cy="12" r="9.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <ellipse cx="12" cy="12" rx="4.2" ry="9.2" stroke="{ACCENT}" stroke-width="2"/>\n'
        f'  <path d="M3.2 12H20.8" stroke="{PRIMARY}" stroke-width="2"/>'
    ),
    "heart_support": _svg(
        f'  <path d="M12 20.4C12 20.4 3.6 15.1 3.6 9.1C3.6 6.2 5.8 4.2 8.5 4.2C10.2 4.2 11.4 5.1 12 6.4C12.6 5.1 13.8 4.2 15.5 4.2C18.2 4.2 20.4 6.2 20.4 9.1C20.4 15.1 12 20.4 12 20.4Z" '
        f'fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="2.1" stroke-linejoin="round"/>\n'
        '  <path d="M7.2 8.5C7.2 7.3 8.1 6.5 9.2 6.5" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round"/>'
    ),
    "paypal_donate": _svg(
        f'  <rect x="3.5" y="3" width="17" height="18" rx="4" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M8.5 17.5L10.2 6.5H14.5C16.4 6.5 17.4 7.6 17.1 9.5C16.8 11.4 15.4 12.5 13.4 12.5H10.8L10 17.5H8.5Z" '
        f'fill="{PRIMARY}"/>\n'
        f'  <path d="M10.6 14.5H13.8C15.5 14.5 16.7 13.5 17 11.8" stroke="{ACCENT}" stroke-width="2.4" stroke-linecap="round"/>'
    ),
    "kofi_coffee": _svg(
        f'  <path d="M4 8.5H16.5V14.5C16.5 17.5 14.1 19.8 11.2 19.8H9.3C6.4 19.8 4 17.5 4 14.5V8.5Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2" stroke-linejoin="round"/>\n'
        f'  <path d="M16.5 9.8H18.5C19.8 9.8 20.8 10.8 20.8 12.1C20.8 13.4 19.8 14.4 18.5 14.4H16.5" '
        f'stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <path d="M10.2 16.2C10.2 16.2 7.2 14.2 7.2 12.1C7.2 11.1 8 10.4 8.9 10.4C9.5 10.4 10 10.7 10.2 11.2C10.5 10.7 11 10.4 11.6 10.4C12.5 10.4 13.3 11.1 13.3 12.1C13.3 14.2 10.2 16.2 10.2 16.2Z" '
        f'fill="{ACCENT}"/>\n'
        f'  <path d="M8 4.2V6.2M12.2 4.2V6.2" stroke="{ACCENT}" stroke-width="2" stroke-linecap="round"/>'
    ),
    "github_code": _svg(
        f'  <rect x="2.8" y="3.8" width="18.4" height="16.4" rx="3.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M9.4 9.2L6.2 12L9.4 14.8M14.6 9.2L17.8 12L14.6 14.8" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'  <path d="M13.2 8.4L10.8 15.6" stroke="{ACCENT}" stroke-width="2.2" stroke-linecap="round"/>'
    ),
    "bug_report": _svg(
        f'  <rect x="7.4" y="7.4" width="9.2" height="11.2" rx="4.6" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M9.4 7.4C9.4 5.7 10.5 4.6 12 4.6C13.5 4.6 14.6 5.7 14.6 7.4" stroke="{PRIMARY}" stroke-width="2.1"/>\n'
        f'  <path d="M3.8 10H7.4M16.6 10H20.2M3.4 13.5H7.4M16.6 13.5H20.6M4.4 17H7.8M16.2 17H19.6" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round"/>'
    ),
    "info_about": _svg(
        f'  <circle cx="12" cy="12" r="9.4" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M12 10.8V16.6" stroke="{PRIMARY}" stroke-width="2.4" stroke-linecap="round"/>\n'
        f'  <circle cx="12" cy="7.4" r="1.6" fill="{ACCENT}"/>'
    ),
    "window_show": _svg(
        f'  <rect x="3.2" y="4.2" width="17.6" height="15.6" rx="2.6" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <rect x="3.2" y="4.2" width="17.6" height="4.5" rx="2" fill="{ACCENT}"/>\n'
        f'  <path d="M8.8 14.8L12 11.6L15.2 14.8" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "power_quit": _svg(
        f'  <path d="M12 3.5V11.5" stroke="{ACCENT}" stroke-width="2.6" stroke-linecap="round"/>\n'
        f'  <path d="M7 6.5A8 8 0 1 0 17 6.5" stroke="{PRIMARY}" stroke-width="2.3" stroke-linejoin="round" stroke-linecap="round"/>'
    ),
    "shield_heal": _svg(
        f'  <path d="M12 2.8L19.2 5.6V11.4C19.2 15.8 16.1 19.3 12 20.8C7.9 19.3 4.8 15.8 4.8 11.4V5.6L12 2.8Z" '
        f'fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2" stroke-linejoin="round"/>\n'
        f'  <path d="M12 8.4V15.2M8.6 11.8H15.4" stroke="{ACCENT}" stroke-width="2.6" stroke-linecap="round"/>'
    ),
    "backup_zip": _svg(
        f'  <rect x="3.5" y="4" width="17" height="16.5" rx="2.8" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M11 4V11.5H14V4" fill="{ACCENT}"/>\n'
        f'  <path d="M12.5 5.5H13.5M11.5 7.5H12.5M12.5 9.5H13.5" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round"/>\n'
        f'  <path d="M9.2 14.5L12 17.3L14.8 14.5M12 12.2V17" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "restore_zip": _svg(
        f'  <rect x="3.5" y="4" width="17" height="16.5" rx="2.8" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M11 4V10.5H14V4" fill="{ACCENT}"/>\n'
        f'  <path d="M9.2 15.5L12 12.7L14.8 15.5M12 18V13" stroke="{PRIMARY}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "copy_logs": _svg(
        f'  <rect x="7.5" y="6.5" width="12.5" height="14.5" rx="2.3" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.1"/>\n'
        f'  <path d="M5.5 16.5H4.8C3.8 16.5 3 15.7 3 14.7V4.8C3 3.8 3.8 3 4.8 3H13.2C14.2 3 15 3.8 15 4.8V6.5" '
        f'fill="none" stroke="{ACCENT}" stroke-width="2.2" stroke-linecap="round"/>\n'
        f'  <path d="M10.5 11H17M10.5 14.2H17M10.5 17.4H14.8" stroke="{PRIMARY}" stroke-width="1.9" stroke-linecap="round"/>'
    ),
    "check_all": _svg(
        f'  <rect x="3.5" y="3.5" width="17" height="17" rx="3.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M7.6 12.3L10.6 15.3L16.6 8.8" stroke="{ACCENT}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "uncheck_all": _svg(
        f'  <rect x="3.5" y="3.5" width="17" height="17" rx="3.2" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <rect x="7.5" y="11" width="9" height="2.2" rx="1.1" fill="{ACCENT}"/>'
    ),
    "paste_list": _svg(
        f'  <rect x="4.5" y="5" width="15" height="16" rx="2.5" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <rect x="8.5" y="2.8" width="7" height="4" rx="1.5" fill="{ACCENT}" stroke="{PRIMARY}" stroke-width="1.8"/>\n'
        f'  <path d="M8 10.5H16M8 14H16M8 17.5H13.5" stroke="{PRIMARY}" stroke-width="2" stroke-linecap="round"/>'
    ),
    "undo_restore": _svg(
        f'  <path d="M8.5 7.5L4.5 11.5L8.5 15.5" stroke="{ACCENT}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'  <path d="M5 11.5H14.2C17.2 11.5 19.5 13.6 19.5 16.3C19.5 18.2 18.4 19.6 16.8 20.2" stroke="{PRIMARY}" stroke-width="2.2" stroke-linecap="round"/>'
    ),
    "theme_palette": _svg(
        f'  <circle cx="12" cy="12" r="9" fill="#FFFFFF" stroke="{PRIMARY}" stroke-width="2.2"/>\n'
        f'  <path d="M12 3A9 9 0 0 1 12 21V3Z" fill="{ACCENT}"/>\n'
        f'  <circle cx="12" cy="12" r="9" fill="none" stroke="{PRIMARY}" stroke-width="2.2"/>'
    ),
}

# Mappning från kanonisk svensk UI-text → ikonnamn
TEXT_TO_ICON: Dict[str, str] = {
    # Flikar
    "Generator": "tab_generator",
    "Inställningar": "tab_settings",
    "Hjälp": "tab_help",
    "Loggar": "tab_logs",
    # Knappar i Generator / Logotyp
    "↻": "refresh",
    "🔗 Koppla Inkscape": "inkscape_link",
    "🔌 Koppla bort Inkscape": "inkscape_unlink",
    "📁 Välj logotyp (PDF/SVG/EPS…)": "folder_image",
    "⭐ Använd appens logotyp (vektor)": "star_logo",
    "🎨 Exportera tryckvektor (SVG + CMYK-PDF)": "vector_print",
    "📂 Öppna Logotyp-mappen": "folder_open",
    "✕ Ta bort logotyp": "clear_x",
    "📄 SKAPA PDF": "pdf_create",
    "🖨 Skriv ut direkt": "printer",
    "🗂 Skapa arkivindex (A4)": "archive_index",
    "📤 Öppna Export-mappen": "export_box",
    "🧾 Skapa STANDARD (2 / månad)": "voucher",
    "🧾 Skapa valt antal / månad": "voucher",
    "🧾 Skapa BÅDA (1 & 2 per månad)": "voucher",
    # Inställningar / Hjälp / Loggar / Donationer
    "⬇️ Sök uppdatering": "update_download",
    "🩺 Självläkning & kontrollera filer": "shield_heal",
    "📋 Skapa diagnostikrapport": "diagnostics",
    "📋 Kopiera dagens loggar": "copy_logs",
    "📋 Kopiera alla loggar": "copy_logs",
    "📦 Säkerhetskopiera lokal data (ZIP)": "backup_zip",
    "📥 Återställ lokal backup (ZIP)…": "restore_zip",
    "💖 Stöd / Donera": "heart_support",
    "💾 Exportera": "save_export",
    "🔄 Uppdatera": "refresh",
    "🖨 Skriv ut igen": "printer",
    "✕ Rensa valda fel": "clear_x",
    "🗑 Rensa alla": "trash",
    # Etikett-snabbverktyg & Tema (v1.21.0)
    "☑ Markera alla": "check_all",
    "☐ Avmarkera alla": "uncheck_all",
    "📋 Klistra in lista": "paste_list",
    "🗑 Rensa rader": "trash",
    "↩ Ångra": "undo_restore",
    "🌓 Tema": "theme_palette",
    "🌓 Tema / Theme": "theme_palette",
    # Menyer & Tray & Donationsmeny
    "⬇️ Sök uppdatering nu": "update_download",
    "🕒 Auto-uppdatering 00:00 varje dag": "clock_auto",
    "📂 Öppna Export-mappen": "folder_open",
    "🚀 Autostart vid inloggning": "rocket_autostart",
    "📎 Skapa skrivbordsgenväg": "shortcut_pin",
    "🌍 Språk / Language": "globe_lang",
    "💖 Stöd Pärmetikett Generator…": "heart_support",
    "💖 &Donera / Stöd": "heart_support",
    "Donera via PayPal": "paypal_donate",
    "Bjud på en kaffe via Ko-fi": "kofi_coffee",
    "💖 Visa donationsuppgifter…": "heart_support",
    "⭐ Ge en stjärna på GitHub": "star_logo",
    "🌐 GitHub-projektet": "github_code",
    "🐞 Rapportera fel / förslag": "bug_report",
    "ℹ️ Om Pärmetikett Generator": "info_about",
    "Visa Pärmetikett Generator": "window_show",
    "Avsluta": "power_quit",
}

_LEADING_EMOJI_RE = re.compile(
    r"^(?:[📄🖨🗂📤⬇️🕒🚀📁⭐📂✕🧾📋🔗🔌💾🔄🗑💖🌐🐞ℹ️📎🌍🔽🎨🩺↻☕📦📥☑☐↩🌓🧹]\uFE0F?\s*)+"
)

_ICON_PNG_CACHE: Dict[Tuple[str, int, str, str], bytes] = {}


def strip_leading_symbol(text: str) -> str:
    """Tar bort inledande emoji när riktig vektorikon visas bredvid.

    För ensam symbolknapp (t.ex. '↻') returneras '' så knappen visar
    enbart den centrerade skarpa vektorikonen.
    """
    cleaned = _LEADING_EMOJI_RE.sub("", text or "").strip()
    return cleaned


def svg_for_variant(name: str, variant: str = "default") -> Optional[str]:
    """Returnerar SVG-källan för *name*, anpassad för knapp-/temavariant."""
    svg = ICON_SVGS.get(name)
    if not svg:
        return None
    if variant == "on_accent":
        # Högkontrast på orange (#F6A03C) bakgrund
        svg = svg.replace(ACCENT, "#FFFFFF").replace(PRIMARY, "#10233B")
    elif variant == "dark":
        # Högkontrast på mörk knapp/flik (#1B2838)
        svg = (
            svg.replace("#FFFFFF", "#24364B")
            .replace(PRIMARY, "#E4EEF8")
            .replace(ACCENT, "#FFB04E")
        )
    return svg


def _is_legacy_builtin_icon(path: Path) -> bool:
    try:
        raw = path.read_bytes()
    except OSError:
        return False
    digest = hashlib.sha256(raw).hexdigest()
    if digest in _LEGACY_V2_ICON_HASHES:
        return True
    norm = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    return norm in _LEGACY_V2_ICON_HASHES


def ensure_local_icons(icons_dir: Path) -> Dict[str, bool]:
    """Skriver alla ikon-SVG:er till assets/ikoner/ OM de saknas (§5b).

    Skriver ALDRIG över användarens egna redigerade ikon-SVG:er — endast
    oförändrade äldre inbyggda v2-ikoner uppgraderas automatiskt till v3.
    """
    icons_dir = Path(icons_dir)
    created: Dict[str, bool] = {}
    try:
        icons_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return {name: False for name in ICON_SVGS}

    for name, content in ICON_SVGS.items():
        path = icons_dir / f"{name}.svg"
        if path.exists() and not _is_legacy_builtin_icon(path):
            created[name] = False
            continue
        try:
            path.write_text(content, encoding="utf-8", newline="\n")
            created[name] = True
        except OSError:
            created[name] = False
    return created


def render_icon_png_bytes(
    name: str,
    size_px: int = 24,
    variant: str = "default",
    icons_dir: Optional[Path] = None,
) -> Optional[bytes]:
    """Renderar ikon-SVG till 4× supersamplad skarp RGBA-PNG i minnet (med cache)."""
    cache_key = (
        name,
        int(size_px),
        variant,
        str(icons_dir) if icons_dir is not None else "",
    )
    if cache_key in _ICON_PNG_CACHE:
        return _ICON_PNG_CACHE[cache_key]

    mod = _LogoModule._pymupdf_module()
    if mod is None:
        return None

    svg_text: Optional[str] = None
    if icons_dir is not None:
        disk_svg = Path(icons_dir) / f"{name}.svg"
        if disk_svg.is_file():
            try:
                svg_text = disk_svg.read_text(encoding="utf-8")
                if variant == "on_accent":
                    svg_text = svg_text.replace(ACCENT, "#FFFFFF").replace(
                        PRIMARY, "#10233B"
                    )
                elif variant == "dark":
                    svg_text = (
                        svg_text.replace("#FFFFFF", "#24364B")
                        .replace(PRIMARY, "#E4EEF8")
                        .replace(ACCENT, "#FFB04E")
                    )
            except OSError:
                svg_text = None
    if svg_text is None:
        svg_text = svg_for_variant(name, variant)
    if not svg_text:
        return None

    try:
        oversampled = max(size_px * 4, 96)
        doc = mod.open(stream=svg_text.encode("utf-8"), filetype="svg")
        page = doc.load_page(0)
        scale = oversampled / max(page.rect.width or 24.0, 1.0)
        pix = page.get_pixmap(
            matrix=mod.Matrix(scale, scale), alpha=True, annots=False
        )
        raw_png = pix.tobytes("png")
        doc.close()

        from PIL import Image, ImageFilter
        with Image.open(io.BytesIO(raw_png)) as src:
            rgba = src.convert("RGBA")
            rgba.load()
        if rgba.size != (size_px, size_px):
            try:
                resample = Image.Resampling.LANCZOS
            except AttributeError:
                resample = Image.LANCZOS
            rgba = rgba.resize((size_px, size_px), resample)
            rgba = rgba.filter(
                ImageFilter.UnsharpMask(radius=0.55, percent=65, threshold=2)
            )
        out = io.BytesIO()
        rgba.save(out, format="PNG")
        data = out.getvalue()
        _ICON_PNG_CACHE[cache_key] = data
        return data
    except Exception:
        return None


__all__ = [
    "ICON_SVGS",
    "TEXT_TO_ICON",
    "ensure_local_icons",
    "render_icon_png_bytes",
    "strip_leading_symbol",
    "svg_for_variant",
]
