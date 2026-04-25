import tkinter as tk
from typing import Iterable, Tuple

class OverlayWindow:
    """매칭 위치에 파일명 라벨을 띄우는 클릭-스루 오버레이"""

    # Tk transparentcolor 트릭에 사용할 매직 컬러. 화면에 거의 등장하지 않는 마젠타 사용
    TRANSPARENT_KEY = '#ff00ff'

    def __init__(
        self,
        width: int = 100,
        height: int = 100,
        text_color: str = '#ffff00',
        outline_color: str = '#000000',
        font: tuple = ('Consolas', 10, 'bold'),
    ):
        self.width = width
        self.height = height
        self.text_color = text_color
        self.outline_color = outline_color
        self.font = font

        self.root = tk.Tk()
        # 타이틀바/테두리 제거 후 항상 최상단 유지
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        # 매직 컬러를 투명 키로 지정해 내부를 클릭-스루 투명 처리 (Windows 한정 동작)
        self.root.attributes('-transparentcolor', self.TRANSPARENT_KEY)
        self.root.configure(bg=self.TRANSPARENT_KEY)
        self.root.geometry(f"{width}x{height}+0+0")

        self.canvas = tk.Canvas(
            self.root, width=width, height=height,
            bg=self.TRANSPARENT_KEY, highlightthickness=0, bd=0,
        )
        self.canvas.pack(fill='both', expand=True)
        self._visible = True

    def set_region(self, left: int, top: int, width: int, height: int) -> None:
        """절대 좌표 영역으로 오버레이 이동·리사이즈"""
        if (width, height) != (self.width, self.height):
            self.width = width
            self.height = height
            self.canvas.config(width=width, height=height)
        self._set_visible(True)
        self.root.geometry(f"{width}x{height}+{left}+{top}")

    def set_labels(
        self,
        labels: Iterable[Tuple[int, int, str]],
        borders: Iterable[Tuple[int, int, int, int, str]] = (),
    ) -> None:
        """라벨과 테두리를 캔버스에 다시 그린다. 좌표는 오버레이 좌상단 기준 로컬 좌표.
        borders 항목 형식: (x, y, w, h, color). 내부는 채우지 않아 클릭-스루 유지"""
        self.canvas.delete('all')
        for x, y, w, h, color in borders:
            self.canvas.create_rectangle(x, y, x + w, y + h, outline=color, width=2)
        for x, y, text in labels:
            # 가독성을 위해 검은 외곽선(4방향 1px 오프셋) 위에 노란 텍스트
            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                self.canvas.create_text(
                    x + dx, y + dy, anchor='nw', text=text,
                    fill=self.outline_color, font=self.font,
                )
            self.canvas.create_text(
                x, y, anchor='nw', text=text,
                fill=self.text_color, font=self.font,
            )

    def hide(self) -> None:
        self._set_visible(False)

    def tick(self) -> None:
        """외부 루프에서 매 사이클 호출하여 Tk 이벤트 1회 처리"""
        try:
            self.root.update()
        except tk.TclError:
            pass

    def close(self) -> None:
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def _set_visible(self, visible: bool) -> None:
        if visible == self._visible:
            return
        if visible:
            self.root.deiconify()
        else:
            self.root.withdraw()
        self._visible = visible
