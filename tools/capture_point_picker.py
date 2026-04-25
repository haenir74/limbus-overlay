"""1280x720 고정 해상도에서 게임 창 기준 슬롯 좌표와 슬롯 내부 UI 마스크 좌표를 regions.json에 저장"""
import ctypes
import json
import time
from pathlib import Path

import pygetwindow as gw

VK_LBUTTON = 0x01
VK_ESCAPE = 0x1B

user32 = ctypes.windll.user32

TARGET_TITLE = "LimbusCompany"
REGIONS_FILE = Path(__file__).resolve().parent.parent / "regions.json"


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def _enable_dpi_awareness() -> None:
    """고DPI 디스플레이에서 GetCursorPos가 물리 픽셀 좌표를 반환하도록 설정해 mss 캡처 좌표계와 정합"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        try:
            user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


def get_cursor_pos() -> tuple:
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def wait_click() -> tuple:
    """좌클릭이 한 번 발생할 때까지 대기 후 좌표 반환. ESC로 취소"""
    # 함수 진입 시점에 이미 눌려있는 클릭(직전 호출의 잔류)은 무시
    while user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000:
        time.sleep(0.01)
    while True:
        if user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000:
            raise KeyboardInterrupt
        if user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000:
            pos = get_cursor_pos()
            # 디바운스: 같은 클릭이 다음 호출에서 재검출되지 않도록 떼질 때까지 대기
            while user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000:
                time.sleep(0.01)
            return pos
        time.sleep(0.01)


def find_target_window():
    wins = gw.getWindowsWithTitle(TARGET_TITLE)
    return wins[0] if wins else None


def capture_rect_window_rel(window) -> dict:
    """두 클릭으로 사각형 영역을 받아 게임 창 좌상단 기준 상대 좌표로 반환"""
    print("  [1/2] 좌상단을 클릭하세요...")
    p1 = wait_click()
    print(f"        P1: {p1}")
    print("  [2/2] 우하단을 클릭하세요...")
    p2 = wait_click()
    print(f"        P2: {p2}")
    abs_left = min(p1[0], p2[0])
    abs_top = min(p1[1], p2[1])
    width = abs(p2[0] - p1[0])
    height = abs(p2[1] - p1[1])
    return {
        "left": abs_left - window.left,
        "top": abs_top - window.top,
        "width": width,
        "height": height,
    }


def find_containing_slot(slots: list, rect: dict):
    """rect의 좌상단이 포함되는 슬롯의 인덱스 반환. 없으면 None"""
    cx, cy = rect["left"], rect["top"]
    for i, s in enumerate(slots):
        if s["left"] <= cx < s["left"] + s["width"] and s["top"] <= cy < s["top"] + s["height"]:
            return i
    return None


def load_regions() -> dict:
    if REGIONS_FILE.exists():
        try:
            data = json.loads(REGIONS_FILE.read_text(encoding="utf-8"))
            data.setdefault("slots", [])
            data.setdefault("ui_mask", None)
            return data
        except (json.JSONDecodeError, OSError):
            pass
    return {"slots": [], "ui_mask": None}


def save_regions(data: dict) -> None:
    REGIONS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] 저장 완료: {REGIONS_FILE}")


def show_regions(data: dict) -> None:
    print("\n--- 현재 설정 (게임 창 기준) ---")
    if not data["slots"]:
        print("슬롯: (없음)")
    else:
        print(f"슬롯 {len(data['slots'])}개:")
        for i, s in enumerate(data["slots"], 1):
            print(f"  {i}) left={s['left']}, top={s['top']}, width={s['width']}, height={s['height']}")
    if data["ui_mask"] is None:
        print("UI 마스크: (없음)")
    else:
        m = data["ui_mask"]
        print(f"UI 마스크 (슬롯 상대): left={m['left']}, top={m['top']}, width={m['width']}, height={m['height']}")
    print()


def add_slot(window, data: dict) -> None:
    print("\n[슬롯 추가] 테마팩 슬롯 한 개의 좌상단/우하단을 차례로 클릭")
    rect = capture_rect_window_rel(window)
    if rect["width"] <= 0 or rect["height"] <= 0:
        print("[Error] 너비/높이가 0입니다.")
        return
    data["slots"].append(rect)
    print(f"  → 슬롯 {len(data['slots'])} 추가: {rect}")


def set_ui_mask(window, data: dict) -> None:
    if not data["slots"]:
        print("\n[Warn] 먼저 슬롯을 1개 이상 추가해야 합니다.")
        return
    print("\n[UI 마스크 설정] 임의 슬롯 내부 아이콘 UI의 좌상단/우하단을 차례로 클릭")
    rect = capture_rect_window_rel(window)
    if rect["width"] <= 0 or rect["height"] <= 0:
        print("[Error] 너비/높이가 0입니다.")
        return
    idx = find_containing_slot(data["slots"], rect)
    if idx is None:
        print("[Error] 클릭 지점이 어떤 슬롯 안에도 들어있지 않습니다. 다시 시도하세요.")
        return
    slot = data["slots"][idx]
    # 슬롯 상대 좌표로 변환해 모든 슬롯에 동일 마스크 적용 가능
    data["ui_mask"] = {
        "left": rect["left"] - slot["left"],
        "top": rect["top"] - slot["top"],
        "width": rect["width"],
        "height": rect["height"],
    }
    print(f"  → 슬롯 {idx + 1} 기준 마스크 등록: {data['ui_mask']}")


def main() -> None:
    _enable_dpi_awareness()
    window = find_target_window()
    if window is None:
        print(f"[Error] '{TARGET_TITLE}' 창을 찾을 수 없습니다. 게임을 실행한 뒤 다시 시도하세요.")
        return
    print(f"== 좌표 저장 ==  대상 창: {TARGET_TITLE} @ {window.left},{window.top} {window.width}x{window.height}")
    print("(클릭 도중 ESC를 누르면 해당 작업 취소)\n")

    data = load_regions()
    show_regions(data)

    while True:
        print("1) 슬롯 추가")
        print("2) UI 마스크 설정")
        print("3) 슬롯 전체 삭제")
        print("4) 현재 설정 보기")
        print("5) 저장 후 종료")
        print("6) 저장하지 않고 종료")
        choice = input("선택: ").strip()
        try:
            if choice == "1":
                add_slot(window, data)
            elif choice == "2":
                set_ui_mask(window, data)
            elif choice == "3":
                data["slots"].clear()
                data["ui_mask"] = None
                print("  → 슬롯·마스크 초기화")
            elif choice == "4":
                show_regions(data)
            elif choice == "5":
                save_regions(data)
                return
            elif choice == "6":
                print("저장하지 않고 종료합니다.")
                return
            else:
                print("알 수 없는 선택입니다.")
        except KeyboardInterrupt:
            print("\n  → 작업 취소됨")


if __name__ == "__main__":
    main()
