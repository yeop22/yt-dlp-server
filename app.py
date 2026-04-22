"""
yt-dlp 서버 (FastAPI + yt-dlp)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- GET  /download?url=YOUTUBE_URL&key=API_KEY
    → MP4 파일 StreamingResponse
- GET  /info?url=YOUTUBE_URL&key=API_KEY
    → 영상 메타데이터 JSON (제목, 길이, 해상도 옵션)
- GET  /           → 헬스체크
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

배포: Railway.app (무료 크레딧 $5/월)
  1. GitHub 에 이 폴더 푸시
  2. Railway → New Project → Deploy from GitHub repo
  3. 환경변수 API_KEY 설정 (임의의 문자열, 예: sk_yt_xxx)
  4. 자동 배포 → 도메인 받기
"""
import os
import tempfile
import asyncio
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import yt_dlp

app = FastAPI(
    title="yt-dlp Server",
    description="YouTube/TikTok/등 비디오 다운로드 프록시",
    version="1.0.0",
)

# CORS — 확장에서 직접 호출 허용
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 운영 시 chrome-extension://특정ID 로 제한 가능
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

API_KEY = os.getenv("API_KEY", "")


def verify_key(key: str):
    """API 키 검증 (환경변수와 비교)"""
    if not API_KEY:
        return  # API_KEY 설정 안 된 경우 검증 스킵 (개발용)
    if key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.get("/")
async def health():
    """헬스체크"""
    return {
        "status": "ok",
        "yt_dlp_version": yt_dlp.version.__version__,
        "api_key_set": bool(API_KEY),
    }


@app.get("/info")
async def get_info(
    url: str = Query(..., description="영상 URL"),
    key: str = Query("", description="API 키"),
):
    """영상 메타데이터 조회 (다운로드 없이)"""
    verify_key(key)

    try:
        def _extract():
            with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as ydl:
                return ydl.extract_info(url, download=False)

        info = await asyncio.to_thread(_extract)

        # 사용 가능한 포맷 목록
        formats = []
        for f in info.get("formats", []):
            if f.get("vcodec", "none") == "none":
                continue
            formats.append({
                "format_id": f.get("format_id"),
                "ext": f.get("ext"),
                "width": f.get("width"),
                "height": f.get("height"),
                "fps": f.get("fps"),
                "vbr": f.get("vbr"),
                "filesize": f.get("filesize") or f.get("filesize_approx"),
                "format_note": f.get("format_note"),
            })

        return {
            "id": info.get("id"),
            "title": info.get("title"),
            "duration": info.get("duration"),
            "uploader": info.get("uploader"),
            "thumbnail": info.get("thumbnail"),
            "width": info.get("width"),
            "height": info.get("height"),
            "formats_count": len(formats),
            "formats": formats[:20],  # 상위 20개만
        }
    except yt_dlp.utils.DownloadError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@app.get("/download")
async def download_video(
    url: str = Query(..., description="영상 URL"),
    key: str = Query("", description="API 키"),
    format_spec: str = Query(
        "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        alias="format",
        description="yt-dlp 포맷 스펙",
    ),
):
    """영상 다운로드 → MP4 StreamingResponse"""
    verify_key(key)

    tmp_dir = tempfile.mkdtemp(prefix="ytdlp_")
    output_tmpl = os.path.join(tmp_dir, "%(id)s.%(ext)s")

    ydl_opts = {
        "format": format_spec,
        "outtmpl": output_tmpl,
        "merge_output_format": "mp4",  # 비디오+오디오 합치기
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
    }

    try:
        def _download():
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filepath = ydl.prepare_filename(info)
                # merge_output_format 이 적용되면 확장자가 mp4 로 바뀜
                mp4_path = Path(filepath).with_suffix(".mp4")
                if mp4_path.exists():
                    filepath = str(mp4_path)
                return info, filepath

        info, filepath = await asyncio.to_thread(_download)

        if not os.path.exists(filepath):
            raise HTTPException(500, "파일 생성 실패")

        filename = f"{info.get('id', 'video')}.mp4"
        file_size = os.path.getsize(filepath)

        # 스트림으로 반환 (메모리 절약)
        def iterfile():
            try:
                with open(filepath, "rb") as f:
                    while chunk := f.read(1024 * 1024):  # 1MB 청크
                        yield chunk
            finally:
                # 파일 정리
                try:
                    os.remove(filepath)
                    os.rmdir(tmp_dir)
                except Exception:
                    pass

        return StreamingResponse(
            iterfile(),
            media_type="video/mp4",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(file_size),
                "X-Video-Id": info.get("id", ""),
                "X-Video-Title": info.get("title", "")[:200],
                "X-Video-Width": str(info.get("width", "")),
                "X-Video-Height": str(info.get("height", "")),
                "X-Video-Duration": str(info.get("duration", "")),
            },
        )
    except yt_dlp.utils.DownloadError as e:
        # 실패 시 임시 폴더 정리
        try:
            import shutil
            shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception:
            pass
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        try:
            import shutil
            shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
