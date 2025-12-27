# 농지 방제 필지 검증 자동화 도구 (Farmland Checker)

본 프로젝트는 드론 방제 작업 내역이 담긴 엑셀 파일을 기반으로, 해당 주소가 실제 경작 가능한 농지인지 자동으로 검증하는 도구입니다. 
수천 건의 주소 데이터를 **V-World API**와 **팜맵(FarmMap) API**를 활용하여 PNU(고유식별코드)로 변환하고, 상세 농경지 현황(논, 밭, 과수원 여부 등)을 조회하여 엑셀에 자동으로 기입합니다.

## 🚀 주요 기능
1. **주소 기반 PNU 추출 (Step 1)**: V-World API를 사용하여 지번 주소를 19자리 PNU 코드로 변환합니다.
2. **농경지 상태 조회 (Step 2)**: 팜맵 API를 사용하여 해당 필지의 농경지/비경지 여부, 재배 품목(논, 밭, 과수 등), 면적 비율 등을 조회합니다.
3. **자동 엑셀 리포팅**: 조회된 데이터를 엑셀의 D열부터 보기 좋은 2단 헤더(Multi-header) 형식으로 자동 기입합니다.
   - 10개 단위 배치(Batch) 처리로 API 호출 최적화
   - 대량 데이터 처리를 위한 비동기(Async) 로직 적용

## 🛠️ 개발 환경 설정 (Developer)

이 프로젝트를 수정하거나 실행하려는 개발자를 위한 가이드입니다.

