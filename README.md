# yt-dlp 서버 (소스 수집 도우미 백엔드)

YouTube/TikTok/등 영상을 다운로드하는 FastAPI 프록시 서버입니다.

## 🚀 Railway 배포 (5분)

### 1단계: GitHub 저장소 준비

```bash
# 이 폴더를 새 GitHub 저장소로 푸시
cd c:/antigravity_yeop/yt-dlp-server
git init
git add .
git commit -m "Initial yt-dlp server"
git remote add origin https://github.com/YOUR_USERNAME/yt-dlp-server.git
git push -u origin main
```

### 2단계: Railway 가입 & 배포

1. [railway.app](https://railway.app) 접속 → **Login with GitHub**
2. **New Project** → **Deploy from GitHub repo**
3. 방금 만든 `yt-dlp-server` 저장소 선택
4. Railway 가 자동으로 Dockerfile 감지 → 빌드 시작 (3~5분)

### 3단계: 환경변수 설정

Railway 대시보드 → **Variables** 탭:

```
API_KEY = sk_yt_본인만아는_긴문자열_12345
```

→ 저장하면 자동 재배포

### 4단계: 도메인 받기

**Settings** 탭 → **Networking** → **Generate Domain**

예: `https://yt-dlp-server-production.up.railway.app`

### 5단계: 테스트

브라우저에서 접속:
```
https://your-domain.up.railway.app/
```

응답:
```json
{
  "status": "ok",
  "yt_dlp_version": "2024.10.1",
  "api_key_set": true
}
```

## 📡 API 엔드포인트

### `GET /info?url=...&key=API_KEY`

영상 메타데이터 조회 (다운로드 없이).

```bash
curl "https://your-domain.up.railway.app/info?url=https://youtube.com/shorts/xxx&key=sk_yt_..."
```

응답:
```json
{
  "id": "xxx",
  "title": "영상 제목",
  "duration": 60,
  "uploader": "채널명",
  "width": 1080,
  "height": 1920,
  "formats": [...]
}
```

### `GET /download?url=...&key=API_KEY&format=...`

영상 MP4 다운로드 (스트림).

```bash
curl -o video.mp4 "https://your-domain.up.railway.app/download?url=https://youtube.com/shorts/xxx&key=sk_yt_..."
```

기본 format: `bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4]/best`
(1080p 이하 MP4 + M4A 오디오 → MP4 병합)

## 💰 비용

| 사용량 | 예상 비용 |
|-------|----------|
| 하루 100개 영상 다운 | $0 (무료 크레딧 $5 안) |
| 하루 1000개 영상 다운 | $2-5 |

## 🔒 보안

- `API_KEY` 환경변수 **필수 설정** (안 하면 누구나 사용 가능)
- CORS `allow_origins=["*"]` → 운영 시 특정 확장 ID 로 제한 권장:
  ```python
  allow_origins=["chrome-extension://확장ID"]
  ```

## 🔧 로컬 테스트

```bash
cd yt-dlp-server
pip install -r requirements.txt
export API_KEY="test_key"
uvicorn app:app --host 0.0.0.0 --port 8000

# 다른 터미널:
curl "http://localhost:8000/info?url=https://youtu.be/dQw4w9WgXcQ&key=test_key"
```

## 📝 yt-dlp 업데이트

YouTube 가 내부 변경 시 yt-dlp 도 업데이트 필요:

```bash
# requirements.txt 에 버전 올림
yt-dlp>=2024.11.1

# git push 하면 Railway 자동 재배포
git add requirements.txt
git commit -m "Update yt-dlp"
git push
```

Railway 가 새 빌드 생성 → 다운타임 없이 교체.

## ⚠️ 문제 해결

### 빌드 실패 ("ffmpeg not found")
Dockerfile 이 `apt-get install ffmpeg` 하도록 되어있는지 확인.

### 다운로드 실패 ("Sign in to confirm")
YouTube 가 일부 영상에 봇 검증 요구. 이 경우:
- `--cookies-from-browser` 옵션 (로컬에선 가능, 서버에선 어려움)
- 또는 영상 포맷 스펙 조정: `format=best`
