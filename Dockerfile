# Python 3.12 + ffmpeg (yt-dlp 비디오/오디오 병합용)
FROM python:3.12-slim

# ffmpeg 설치
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# Python 이 os.getenv("PORT") 로 직접 포트 읽어 실행
# → Railway 의 $PORT 자동 주입 대응 (shell expansion 이슈 회피)
CMD ["python", "app.py"]
