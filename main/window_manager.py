import pygetwindow as gw
from typing import Optional, Any

class WindowManager:
    """대상 프로세스의 윈도우 객체를 추적하고 상태를 관리하는 클래스"""
    def __init__(self, target_title: str):
        self.target_title = target_title

    def get_window(self) -> Optional[Any]:
        """지정된 타이틀을 가진 윈도우 객체 반환"""
        windows = gw.getWindowsWithTitle(self.target_title)
        return windows[0] if windows else None

    def is_capturable(self, window: Any) -> bool:
        """윈도우가 캡처 가능한 상태(최소화되지 않음)인지 검증"""
        if window is None:
            return False
        return not window.isMinimized