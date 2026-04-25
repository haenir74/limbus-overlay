import cv2
import numpy as np
import mss
from typing import Dict, Any, Tuple


class ScreenAnalyzer:
    """화면 캡처 및 단일 슬롯에 대한 템플릿 유사도 산출 모듈"""

    def __init__(self):
        self.sct = mss.mss()

    def capture_full_window(self, window: Any) -> np.ndarray:
        """윈도우의 전체 Bounding Box를 캡처하여 Grayscale 배열로 반환"""
        monitor = {
            "left": window.left,
            "top": window.top,
            "width": window.width,
            "height": window.height,
        }
        return self._grab_gray(monitor)

    def capture_region(self, monitor: Dict[str, int]) -> np.ndarray:
        """절대 좌표로 지정된 화면 영역(ROI)을 캡처하여 Grayscale 배열로 반환"""
        return self._grab_gray(monitor)

    def _grab_gray(self, monitor: Dict[str, int]) -> np.ndarray:
        # OS API 기반 고속 캡처 후 연산 최적화를 위해 흑백 변환
        sct_img = self.sct.grab(monitor)
        img_np = np.array(sct_img)
        return cv2.cvtColor(img_np, cv2.COLOR_BGRA2GRAY)

    def best_template_for_slot(
        self,
        slot_img: np.ndarray,
        templates: Dict[str, dict],
    ) -> Tuple[str, float]:
        """슬롯 ROI를 템플릿 해상도로 리사이즈한 뒤 모든 템플릿과 비교해 (이름, 점수) 반환."""
        if not templates:
            return "", 0.0
        sample = next(iter(templates.values()))['img']
        th, tw = sample.shape[:2]
        resized = cv2.resize(slot_img, (tw, th), interpolation=cv2.INTER_AREA)

        # 약간의 오차를 허용하기 위해 대상 이미지(슬롯)에 패딩 추가
        search_margin = 5
        padded = cv2.copyMakeBorder(
            resized, search_margin, search_margin, search_margin, search_margin, cv2.BORDER_REPLICATE
        )

        # 안티앨리어싱 및 서브픽셀 렌더링 차이를 무시하기 위해 가우시안 블러 적용
        blurred_padded = cv2.GaussianBlur(padded, (5, 5), 0)

        best_name, best_score = "", -1.0
        for name, tpl_dict in templates.items():
            tpl = tpl_dict['img']
            # 템플릿에도 동일한 블러 적용
            blurred_tpl = cv2.GaussianBlur(tpl, (5, 5), 0)

            # 마우스 오버 시 발생하는 노란색 하이라이트(조명/밝기 변화)를 무시하기 위해
            # 평균을 빼고 계산하는 TM_CCOEFF_NORMED 사용
            res = cv2.matchTemplate(blurred_padded, blurred_tpl, cv2.TM_CCOEFF_NORMED)
            
            _, max_val, _, _ = cv2.minMaxLoc(res)
            score = float(max_val)
            if score > best_score:
                best_score = score
                best_name = name
        return best_name, best_score
