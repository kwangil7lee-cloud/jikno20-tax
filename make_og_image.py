"""OG 공유 이미지(1200x630) 생성 스크립트.

사용법: python3 make_og_image.py
결과: og-image.png (build_tax_site.py가 dist/로 복사)
"""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"


def font(size):
    return ImageFont.truetype(FONT_PATH, size)


def draw_text(draw, xy, text, size, fill, bold=0):
    draw.text(xy, text, font=font(size), fill=fill, stroke_width=bold, stroke_fill=fill)


def make():
    img = Image.new("RGB", (W, H), "#0B1220")
    # 대각선에 가까운 세로 그라데이션 (#0B1220 -> #12325B)
    top = (11, 18, 32)
    bottom = (18, 50, 91)
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        for x in range(W):
            # 오른쪽으로 갈수록 살짝 밝게
            k = 0.92 + 0.16 * (x / (W - 1))
            px[x, y] = (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)))

    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((28, 28, W - 28, H - 28), radius=28, outline="#2563EB", width=3)

    gold = "#FACC15"
    white = "#F8FAFC"
    sub = "#CBD5E1"
    muted = "#94A3B8"

    draw_text(draw, (76, 78), "직노20퍼센트 절세 레이더", 34, gold, bold=1)
    draw_text(draw, (74, 150), "2026년 귀속 연말정산", 72, white, bold=2)
    draw_text(draw, (74, 238), "환급액 계산기", 86, gold, bold=3)
    draw_text(draw, (76, 356), "총급여·카드·의료비·연금·월세 입력", 30, sub)
    draw_text(draw, (76, 398), "예상 환급액과 남은 한도를 바로 확인", 30, sub)
    draw_text(draw, (76, 548), "jikno20-tax.pages.dev/year-end", 28, muted)

    # 오른쪽 결과 카드
    cx1, cy1, cx2, cy2 = 760, 148, 1132, 468
    draw.rounded_rectangle((cx1, cy1, cx2, cy2), radius=24, fill="#0F172A", outline="#38BDF8", width=2)
    draw_text(draw, (cx1 + 32, cy1 + 34), "예상 환급액", 26, "#93C5FD")
    draw_text(draw, (cx1 + 30, cy1 + 76), "163.2만원", 70, gold, bold=3)
    draw_text(draw, (cx1 + 32, cy1 + 190), "지방소득세 포함 추정", 24, muted)
    draw.line((cx1 + 32, cy1 + 232, cx2 - 32, cy1 + 232), fill="#1E3A5F", width=2)
    draw_text(draw, (cx1 + 32, cy1 + 250), "결정세액 245.2만원", 24, sub)
    draw_text(draw, (cx1 + 32, cy1 + 284), "과세표준 3,446만원", 24, sub)

    img.save("og-image.png", "PNG")
    print("og-image.png 생성 완료", img.size)


if __name__ == "__main__":
    make()
