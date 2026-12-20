import argparse
import shutil
import subprocess
import sys
import webbrowser

try:
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError
except ImportError:
    sys.exit("yt-dlp 설치가 필요합니다. python3 -m pip install -r requirements.txt")


def play(query, browser):
    if not browser and not shutil.which("ffplay"):
        raise RuntimeError("FFmpeg의 ffplay를 설치하거나 --browser 옵션을 사용하세요.")

    options = {
        "quiet": True,
        "extract_flat": True,
        "socket_timeout": 10,
        "extractor_retries": 1,
    }
    with YoutubeDL(options) as search:
        result = search.extract_info("ytsearch1:" + query, download=False)
        track = next(iter(result["entries"]), None)
    if not track:
        raise RuntimeError("검색 결과가 없습니다. 가수나 곡명을 다시 확인하세요.")

    url = "https://www.youtube.com/watch?v=" + track["id"]
    print(track.get("title") or query, url, flush=True)
    if browser:
        if not webbrowser.open(url):
            raise RuntimeError("브라우저를 열 수 없습니다. 위 링크를 직접 열어 주세요.")
        return

    playback = {"quiet": True, "format": "bestaudio/best", "noplaylist": True}
    if shutil.which("node"):
        playback["js_runtimes"] = {"node": {}}
    with YoutubeDL(playback) as audio:
        stream = audio.extract_info(url, download=False)["url"]
    print("재생 시작 · 종료 Ctrl+C", flush=True)
    result = subprocess.run(["ffplay", "-nodisp", "-autoexit", "-loglevel", "error", stream])
    if result.returncode:
        raise RuntimeError("재생에 실패했습니다. 오디오 장치를 확인하거나 --browser를 사용하세요.")


def main():
    parser = argparse.ArgumentParser(description="유튜브에서 첫 번째 검색 결과를 재생합니다.")
    parser.add_argument("--browser", action="store_true", help="기본 웹 브라우저로 열기")
    parser.add_argument("keywords", nargs="+", metavar="검색어")
    args = parser.parse_args()
    query = " ".join(args.keywords).strip()
    if not query:
        parser.error("검색어를 입력하세요.")
    try:
        play(query, args.browser)
    except (DownloadError, RuntimeError, OSError) as exc:
        sys.exit(f"오류 — {exc}")
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    main()
