# ai_math

ChatGPT 기반 로컬 GUI 자동화 브리지 (`ai_run.exe` 수학 교육 프로그램 연동)

## 주요 기능 및 작동 방식
1. 실행 중인 `ai_run.exe` 화면에서 수학 문제 영역을 인식합니다.
2. 추출한 문제 데이터를 ChatGPT API로 전송해 풀이와 정답을 받아옵니다.
3. GUI 자동화를 통해 프로그램 화면에 정답을 입력하고 다음 문제로 넘어갑니다.

## 사전 준비물
- **Python**: 3.x 이상
- **연동 프로그램**: `ai_run.exe` 설치 필요
- **OpenAI API Key**: ChatGPT 연동을 위한 유효한 API 키

## 설치 및 실행 방법
1. 저장소 클론 및 폴더 이동
   ```bash
   git clone [https://github.com/hy0694/ai_math.git](https://github.com/hy0694/ai_math.git)
   cd ai_math
   ```
2. 필수 라이브러리 설치
   ```bash
   pip install openai pyautogui
   ```
3. API 키 설정 후 브리지 실행
   ```bash
   python bridge.py
   ```

## 주의사항
- 자동화 실행 중 마우스나 키보드를 직접 조작하면 오작동할 수 있습니다.
- `ai_run.exe` 창이 다른 창에 가려지지 않도록 배치한 상태에서 실행하세요.
