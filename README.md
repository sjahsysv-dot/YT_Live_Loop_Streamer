# YT Live Loop Streamer

Ekta video ke infinite loop kore YouTube Live e stream korar chhoto desktop tool.

## Lagbe
- Windows / Linux / Mac e Python 3.9+
- ffmpeg — https://ffmpeg.org/download.html theke install kore PATH e add korte hobe
  - Check: tool er "Check ffmpeg" button, ba terminal e `ffmpeg -version`

## Chalano
```
python yt_live_loop_streamer.py
```

## EXE banano (Windows)
```
build_exe.bat
```
chalale `dist\YT_Live_Loop_Streamer.exe` toiri hobe (PyInstaller lage, bat nijei install kore nibe).

## Use
1. YouTube Studio > Create > Go Live > Stream tab theke **Stream Key** copy koro.
   (Stream key kauke share korba na — eta diye je keu tomar channel e live korte parbe.)
2. Tool e video file select koro, stream key boshao.
3. Quality select koro:
   - **720p / 1080p** — re-encode kore, jekono video cholbe, CPU ektu khabe.
   - **Source / Copy** — re-encode nai, CPU khub kom, kintu video age thekei H.264 video + AAC audio hote hobe.
4. **Start Live Loop** chap dile video ta loop hoye live cholte thakbe, jotokkhon Stop na dao.
5. Connection pore gele auto-restart on thakle 5 second por nijei abar start hobe.

## Note
- Live ta ashole pre-recorded loop — title/description e "loop / pre-recorded" likhe rakha valo, viewers jeno bujhte pare.
- Nijer channel, nijer video diyei use koro.
