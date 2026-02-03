#!/usr/bin/env python3
"""
한국 식품의약품안전처(MFDS) 의약품 식별정보 다운로드 스크립트

이 스크립트는 두 가지 방법을 지원합니다:
1. 공공데이터포털 API 사용 (권장)
2. 웹 스크레이핑

사용법:
    python scrape_medicine.py --api-key YOUR_API_KEY
    또는
    python scrape_medicine.py --scrape
"""

import os
import sys
import argparse
import requests
import time
import json
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import urlencode, quote
import xml.etree.ElementTree as ET

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False


class MedicineScraper:
    """의약품 정보 스크레이퍼"""

    # 공공데이터포털 API 엔드포인트
    API_BASE_URL = "http://apis.data.go.kr/1471000/MdcinGrnIdntfcInfoService01"

    def __init__(self, api_key: Optional[str] = None, output_dir: str = "medicine_data"):
        self.api_key = api_key
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # 이미지 저장 디렉토리
        self.images_dir = self.output_dir / "images"
        self.images_dir.mkdir(exist_ok=True)

        # 세션 설정
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def download_image(self, url: str, filename: str) -> bool:
        """이미지 다운로드"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            filepath = self.images_dir / filename
            with open(filepath, 'wb') as f:
                f.write(response.content)

            print(f"Downloaded: {filename}")
            return True
        except Exception as e:
            print(f"Failed to download {filename}: {e}")
            return False

    def fetch_medicine_list_api(self, page_no: int = 1, num_of_rows: int = 100) -> Optional[Dict]:
        """API를 통해 의약품 목록 조회"""
        if not self.api_key:
            print("Error: API key is required")
            return None

        endpoint = f"{self.API_BASE_URL}/getMdcinGrnIdntfcInfoList01"

        params = {
            'serviceKey': self.api_key,
            'pageNo': page_no,
            'numOfRows': num_of_rows,
            'type': 'xml'
        }

        try:
            response = self.session.get(endpoint, params=params, timeout=30)
            response.raise_for_status()

            # XML 파싱
            root = ET.fromstring(response.content)

            # 결과 파싱
            items = []
            for item in root.findall('.//item'):
                medicine = {}
                for child in item:
                    medicine[child.tag] = child.text
                items.append(medicine)

            # 전체 개수 확인
            total_count_elem = root.find('.//totalCount')
            total_count = int(total_count_elem.text) if total_count_elem is not None else 0

            return {
                'items': items,
                'total_count': total_count,
                'page_no': page_no,
                'num_of_rows': num_of_rows
            }

        except Exception as e:
            print(f"API request failed: {e}")
            return None

    def scrape_with_api(self):
        """API를 사용하여 전체 의약품 정보 수집"""
        print("Starting API-based data collection...")

        all_medicines = []
        page_no = 1
        num_of_rows = 100

        while True:
            print(f"\nFetching page {page_no}...")
            result = self.fetch_medicine_list_api(page_no, num_of_rows)

            if not result or not result['items']:
                break

            items = result['items']
            all_medicines.extend(items)

            print(f"Retrieved {len(items)} items (Total: {len(all_medicines)}/{result['total_count']})")

            # 이미지 다운로드
            for idx, medicine in enumerate(items, 1):
                item_name = medicine.get('ITEM_NAME', f'unknown_{page_no}_{idx}')
                item_seq = medicine.get('ITEM_SEQ', f'{page_no}_{idx}')

                # 이미지 URL들
                img_url = medicine.get('ITEM_IMAGE', '')

                if img_url:
                    # 파일명 생성 (안전한 파일명으로 변환)
                    safe_filename = f"{item_seq}_{self._sanitize_filename(item_name)}.jpg"
                    self.download_image(img_url, safe_filename)

                    # 작은 이미지도 있다면 다운로드
                    if medicine.get('DRUG_SHAPE'):
                        shape_url = medicine.get('DRUG_SHAPE')
                        shape_filename = f"{item_seq}_shape.jpg"
                        self.download_image(shape_url, shape_filename)

                time.sleep(0.1)  # API 부하 방지

            # 마지막 페이지 확인
            if len(all_medicines) >= result['total_count']:
                break

            page_no += 1
            time.sleep(0.5)  # 페이지 간 대기

        # JSON으로 저장
        output_file = self.output_dir / "medicines.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_medicines, f, ensure_ascii=False, indent=2)

        print(f"\n✓ Total {len(all_medicines)} medicines collected")
        print(f"✓ Data saved to: {output_file}")
        print(f"✓ Images saved to: {self.images_dir}")

        return all_medicines

    def scrape_with_selenium(self):
        """Selenium을 사용한 웹 스크레이핑"""
        if not SELENIUM_AVAILABLE:
            print("Error: Selenium is not installed. Install with: pip install selenium")
            return None

        print("Starting web scraping with Selenium...")

        # Chrome 옵션 설정
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

        try:
            driver = webdriver.Chrome(options=chrome_options)
            driver.get("https://data.mfds.go.kr/OPCAA01P01?srvcNm=MdcinGrnIdntfcInfoService&callBackFn=fnPopupCallback")

            # 페이지 로딩 대기
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            time.sleep(3)  # 추가 대기

            all_medicines = []

            # 여기에 실제 스크레이핑 로직 추가
            # 페이지 구조에 따라 셀렉터를 조정해야 합니다

            print("Note: Web scraping requires manual adjustment of selectors based on the actual page structure.")
            print("Please inspect the page at: https://data.mfds.go.kr/OPCAA01P01")

            driver.quit()
            return all_medicines

        except Exception as e:
            print(f"Selenium scraping failed: {e}")
            return None

    def scrape_with_requests(self):
        """requests 라이브러리만 사용한 스크레이핑 (간단한 경우)"""
        print("Attempting to scrape with requests...")

        url = "https://data.mfds.go.kr/OPCAA01P01"
        params = {
            'srvcNm': 'MdcinGrnIdntfcInfoService',
            'callBackFn': 'fnPopupCallback'
        }

        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()

            # 페이지 내용 확인
            print(f"Response status: {response.status_code}")
            print(f"Content length: {len(response.content)}")

            # HTML 파일로 저장 (분석용)
            debug_file = self.output_dir / "page_source.html"
            with open(debug_file, 'w', encoding='utf-8') as f:
                f.write(response.text)
            print(f"Page source saved to: {debug_file}")

            print("\nNote: This page likely requires JavaScript or has access restrictions.")
            print("Please use the API method with a valid API key from https://www.data.go.kr/")

        except Exception as e:
            print(f"Request failed: {e}")

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        """파일명에 사용할 수 없는 문자 제거"""
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        return filename[:100]  # 파일명 길이 제한


def main():
    parser = argparse.ArgumentParser(description='MFDS 의약품 정보 다운로드')
    parser.add_argument('--api-key', type=str, help='공공데이터포털 API 인증키')
    parser.add_argument('--scrape', action='store_true', help='웹 스크레이핑 모드 (Selenium 필요)')
    parser.add_argument('--simple', action='store_true', help='간단한 requests 스크레이핑 시도')
    parser.add_argument('--output-dir', type=str, default='medicine_data', help='출력 디렉토리')

    args = parser.parse_args()

    scraper = MedicineScraper(api_key=args.api_key, output_dir=args.output_dir)

    if args.api_key:
        # API 사용 (권장)
        scraper.scrape_with_api()
    elif args.scrape:
        # Selenium 스크레이핑
        scraper.scrape_with_selenium()
    elif args.simple:
        # 간단한 requests 스크레이핑
        scraper.scrape_with_requests()
    else:
        print("Error: Please provide --api-key or use --scrape or --simple mode")
        print("\nRecommended: Get API key from https://www.data.go.kr/")
        print("  1. Visit https://www.data.go.kr/")
        print("  2. Search for '의약품 식별정보'")
        print("  3. Register and get API key")
        print("  4. Run: python scrape_medicine.py --api-key YOUR_KEY")
        sys.exit(1)


if __name__ == "__main__":
    main()
