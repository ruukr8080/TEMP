import argparse
import os
import shutil
import sqlite3
import re
import subprocess
import sys
import webbrowser

from weather_music import history, recommend

try:
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError
except ImportError:
    sys.exit("yt-dlp 설치가 필요합니다. python3 -m pip install -r requirements.txt")


def search_youtube(query, count):
    options = {
        "quiet": True,
        "extract_flat": True,
        "socket_timeout": 10,
        "extractor_retries": 1,
    }
    with YoutubeDL(options) as search:
        result = search.extract_info(f"ytsearch{count}:" + query, download=False)
        return [{"id": item["id"], "title": (item.get("title") or query)[:200],
                 "channel": item.get("channel") or item.get("uploader"),
                 "seconds": item.get("duration")}
                for item in result["entries"] if item and re.fullmatch(r"[\w-]{1,32}", item.get("id") or "")]


def play(query, browser, *, remember=True):
    tracks = search_youtube(query, 1)
    if not tracks:
        raise RuntimeError("검색 결과가 없습니다. 가수나 곡명을 다시 확인하세요.")
    play_track(tracks[0], browser, remember=remember)


def play_track(track, browser, *, remember=True, preview=False):
    url = "https://www.youtube.com/watch?v=" + track["id"]
    print(track["title"], url, flush=True)
    if preview:
        return
    if browser:
        if not webbrowser.open(url):
            raise RuntimeError("브라우저를 열 수 없습니다. 위 링크를 직접 열어 주세요.")
        if remember:
            history(track)
        return

    if not shutil.which("ffplay"):
        raise RuntimeError("ffplay를 설치하거나 --browser를 사용하세요.")
    playback = {"quiet": True, "format": "bestaudio/best", "noplaylist": True}
    if shutil.which("node"):
        playback["js_runtimes"] = {"node": {}}
    with YoutubeDL(playback) as audio:
        stream = audio.extract_info(url, download=False)["url"]
    print("재생 시작 · 종료 Ctrl+C", flush=True)
    result = subprocess.run(["ffplay", "-nodisp", "-autoexit", "-loglevel", "error", stream])
    if result.returncode:
        raise RuntimeError("재생에 실패했습니다. 오디오 장치를 확인하거나 --browser를 사용하세요.")
    if remember:
        history(track)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="play", description="곡을 검색하거나 현재 날씨에 맞춰 재생합니다.")
    parser.add_argument("--browser", action="store_true", help="기본 웹 브라우저로 열기")
    parser.add_argument("--weather", nargs="?", const="", metavar="도시",
                        help="도시의 현재 날씨로 추천 (생략 시 MUSIC_CITY 사용)")
    parser.add_argument("--ai", choices=["ollama", "openai"], help="날씨 추천에 사용할 AI")
    parser.add_argument("--taste", help="AI에 전달할 장르나 분위기")
    parser.add_argument("--recommend-only", action="store_true", help="날씨 추천만 출력")
    parser.add_argument("--no-history", action="store_true", help="이력 조회 및 저장 끄기")
    parser.add_argument("keywords", nargs="*", metavar="검색어")
    args = parser.parse_args(argv)
    query = " ".join(args.keywords).strip()
    try:
        if args.weather is not None:
            if query:
                parser.error("--weather와 곡 검색어를 함께 쓸 수 없습니다. 취향은 --taste로 지정하세요.")
            city = (args.weather or os.getenv("MUSIC_CITY", "")).strip()
            if not city:
                parser.error("--weather 서울처럼 도시를 입력하거나 MUSIC_CITY를 설정하세요.")
            provider = args.ai or "ollama"
            track = recommend(city, provider, args.taste, search_youtube,
                              preview=args.recommend_only, use_history=not args.no_history)
            return play_track(track, args.browser, remember=not args.no_history,
                              preview=args.recommend_only)
        elif args.ai or args.taste or args.recommend_only:
            parser.error("날씨 추천 옵션은 --weather와 함께 사용하세요.")
        elif not query:
            parser.error("검색어나 --weather 도시를 입력하세요.")
        play(query, args.browser, remember=not args.no_history)
    except (DownloadError, RuntimeError, OSError, sqlite3.Error) as exc:
        sys.exit(f"오류 — {exc}")
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    main()
