# 의약품 정보 수집 프로그램

한국 식품의약품안전처(MFDS)의 의약품 식별정보를 수집하는 Python 스크립트입니다.

## 기능

- 의약품 이름 및 정보 수집
- 의약품 이미지 자동 다운로드
- JSON 형식으로 데이터 저장
- 공공데이터포털 API 지원 (권장)
- 웹 스크레이핑 옵션

## 설치 방법

### 1. Python 설치
Python 3.7 이상이 필요합니다.

### 2. 필요한 라이브러리 설치

```bash
pip install -r requirements.txt
```

### 3. Chrome 드라이버 설치 (Selenium 사용 시)

웹 스크레이핑 모드를 사용하려면 Chrome 브라우저와 ChromeDriver가 필요합니다.

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install chromium-browser chromium-chromedriver
```

**macOS:**
```bash
brew install chromedriver
```

**Windows:**
[ChromeDriver 다운로드](https://chromedriver.chromium.org/)

## 사용 방법

### 방법 1: 공공데이터포털 API 사용 (권장)

가장 안정적이고 빠른 방법입니다.

#### API 키 발급 받기

1. [공공데이터포털](https://www.data.go.kr/) 회원가입
2. '의약품 개봉/낱알식별정보' 또는 '의약품 식별정보' 검색
3. 활용신청 후 API 인증키 발급
4. 승인까지 1-2시간 소요

#### 실행

```bash
python scrape_medicine.py --api-key YOUR_API_KEY
```

출력 디렉토리 지정:
```bash
python scrape_medicine.py --api-key YOUR_API_KEY --output-dir my_data
```

### 방법 2: 웹 스크레이핑 (Selenium)

API 키가 없을 때 사용할 수 있습니다. ChromeDriver가 필요합니다.

```bash
python scrape_medicine.py --scrape
```

### 방법 3: 간단한 페이지 확인

페이지 구조를 확인하고 싶을 때:

```bash
python scrape_medicine.py --simple
```

## 출력 결과

실행 후 다음 파일들이 생성됩니다:

```
medicine_data/
├── medicines.json          # 전체 의약품 정보 (JSON)
└── images/                 # 의약품 이미지들
    ├── 123456_약품명.jpg
    ├── 123457_약품명.jpg
    └── ...
```

### JSON 데이터 구조 예시

```json
[
  {
    "ITEM_SEQ": "123456",
    "ITEM_NAME": "타이레놀정",
    "ENTP_NAME": "한국얀센",
    "ITEM_IMAGE": "http://...",
    "PRINT_FRONT": "TYLENOL",
    "PRINT_BACK": "",
    "DRUG_SHAPE": "원형",
    "COLOR_CLASS1": "하양",
    "LINE_FRONT": "+",
    "LINE_BACK": "",
    "LENG_LONG": "8.5",
    "LENG_SHORT": "8.5",
    "THICK": "3.5",
    "CLASS_NAME": "해열진통소염제",
    ...
  }
]
```

## API 정보

### 공공데이터포털 API

- **서비스명**: 의약품개봉/낱알식별정보서비스
- **제공기관**: 식품의약품안전처
- **API 문서**: [공공데이터포털](https://www.data.go.kr/)에서 확인

### 주요 필드

- `ITEM_SEQ`: 품목일련번호
- `ITEM_NAME`: 의약품명
- `ENTP_NAME`: 제조/수입사
- `ITEM_IMAGE`: 의약품 이미지 URL
- `PRINT_FRONT`: 앞면 표시 문자
- `PRINT_BACK`: 뒷면 표시 문자
- `DRUG_SHAPE`: 모양 (원형, 타원형, 장방형 등)
- `COLOR_CLASS1`: 색상
- `LINE_FRONT/BACK`: 분할선
- `LENG_LONG/SHORT`: 크기
- `CLASS_NAME`: 분류명

## 문제 해결

### 403 Forbidden 에러

웹사이트에서 접근을 차단하는 경우입니다. API 방식을 사용하세요.

### API 키 오류

- API 키가 승인되었는지 확인
- API 키를 복사할 때 공백이 포함되지 않았는지 확인
- 일일 트래픽 제한을 초과하지 않았는지 확인

### ChromeDriver 오류

```bash
# ChromeDriver 버전 확인
chromedriver --version

# Chrome 버전 확인
google-chrome --version
# 또는
chromium-browser --version
```

버전이 호환되지 않으면 [ChromeDriver 다운로드](https://chromedriver.chromium.org/)에서 맞는 버전 설치

### 느린 다운로드 속도

API 요청 간 대기 시간을 조정하려면 `scrape_medicine.py`의 `time.sleep()` 값을 수정하세요.

## 주의사항

- 의약품 데이터는 공공데이터이지만, 과도한 요청은 자제해주세요
- API 일일 트래픽 제한이 있을 수 있습니다
- 이미지 저장을 위한 충분한 디스크 공간을 확보하세요
- 데이터는 참고용으로만 사용하고, 의학적 결정에는 전문가와 상담하세요

## 라이선스

이 프로젝트는 교육 및 연구 목적으로 자유롭게 사용할 수 있습니다.

## 참고 링크

- [식품의약품안전처](https://www.mfds.go.kr/)
- [공공데이터포털](https://www.data.go.kr/)
- [의약품안전나라](https://nedrug.mfds.go.kr/)
