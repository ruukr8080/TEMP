# 날씨 음악 플레이어

Fedora에서 프로젝트 폴더를 열고 한 번 설치한다.

```bash
sudo dnf install python3 python3-pip ffmpeg-free nodejs
python3 -m venv .venv
.venv/bin/python -m pip install -U -r requirements.txt
chmod +x play
```

## 한 곡 듣기

```bash
./play 아이유 밤편지
./play --weather 서울
./play --weather 부산 --recommend-only
./play --weather "New York" --browser
```

`--weather`는 [Open-Meteo](https://open-meteo.com/)에서 도시의 현지 시각, 현재 기온과 날씨를 조회한다. 기본 모델은 로컬 Ollama다. 아래 설치 안내를 먼저 확인한다. 모델이 날씨와 현지 시각을 확인하고 유튜브에서 직접 검색한다. 검색당 최대 5개의 제목, 채널, 길이를 비교한다. 한 요청에 모델 호출 8회, 검색 3회까지 허용한다. 동명의 도시가 있다면 출력된 지역을 확인하고 필요하면 영문 도시명을 사용한다. 광주는 광주광역시로 조회한다.

직접 검색은 첫 결과를, 날씨 추천은 AI가 선택한 영상을 ffplay로 재생한다. Ctrl+C로 종료한다. `--browser`는 브라우저로 열고, `--recommend-only`는 유튜브 검색 후 제목과 링크만 표시한다.

자주 쓰는 도시는 Bash에서 `export MUSIC_CITY=서울`로 지정하면 `./play --weather`만 입력해도 된다.

## Ollama로 추천받기

[Ollama Linux 설치 안내](https://docs.ollama.com/linux)에 따라 로컬 서버를 실행한 뒤 모델을 한 번 내려받는다.

```bash
ollama pull qwen2.5:3b
./play --weather 서울 --ai ollama --taste "잔잔한 재즈"
```

서버 주소는 `127.0.0.1:11434`다. 다른 로컬 모델을 쓰려면 `OLLAMA_MODEL`을 지정한다.

## OpenAI로 추천받기

OpenAI API 요금이 발생할 수 있다. Bash에서 키를 화면이나 명령 기록에 남기지 않고 입력한다.

```bash
read -rsp 'OpenAI API key > ' OPENAI_API_KEY && echo
export OPENAI_API_KEY
./play --weather 서울 --ai openai --taste "출근길에 들을 신나는 밴드 음악"
unset OPENAI_API_KEY
```

기본 모델은 `gpt-4.1-mini`이며 `OPENAI_MODEL`로 변경할 수 있다. OpenAI를 선택하면 취향과 기상 정보, 검색 결과, 모델이 조회한 최근 이력이 API로 전송될 수 있다. 호출마다 비용이 발생할 수 있다. 다른 제공자로 자동 전환하지 않는다.

## 이력

직접 검색과 날씨 추천 모두 브라우저로 열거나 ffplay가 정상 종료된 최근 20개 영상의 제목과 ID를 로컬에 저장한다. 실제 청취 시간은 측정하지 않는다. 기본 경로는 `~/.local/state/weather-music/history.db`이며 XDG_STATE_HOME을 따르도록 설정했다. `--no-history`를 붙이면 해당 실행에서 조회와 저장을 모두 끈다. `--recommend-only`는 이력을 저장하지 않는다.
