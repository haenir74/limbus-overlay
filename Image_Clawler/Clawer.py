from selenium import webdriver
from selenium.webdriver.common.by import By
import requests
import os

def crawl_limbus_assets():
    # 1. 브라우저 초기화 (Headless 비활성화)
    driver = webdriver.Chrome()
    base_url = "https://limbusgiftplanner.pages.dev/"
    
    try:
        # 웹페이지 연결
        driver.get(base_url)
        
        # 2. Main Thread 블로킹 (사용자 조작 대기)
        print("========================================================")
        print("브라우저가 실행되었습니다.")
        print("필요한 탭(예: 테마팩)으로 이동한 후, 이미지가 모두 로드되도록 스크롤하십시오.")
        input("조작이 완료되면 터미널에서 [Enter] 키를 누르세요...")
        print("========================================================")
        print("DOM 탐색을 시작합니다...")
        
        # 3. 탐색 스코프 제한 (특정 ID 컨테이너)
        try:
            target_container = driver.find_element(By.ID, "packs-list")
        except Exception as e:
            print("[오류] 현재 렌더링된 페이지에서 id='packs-list' 엘리먼트를 찾을 수 없습니다.")
            print("올바른 탭에 위치해 있는지 확인하십시오.")
            return

        # 해당 컨테이너 내부의 img 태그만 탐색
        img_elements = target_container.find_elements(By.TAG_NAME, "img")
        img_urls = []
        
        # 필터링할 타겟 키워드 (필요에 따라 수정 가능)
        target_keywords = ["테마팩", "기프트", "인격", "에고"]
        
        for img in img_elements:
            src = img.get_attribute("src")
            if src:
                # 상대 경로를 절대 경로로 변환
                if not src.startswith("http"):
                    src = base_url.rstrip("/") + "/" + src.lstrip("/")
                
                # 퍼센트 인코딩된 문자열(한글) 디코딩
                decoded_src = requests.utils.unquote(src)
                
                # 키워드 매칭 검사
                if any(keyword in decoded_src for keyword in target_keywords):
                    img_urls.append(src)
                    
        # 중복 URL 제거
        img_urls = list(set(img_urls))
        print(f"조건에 일치하는 이미지 [{len(img_urls)}] 개를 발견했습니다.")
        
        if len(img_urls) == 0:
            print("다운로드할 이미지가 없습니다. 프로세스를 종료합니다.")
            return

        # 4. 파일 시스템 I/O 및 이미지 다운로드
        save_dir = "limbus_images"
        os.makedirs(save_dir, exist_ok=True)
        
        for url in img_urls:
            try:
                # 디코딩된 URL에서 최종 파일명 추출
                filename = requests.utils.unquote(url.split("/")[-1])
                response = requests.get(url, timeout=10)
                
                if response.status_code == 200:
                    filepath = os.path.join(save_dir, filename)
                    with open(filepath, "wb") as f:
                        f.write(response.content)
                    print(f"다운로드 완료: {filename}")
                else:
                    print(f"HTTP Error {response.status_code}: {url}")
            except Exception as e:
                print(f"다운로드 예외 발생: {url} - {e}")
                
    finally:
        # 5. 메모리 누수 방지를 위한 리소스 해제
        driver.quit()
        print("크롤링 스크립트 실행이 종료되었습니다.")

if __name__ == "__main__":
    crawl_limbus_assets()