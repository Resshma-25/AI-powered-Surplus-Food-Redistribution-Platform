# FoodRescue / 30 second product film

Open FoodRescue_Demo_30sec.mp4. English captions are baked into the video. FoodRescue.srt contains the same timing as a standalone subtitle file.

## Editing

The shots directory contains genuine Edge captures of the compiled frontend connected to FastAPI and a separate MySQL test instance. Numbered frames record the browser during a scroll. Demo accounts and the 12 kg transfer illustrate the workflow only. No public impact totals are presented. The reviewer and delivery contact lines were masked during capture. receipt.pdf was downloaded through the NGO dashboard. The assistant used real authorized data with Gemini disabled. Pickup discovery is shown in the volunteer dashboard.

The opening uses the existing landing page food artwork and captured logo. The waste scene uses a generated editorial photograph. The instrumental bed and English voice were generated separately with Sound. The closing brand pronunciation reuses the first mention. Keep original WAV and continuation data files private.

## Timeline

- 00–04 Logo and opening promise
- 04–08 Food waste
- 08–16 Provider, NGO, volunteer
- 16–22 Assistant matching and deadlines, then pickup board
- 22–27 Admin review, tracking, downloadable receipt
- 27–30 Brand close

## Rebuild from the captured assets

In Windows CMD run the following from this directory. The project Python environment provides Pillow and Playwright. The bundled FFmpeg executable is under vendor. Windows Segoe UI and Georgia fonts are used.

    ..\..\backend\.venv\Scripts\python.exe render.py
    ..\..\backend\.venv\Scripts\python.exe verify.py

render.py contains the editable shot list, captions.json controls subtitles. Verification uses full-stream FFmpeg decoding and a muted Edge playback check. capture.ps1 is optional for a fresh recording and requires the original app structure, compiled frontend, backend dependencies and MySQL Server 8.0 binaries. Use a separate project copy for recapture to preserve the original assets. The runner starts an isolated temporary database on port 33791. No production credentials are required.
