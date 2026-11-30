# Darar (crack) - Crack Movement Monitoring for Old Buildings

> **Crack-detection models answer "is there a crack?" Darar answers "is it moving, and how fast?"**

Built for Techfest IIT Bombay x AWS Campus to Cloud Hackathon 2026-27.

---

## The Problem

Structural collapses in India killed **8,756 people between 2018 and 2022**. Point-in-time inspections miss progression, warning signs go unmeasured, and disputes over building safety have no objective tiebreaker.

## The Solution

Darar uses a cheap physical **tell-tale gauge** (Rs 300) that any resident can read with a phone camera. It turns those readings into evidence a housing society or ward office has to act on.

### How it works

1. **Install gauge** - Fix a tell-tale gauge across a crack with the crosshair at (0,0)
2. **Scan QR & photograph** - Any resident scans the QR code, takes a 20-second photo
3. **AI reads it** - Amazon Bedrock (Nova Lite) reads the crosshair position to +/-0.5mm
4. **Deterministic rules decide** - Fixed, testable rules track movement, rate, acceleration, and rainfall response
5. **Escalate with evidence** - Multilingual letters (EN/HI/MR) with charts, photos, and rainfall context

### Risk Levels

| Level | Trigger | Action |
|-------|---------|--------|
| **Stable** (green) | Movement < 0.5 mm | Monthly reading |
| **Watch** (yellow) | Movement >= 0.5 mm or rate >= 0.1 mm/week | Weekly reading |
| **Amber** (orange) | Movement >= 1.0 mm, or rate >= 0.25 mm/week, or rain jump | Notify secretary; call engineer |
| **Red** | Movement >= 2.0 mm, or rate >= 0.5 mm/week, or acceleration >= 2x | Urgent letter to committee + ward office |

> Thresholds are illustrative defaults. A structural engineer must calibrate them before real-world use.

---

## Architecture

```
Client (React PWA)  -->  API Gateway HTTP API  -->  Lambda (Python 3.12, arm64)
                                                        |
                                           +------------+------------+
                                           |            |            |
                                       DynamoDB    S3 (photos)   Bedrock
                                     (single table)              (Nova Lite)
                                           |
                                    +------+------+
                                    |             |
                                Translate      Polly
                                (HI/MR)      (audio)
                                    
EventBridge Scheduler (daily) --> Lambda (rain-check) --> Open-Meteo API
                                       |
                                   SNS (email alerts)
```

### AWS Services Used

| Service | Why |
|---------|-----|
| **Lambda** (Python 3.12, arm64) | Serverless, near-zero idle cost |
| **API Gateway HTTP API** | Public REST endpoints, cheaper than REST API |
| **DynamoDB** (on-demand) | Single-table design, pay-per-request |
| **S3** | Private photo storage with presigned URLs |
| **Bedrock** (Nova Lite, APAC profile) | Multimodal gauge reading + letter generation |
| **Amazon Translate** | Hindi and Marathi translation |
| **Amazon Polly** (Kajal, neural) | Hindi and English audio read-aloud |
| **EventBridge Scheduler** | Daily rain check and reading reminders |
| **SNS** | Email alerts on level escalation |
| **CloudFront / Amplify** | HTTPS frontend hosting |

**Region:** ap-south-1 (Mumbai) - low latency, data stays in India.

**Estimated cost:** Under $2/month for 50 buildings with weekly readings.

---

## Project Structure

```
darar/
├── template.yaml              # AWS SAM infrastructure
├── backend/
│   ├── app.py                 # Lambda router (all API routes)
│   ├── reader_bedrock.py      # Gauge reading via Bedrock
│   ├── risk.py                # Deterministic risk engine
│   ├── report.py              # Letters, translation, Polly audio
│   ├── rain.py                # Open-Meteo rainfall client
│   ├── rain_check.py          # Scheduled daily job
│   ├── store.py               # DynamoDB access layer
│   ├── prompt_read.txt        # Vision model prompt
│   └── requirements.txt
├── tests/
│   └── test_risk.py           # 16 risk engine tests (all passing)
├── web/                       # React + Vite + Tailwind PWA
│   ├── src/
│   │   ├── pages/             # Landing, Building, Gauge, History, Report
│   │   ├── components/        # LevelBadge, MovementChart
│   │   └── api.js             # API client
│   └── dist/                  # Production build
└── DARAR_IMPLEMENTATION_PLAN.md
```

---

## Key Design Decisions

1. **Fixed rules decide, the LLM reads and explains.** The risk engine is deterministic Python with unit tests. AI only extracts gauge readings and writes letters.

2. **Number-checked letters.** Every number in the AI-generated letter is verified against the source facts. If any invented number is found, the system falls back to a deterministic template.

3. **Physical gauge, not AI detection.** Accuracy comes from the printed millimetre grid, not from model inference on uncontrolled photos. Target +/-0.5 mm.

4. **Resident confirms every reading.** No reading is saved unchecked. The confirmed value, machine value, and source are all stored for auditability.

5. **Debounce.** Escalation to Amber/Red requires two consecutive readings meeting the threshold, preventing false alarms from reading noise.

---

## Running Locally

### Backend tests
```bash
cd darar
python -m pytest tests/test_risk.py -v
```

### Frontend dev server
```bash
cd web
npm install
VITE_API_URL=https://your-api-url npm run dev
```

### Deploy to AWS
```bash
sam build
sam deploy --guided --region ap-south-1 --stack-name darar \
  --parameter-overrides AlertEmail=you@example.com
```

---

## Demo

Click **"Try the Demo Building"** on the landing page. This seeds a synthetic building with:
- 6 weeks of readings showing progression from Stable to Red
- A heavy rain event (92 mm) that correlates with a movement jump
- An escalation alert from Amber to Red

All demo data is clearly labelled as **SYNTHETIC DEMO DATA**.

---

## Accuracy

| Reader | Expected Precision | Method |
|--------|-------------------|--------|
| Bedrock (MVP) | +/-0.5 mm | Vision model reads crosshair on grid |
| OpenCV (finals) | +/-0.25 mm | ArUco markers, homography, Hough transform |

Errors are bounded by the dead band (0.5 mm), human confirmation, and the two-reading debounce rule.

---

## Limitations

- Thresholds are **prototype defaults**, not engineering acceptance criteria
- Darar **never declares a building safe** - it only escalates to an engineer
- The DIY printable gauge is a prototype; real pilots should use commercial gauges
- No personal data is collected; device IDs are random UUIDs

---

## Case Studies

| Event | Deaths | Lesson |
|-------|--------|--------|
| Kurla, Mumbai 2022 | 19 | Two inspections disagreed; no continuous record |
| Sadaf Manzil 2005 | 11 | Passed inspection 3 days before collapse |
| Surfside, USA 2021 | 98 | Deterioration documented but not tracked as rate |
| Sampoong, Seoul 1995 | 502 | Cracks patched with sheet metal; no measurement |
| Rana Plaza, Bangladesh 2013 | 1,134 | Cracks reported but no objective threshold for action |

---

*Darar is a monitoring and escalation tool. It does not provide structural assessments and never declares a building safe. Always consult a qualified structural engineer.*
