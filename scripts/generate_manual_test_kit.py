"""Generate printable synthetic physical test kit cards and PDF under data/manual_test_kit/."""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import qrcode


def _card(title: str, lines: list[str], qr_payload: str | None = None) -> Image.Image:
    img = Image.new("RGB", (1100, 560), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    font_hdr = ImageFont.load_default(size=24)
    font_body = ImageFont.load_default(size=32)
    font_foot = ImageFont.load_default(size=18)

    draw.rectangle([(16, 16), (1084, 544)], outline=(30, 41, 59), width=4)
    draw.rectangle([(16, 16), (1084, 72)], fill=(15, 23, 42))
    draw.text((34, 28), f"SYNTHETIC HACKATHON PROP — {title}", fill=(34, 211, 238), font=font_hdr)

    y = 108
    for line in lines:
        draw.text((40, y), line, fill=(15, 23, 42), font=font_body)
        y += 58

    if qr_payload:
        qr_img = qrcode.make(qr_payload).convert("RGB").resize((260, 260))
        img.paste(qr_img, (790, 120))

    draw.text((40, 502), "ARGUS Synthetic Test Kit · Fictional Data Only · Do Not Use For Real Engineering", fill=(100, 116, 139), font=font_foot)
    return img


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    out_dir = repo_root / "data" / "manual_test_kit"
    out_dir.mkdir(parents=True, exist_ok=True)

    cards = [
        ("01_chiller_apex_ch401_correct_label.png", "EQUIPMENT NAMEPLATE (APEX-CH-401)",
         ["TAG: APEX-CH-401", "MODEL: SYNTH-CHX-1200", "SERIAL: SN-APEX-CH401-01", "VOLTAGE: 480 V"],
         None),
        ("02_chiller_apex_ch401_wrong_voltage.png", "EQUIPMENT NAMEPLATE (ALT VOLTAGE)",
         ["TAG: APEX-CH-401", "MODEL: SYNTH-CHX-1200", "SERIAL: SN-APEX-CH401-01", "VOLTAGE: 208 V"],
         None),
        ("03_ups_apex_ups104_label.png", "EQUIPMENT NAMEPLATE (APEX-UPS-104)",
         ["TAG: APEX-UPS-104", "MODEL: SYNTH-UPS-500", "CATEGORY: UPS", "VOLTAGE: 480 V"],
         None),
        ("04_qr_asset_apex_ch401.png", "ASSET QR MARKER (APEX-CH-401)",
         ["PROJECT: PROJECT-APEX", "ASSET TAG: APEX-CH-401", "Scan with ARGUS Investigator"],
         json.dumps({"project_id": "PROJECT-APEX", "tag_number": "APEX-CH-401"})),
        ("05_qr_location_planned_f4_pr_b.png", "ZONE QR MARKER (LOC-F4-PR-B)",
         ["PROJECT: PROJECT-APEX", "ZONE: LOC-F4-PR-B", "Floor 4 · Plant Room B"],
         json.dumps({"project_id": "PROJECT-APEX", "location_id": "LOC-F4-PR-B"})),
        ("06_qr_location_wrong_f3_ups.png", "ZONE QR MARKER (LOC-F3-UPS)",
         ["PROJECT: PROJECT-APEX", "ZONE: LOC-F3-UPS", "Floor 3 · UPS Bay"],
         json.dumps({"project_id": "PROJECT-APEX", "location_id": "LOC-F3-UPS"})),
    ]

    imgs: list[Image.Image] = []
    for fname, title, lines, qr in cards:
        im = _card(title, lines, qr)
        im.save(out_dir / fname, format="PNG")
        imgs.append(im)

    imgs[0].save(out_dir / "ARGUS_PHYSICAL_TEST_KIT.pdf", save_all=True, append_images=imgs[1:])
    print(f"Generated {len(cards)} printable cards and ARGUS_PHYSICAL_TEST_KIT.pdf in {out_dir}")


if __name__ == "__main__":
    main()
