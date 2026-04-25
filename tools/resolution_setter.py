import win32gui
import win32con

def set_game_resolution(window_title, width, height):
    # 1. 윈도우 핸들 찾기
    hwnd = win32gui.FindWindow(None, window_title)
    
    if hwnd:
        # 2. 창 크기 및 위치 변경
        # SWP_NOMOVE: 현재 위치 유지
        # SWP_NOZORDER: 레이어 순서 유지
        win32gui.SetWindowPos(hwnd, win32con.HWND_TOP, 0, 0, width, height, 
                             win32con.SWP_NOMOVE | win32con.SWP_NOZORDER)
        print(f"해상도가 {width}x{height}로 변경되었습니다.")
    else:
        print("게임을 찾을 수 없습니다.")

# 림버스 컴퍼니 창 제목 기준 (실제 타이틀 확인 필요)
set_game_resolution("LimbusCompany", 1280, 720)