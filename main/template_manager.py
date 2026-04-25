import os
import cv2
import numpy as np
from typing import Dict

class TemplateManager:
    """템플릿 이미지를 로컬에서 읽어 메모리에 캐싱하는 클래스"""
    def __init__(self, template_dir: str):
        self.template_dir = template_dir
        self.templates = self._load_templates()

    def _load_templates(self) -> Dict[str, dict]:
        """디렉토리 내의 이미지를 읽어 (Grayscale 이미지, Alpha 마스크) 형태로 로드"""
        templates = {}
        if not os.path.exists(self.template_dir):
            raise FileNotFoundError(f"Template directory not found: {self.template_dir}")

        # 하위 디렉토리(예: packs/)까지 재귀 탐색. 동명 파일 충돌 방지를 위해 상대 경로를 키로 사용
        for root, _, files in os.walk(self.template_dir):
            for filename in files:
                if not filename.lower().endswith(('.png', '.jpg', '.webp', '.bmp')):
                    continue
                path = os.path.join(root, filename)
                # cv2.imread는 Windows에서 한글 경로를 못 읽으므로 np.fromfile + imdecode로 우회
                try:
                    buf = np.fromfile(path, dtype=np.uint8)
                except OSError:
                    continue
                # Alpha 채널 추출을 위해 UNCHANGED로 읽음
                img_rgba = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
                if img_rgba is None:
                    continue
                
                if len(img_rgba.shape) == 3 and img_rgba.shape[2] == 4:
                    img_gray = cv2.cvtColor(img_rgba, cv2.COLOR_BGRA2GRAY)
                else:
                    img_gray = cv2.cvtColor(img_rgba, cv2.COLOR_BGR2GRAY) if len(img_rgba.shape) == 3 else img_rgba

                # 성능 최적화를 위해 타겟 이미지(템플릿)의 해상도를 220x400으로 고정
                img_gray = cv2.resize(img_gray, (220, 400), interpolation=cv2.INTER_AREA)

                key = os.path.relpath(path, self.template_dir).replace(os.sep, '/')
                templates[key] = {'img': img_gray}
        return templates