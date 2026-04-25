import json
import os
import time
import cv2
import numpy as np
from window_manager import WindowManager
from template_manager import TemplateManager
from screen_analyzer import ScreenAnalyzer
from overlay_window import OverlayWindow


def _label_text(name: str) -> str:
    """오버레이에 표시할 라벨용으로 경로/확장자 제거"""
    return os.path.splitext(os.path.basename(name))[0]


def _load_regions(path: str) -> dict:
    """regions.json을 적재. 없거나 손상 시 빈 구조 반환"""
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"slots": [], "ui_mask": None}
    data.setdefault("slots", [])
    data.setdefault("ui_mask", None)
    return data


def _build_region_borders(regions: dict) -> list:
    """모든 슬롯의 캡처 범위(녹색)와 슬롯별 UI 마스크 범위(빨강) 테두리 목록 생성"""
    borders = []
    mask = regions["ui_mask"]
    for slot in regions["slots"]:
        borders.append((slot["left"], slot["top"], slot["width"], slot["height"], '#00ff00'))
        if mask:
            borders.append((slot["left"] + mask["left"], slot["top"] + mask["top"], mask["width"], mask["height"], '#ff0000'))
    return borders


def _capture_slot_images(window, analyzer, slots):
    """슬롯별 ROI를 게임 창 절대 좌표로 캡처해 (slot, gray_img) 리스트로 반환"""
    out = []
    for slot in slots:
        monitor = {
            "left": window.left + slot["left"],
            "top": window.top + slot["top"],
            "width": slot["width"],
            "height": slot["height"],
        }
        out.append((slot, analyzer.capture_region(monitor)))
    return out


# 마스킹 관련 보조 함수 제거


def main():
    target_process_name = "LimbusCompany"
    template_directory = "./limbus_images"
    regions_file = "./regions.json"

    window_mgr = WindowManager(target_process_name)
    try:
        template_mgr = TemplateManager(template_directory)
    except FileNotFoundError as e:
        print(f"[Init Error] {e}")
        return

    regions = _load_regions(regions_file)
    region_borders = _build_region_borders(regions)

    masked_templates = template_mgr.templates
    print(f"[Init] 마스킹 기능 제거됨 - 템플릿/슬롯 원본 그대로 사용")

    analyzer = ScreenAnalyzer()
    overlay = OverlayWindow()
    print(f"[{target_process_name}] 슬롯 모니터링 시작. 템플릿: {len(template_mgr.templates)}개 | 슬롯: {len(regions['slots'])}개 | UI 마스크: {'있음' if regions['ui_mask'] else '없음'}")

    try:
        while True:
            window = window_mgr.get_window()

            if not window_mgr.is_capturable(window):
                print("[Wait] 프로세스 미확인 또는 최소화 상태.")
                overlay.hide()
                overlay.tick()
                time.sleep(1.0)
                continue

            overlay.set_region(window.left, window.top, window.width, window.height)

            if not regions["slots"]:
                print("[Wait] regions.json에 슬롯이 없음. tools/capture_point_picker로 등록하세요.")
                overlay.set_labels((), borders=region_borders)
                overlay.tick()
                time.sleep(1.0)
                continue

            slot_images = _capture_slot_images(window, analyzer, regions["slots"])

            labels = []
            print("[Match] 슬롯별 최고 유사도 템플릿:")
            for slot, slot_img in slot_images:
                name, score = analyzer.best_template_for_slot(slot_img, masked_templates)
                labels.append((slot["left"], slot["top"], _label_text(name)))
                print(f"  ({slot['left']},{slot['top']}) → {name} | 신뢰도: {score:.2f}")

            overlay.set_labels(labels, borders=region_borders)
            overlay.tick()
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\n모니터링 프로세스를 종료합니다.")
    finally:
        overlay.close()


if __name__ == "__main__":
    main()
