# LAUNCH — GraniteRegulate

Repo: https://github.com/myselfshravan/GraniteRegulate

## Headline

**Your meetings are leaking patient data. GraniteRegulate hears it, flags it, and files the ticket.**

Alternates:
- **Drop a file, get a compliance audit: IBM Granite finds every GDPR and HIPAA exposure in seconds.**
- **The compliance officer that listens to every meeting and reads every spreadsheet.**

## X / LinkedIn post (~150 words)

> Most GDPR and HIPAA leaks never touch your database. They happen in the stand-up where someone reads out a patient's diagnosis, and in the CSV someone exported "just for today".
>
> So I built **GraniteRegulate**.
>
> Drop in a meeting recording, CSV, PDF or text file. IBM Watson transcribes the audio. **IBM Granite 4 on watsonx.ai** reads every line and flags each exposure, tagged GDPR or HIPAA: names, emails, phone numbers, diagnoses, treatments, record numbers.
>
> Then it does the boring part for you:
> → files an **Asana ticket** with every finding
> → writes a **PDF compliance report** in one click
> → stays quiet when a file is clean. No ticket, no noise.
>
> FastAPI + React, MIT-licensed, with an offline test suite running in CI.
>
> Built at an IBM hackathon. Rebuilt to ship.
>
> github.com/myselfshravan/GraniteRegulate

## Show HN

**Title:** Show HN: GraniteRegulate – drop in a meeting recording, get its GDPR/HIPAA exposures

**First comment:**

> Hi HN. GraniteRegulate started at an IBM hackathon. You upload a WAV/MP3 recording, CSV, PDF or text file. The backend extracts the text (Watson Speech to Text for audio, pandas for CSV, PyMuPDF for PDFs) and sends it to IBM Granite (`granite-4-h-small` by default) on watsonx.ai.
>
> The prompt holds Granite to a strict contract: one `- [GDPR] …` or `- [HIPAA] …` line per finding, or exactly `NONE`. A small parser turns that into a list. That one choice is what lets the tool stay silent on clean files: no Asana ticket and no false alarm. When there are findings, it files one Asana task with all of them, and the UI can render a multi-page PDF report.
>
> It's FastAPI + React/Vite. The API boots with no credentials and tells you exactly what's missing, and the pytest suite stubs every IBM and Asana call, so you can clone it and run the tests without an IBM account. Swap the model with one env var.
>
> I'd love feedback on the prompt contract, and on which file types you'd want next.

## Thread (5 beats)

1. **Problem.** Your biggest privacy risk isn't the database. It's the meeting where someone says a patient's name and diagnosis out loud, and the spreadsheet that gets emailed around afterwards. GDPR fines go up to €20M or 4% of global turnover.
2. **Drop a recording.** Drag the meeting's WAV into GraniteRegulate. Watson Speech to Text transcribes all of it, not just the first sentence.
3. **Granite flags the PHI.** IBM Granite 4 on watsonx.ai returns every exposure, one per line, tagged `[HIPAA]` or `[GDPR]`. The UI labels each one by type and severity, filterable in one click.
4. **Ticket filed.** An Asana task with the full list lands in your compliance project automatically, and the PDF report is one click away. Clean file? Nothing gets filed.
5. **Repo.** MIT, FastAPI + React, offline tests in CI, one env var to swap models. github.com/myselfshravan/GraniteRegulate

## Demo GIF shot list (about 5 minutes, needs live IBM credentials)

1. Terminal: `uvicorn main:app`, then `curl localhost:8000/api/health` showing all three `true`. (3 s)
2. Browser at `localhost:8080/upload`. Drag in `backend/test_files/HIPAA Violation Meeting.wav`. (4 s)
3. The progress bar runs, then the toast shows "Found N potential violations… Asana task filed." (4 s)
4. Click **View Results**. Pause on the table with `[HIPAA]` rows marked High. (4 s)
5. Click **Download PDF Report**, and the PDF opens. (3 s)
6. Cut to Asana: the new "Compliance Violation Detected in HIPAA Violation Meeting.wav" task. (3 s)
7. Back to Upload. Drop a clean `.txt` and show "No violations detected", with no new Asana task. (4 s)

Save it as `docs/demo.gif` and add it under the README headline.