### 1. Python 설치
Python 3.8 이상 버전을 설치해주세요. [Python 공식 홈페이지](https://www.python.org/)

### 2. 가상환경(venv) 구성
```bash
# 프로젝트 폴더로 이동
cd farmland-checker

# 가상환경 생성
python -m venv venv

# 가상환경 활성화 (Windows)
.\venv\Scripts\activate

# 필수 라이브러리 설치
pip install -r requirements.txt
```

### 3. API 키 설정 (선택 사항)
`api_keys.json` 파일을 생성하여 키를 관리할 수 있습니다. (앱 실행 시 자동 생성됨)
```json
{
    "vworld": "YOUR_KEY",
    "farmmap": "YOUR_KEY"
}
```
또는 실행 시 CLI 인자로 전달할 수 있습니다.

---

## 🏃‍♂️ 스크립트 실행 방법

### 기본 실행 (CLI)
`api_keys.json`이 있으면 자동으로 키를 로드합니다. 없으면 인자로 전달해야 합니다.
```bash
python farmland_checker_v3.py "2025년 남양읍 방제필지.xlsx"
# 또는
python farmland_checker_v3.py "파일.xlsx" --vworld-key "KEY" --farmmap-key "KEY" --domain "The Authorized Domain registered for your Farmap API key."
```

### Step 2만 실행 (PNU 정보가 이미 있을 때)
```bash
python farmland_checker_v2.py "파일명.xlsx" --skip-step1
```

---

## 📦 배포판 빌드 방법 (EXE 생성)

비개발자 사용자를 위해 파이썬 없이 실행 가능한 `.exe` 파일을 만드는 방법입니다.

### 1. PyInstaller 설치
```bash
pip install pyinstaller
```

### 2. EXE 빌드 명령어
`farmland_checker_app.py`는 GUI 파일 선택 기능을 포함한 배포용 래퍼(Wrapper) 스크립트입니다.
```bash
pyinstaller --onefile --name FarmlandChecker farmland_checker_app.py
```
*   `--onefile`: 모든 의존성을 하나의 exe 파일로 압축합니다.
*   `--name`: 실행 파일의 이름을 지정합니다.

### 3. 결과물 확인
빌드가 완료되면 `dist/` 폴더 안에 `FarmlandChecker.exe` 파일이 생성됩니다. 이 파일만 배포하면 됩니다.

---

## 🎁 배포판 (EXE API) 사용 가이드 (사용자용)

1. **실행**: `FarmlandChecker.exe`를 실행합니다.
2. **API 키 입력 (최초 1회)**: `api_keys.json` 파일이 없으면 팝업창이 뜹니다. 발급받은 키를 입력합니다. (입력 후 자동 저장됨)
3. **파일 선택**: 검증할 엑셀 파일을 선택합니다.
4. **결과 확인**: 작업이 완료되면 결과 파일이 생성됩니다.
5. **반복 작업**: "다른 파일을 계속 변환하시겠습니까?" 질문에 답하여 연속 작업을 수행할 수 있습니다.

---

## 📂 프로젝트 구조

*   `farmland_checker_v2.py`: **[핵심 로직]** PNU 추출 및 팜맵 조회를 수행하는 메인 모듈.
*   `farmland_checker_app.py`: **[배포용]** 파일 선택 GUI를 제공하고 `v2` 로직을 호출하는 실행 스크립트.
*   `inspect_headers.py`: 엑셀 헤더 확인용 유틸리티.
*   `requirements.txt`: 의존성 패키지 목록.
*   `legacy/`: 개발 과정의 테스트 코드 및 구버전 파일 백업.

---

## ⚠️ 라이선스 및 주의사항

*   본 도구는 V-World 및 팜맵 오픈 API를 사용합니다. 각 API의 이용 약관 및 일일 트래픽 제한을 준수해야 합니다.
*   생성된 엑셀 파일의 데이터 정합성은 API 제공 데이터에 의존합니다.

---

## 🤖 개발 히스토리 (AI 협업 과정)

본 프로젝트는 사용자의 요구사항을 AI(Google DeepMind Agent)가 단계별로 구현하며 발전시킨 결과물입니다. 주요 개발 과정과 핵심 프롬프트를 기록합니다.

### 1 Phase: 기획 및 데이터 분석
**User Request (Initial Prompt):**
> "디렉토리 내 [2025년 남양읍 방제필지.xlsx] 파일 안에는 주소와 면적 정보가 있다. 드론 방제 업체가 작업한 내역인데, 실제 경작 불가능한 농지(저수지 등)가 포함되어 있어 검증이 필요하다.
> V-World API로 주소를 PNU로 변환하고, 팜맵 API로 농작지 상태(지목, 경작면적 등)를 조회하여 엑셀 D열부터 자동으로 채우는 프로그램을 만들고 싶다. 시트당 수천 행의 데이터가 존재한다."

**Solution:**
- Python `pandas`와 `openpyxl`을 이용한 엑셀 입출력 구조 설계.
- V-World(주소 -> PNU) 및 팜맵(PNU -> 농지정보) API 활용 전략 수립.

### 2 Phase: 성능 최적화 (비동기 처리)
**Issue:**
> "동기(Synchronous) 방식으로 처리하니 5000건 처리에 2시간 이상 소요됨."

**User Request:**
> "속도를 높이고 싶다. 비동기 처리도 괜찮다."

**Solution:**
- `aiohttp`와 `asyncio`를 도입하여 비동기(Async) 처리로 전환.
- 동시 요청(Concurrency) 제어를 통해 API 서버 부하를 관리하며 처리 속도를 **몇 분 단위**로 단축.

### 3 Phase: 데이터 정합성 및 오류 수정
**Issue:**
> "Step 2(팜맵 조회) 결과가 비어있거나(0건), 엑셀 행 개수가 2배로 늘어나는 문제 발생."

**User Request:**
> "소량 데이터로 테스트해보고 싶다. 그리고 결과 파일에 중복 행이 생기는 이유를 찾아달라."

**Solution:**
- **PNU 정밀도 문제 해결**: 엑셀의 긴 숫자(19자리 PNU)가 `float`로 변환되면서 뒷자리가 손실되는 문제를 발견하여, `str` 타입 강제 읽기로 수정.
- **중복 행 제거**: API 응답이 1:N으로 올 때 발생하는 Cartesian Product 문제를 해결하기 위해 `drop_duplicates(keep='first')` 로직 추가.
- **배치 사이즈 조절**: 안정성을 위해 API 요청 묶음(Batch Size)을 50개 -> 10개로 조정.

### 4 Phase: 결과물 고도화
**User Request:**
> "엑셀 헤더를 2단(상위/하위)으로 구성하여 보기 좋게 만들어달라. 그리고 비개발자도 쓸 수 있게 exe 파일로 배포하고 싶다."

**Solution:**
- **Multi-Index Header**: `pandas`의 멀티 인덱스 기능을 활용하여 `지적 정보(지목, 면적)`, `농경지(수, 면적, 비율)` 등으로 계층화된 헤더 구현.
- **배포판(EXE) 제작**: `PyInstaller`를 사용하여 파이썬 설치 없이 실행 가능한 `FarmlandChecker.exe` 빌드.
- **GUI 파일 선택**: 콘솔 입력 대신 윈도우 파일 열기 창을 띄우는 `farmland_checker_app.py` 래퍼 스크립트 추가.

### 5 Phase: 배포판 고도화 (사용자 편의성)
**User Request:**
> "다른 사람들에게 공유하고 싶다. 사용자가 직접 자신의 API 키를 입력해서 쓰고, 연속으로 여러 파일을 작업할 수 있게 해달라."

**Solution:**
- **External Key Injection**: 소스코드 내 하드코딩 된 키를 제거하고, `api_keys.json` 파일 또는 CLI 인자로 키를 주입받도록 구조 변경 (`v3.py`).
- **Key Management System**: 앱 실행 시 키 설정 파일이 없으면 팝업창(`tkinter`)으로 입력받아 저장하는 로직 구현 (`app.py`).
- **Workflow Loop**: 작업 완료 후 프로그램을 종료하지 않고, 사용자가 원하면 즉시 다음 파일을 선택할 수 있는 `While` 루프 구조 적용.
- **Documentation Update**: 변경된 사용법과 배포 가이드를 README에 최신화.