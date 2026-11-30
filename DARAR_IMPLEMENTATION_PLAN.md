# Darar (दरार): Crack Movement Monitoring for Old Buildings

**End-to-end implementation plan, research brief and AWS build guide**
Techfest IIT Bombay × AWS, Campus to Cloud Hackathon 2026–27

> **One line:** Crack-detection models answer *"is there a crack?"*, which every old building in Mumbai already knows. Darar answers *"is it moving, and how fast?"* It uses a cheap physical tell-tale gauge that any resident can read with a phone camera, and it turns those readings into evidence a housing society or ward office has to act on.

---

## Table of contents

0. [Status and deadlines](#0-status-and-deadlines)
1. [The problem, with case studies](#1-the-problem-with-case-studies)
2. [Prior work and how Darar is different](#2-prior-work-and-how-darar-is-different)
3. [The solution](#3-the-solution)
4. [The physical gauge](#4-the-physical-gauge)
5. [Reading the gauge](#5-reading-the-gauge)
6. [The risk engine (deterministic rules)](#6-the-risk-engine-deterministic-rules)
7. [Escalation, reports and languages](#7-escalation-reports-and-languages)
8. [System architecture](#8-system-architecture)
9. [Data model and API](#9-data-model-and-api)
10. [AWS build guide, step by step](#10-aws-build-guide-step-by-step)
11. [Code skeletons](#11-code-skeletons)
12. [Frontend](#12-frontend)
13. [Implementation phases](#13-implementation-phases)
14. [Testing and validation](#14-testing-and-validation)
15. [Demo video and finals pitch](#15-demo-video-and-finals-pitch)
16. [Risks, ethics and liability](#16-risks-ethics-and-liability)
17. [Impact and business model](#17-impact-and-business-model)
18. [Submission checklist](#18-submission-checklist)
19. [References](#19-references)

---

## 0. Status and deadlines

| Item | Detail | Source |
|---|---|---|
| Event | Campus to Cloud Hackathon, Techfest IIT Bombay with AWS | Unstop listing |
| Round 1 submission | **30 November 2026, 11:59 PM IST** | Unstop listing |
| Registration | Unstop shows registration as **Ended** (closed 30 Nov, 00:00 IST). Confirm your team is registered before building. | Unstop API, checked 30 Nov 2026 |
| Finals | Top 35 teams present at IIT Bombay on **17 December 2026** | Unstop listing |
| Prizes | ₹1,50,000 pool for the top 3, AWS Skill Builder, up to $30 credits, certification voucher | Unstop listing |
| Team | 1 to 4 students, 18+, enrolled in an Indian institution | Unstop listing |
| Likely deliverables | Live AWS URL, demo video under 3 minutes, AWS Builder Center alias, idea brief and build summary. **Inferred from other teams' READMEs; confirm on the portal.** | `Anish1302D/GWDF`, `RohitSutar1823/claimkavach-irdai-auditor` |

This plan has two tracks:

- **Track A (tonight):** a working, deployed MVP and a demo video by 11:59 PM IST. See [Phase 0](#phase-0-round-1-submission-tonight-10-hours).
- **Track B (finals, 1–16 Dec):** a validated, hardened version with deterministic computer vision, an accuracy study and a real building pilot. See [Phase 1](#phase-1-finals-preparation-1-to-16-december).

---

## 1. The problem, with case studies

### 1.1 The scale

- Structural collapses in India killed **8,756 people between 2018 and 2022**, about five a day. Residential buildings account for most of these deaths. **Maharashtra recorded 1,491** in that period, second only to Uttar Pradesh. *(NCRB data, cited in Wikipedia's article on the 2022 Mumbai building collapse.)*
- More than **1,200 people died in over 1,000 building collapses across India in 2017** alone. *(Wikipedia, Tariq Garden collapse article.)*
- Mumbai's municipal corporation (BMC) publishes a list of dangerous buildings before every monsoon. Old buildings are required to undergo periodic structural audits. *(Verify the exact legal provision and audit interval before citing them in the pitch; see [section 7.4](#74-legal-and-administrative-context-verify-before-citing).)*

### 1.2 Case studies

| # | Event | Deaths | What happened | Lesson for Darar |
|---|---|---|---|---|
| 1 | **Kurla, Mumbai, 27 Jun 2022** | at least 19 | A 50-year-old, four-storey building in poor condition for years. It got a repair notice in 2013. In 2016 the BMC cut water and electricity and told residents to vacate. Residents hired their own structural auditor, who said the damage was repairable, and the building moved from the "dilapidated" list to the "under repairs" list. It collapsed at night during the monsoon. | **One-off audits can be disputed.** Two inspections reached opposite conclusions, and nobody had a continuous, objective record of whether the structure was moving. |
| 2 | **Sadaf Manzil, Nagpada, Mumbai, 23 Aug 2005** | 11 | A 100-year-old building. The area **passed an inspection by two MHADA engineers three days before** the collapse. Both engineers were later convicted of negligence. | **An inspection shows the state on one day.** It can't show a trend, and a single visit can miss accelerating movement. |
| 3 | **Mazagaon, Mumbai, 27 Sep 2013** | at least 61 | A five-storey building collapsed. | Old buildings in the island city are a long-running, recurring risk. |
| 4 | **Mumbra (Shil Phata), Thane, 4 Apr 2013** | 74 | An illegally built building without an occupancy certificate. There had been complaints to officials and court orders on illegal buildings. | **Warnings existed but weren't acted on.** Escalation needs evidence that is hard to ignore. |
| 5 | **Bhiwandi, Sep 2020** | 39 | A three-storey residential building collapsed. | The Mumbai metropolitan region has many ageing, low-rise residential buildings. |
| 6 | **Tariq Garden, Mahad, 25 Aug 2020** | at least 12–16 | A six-year-old building, reportedly on weak foundations. **Residents had complained about poor construction.** It collapsed during an exceptionally severe monsoon. | **Residents notice distress first.** They need a way to turn that into measured evidence. **Rain is an accelerant.** |
| 7 | **Champlain Towers South, Surfside, USA, 24 Jun 2021** | 98 | Concrete degradation from water penetration and steel corrosion was **reported in 2018 and noted as "much worse" in April 2021.** Repairs were approved but hadn't started. NIST later found the **collapse began in early June 2021**, weeks before the final failure, when two column–deck connections failed. | **Deterioration was documented but not tracked as a rate of change.** A system that flags acceleration could have prompted evacuation in the weeks between the first failure and the collapse. |
| 8 | **Sampoong Department Store, Seoul, 29 Jun 1995** | 502 | **Cracks appeared in April 1995** and were patched with sheet metal. On the morning of the collapse, the number of cracks increased dramatically. | **Cracks are the signal, and how fast they change is the warning.** Covering them up hides the data. |
| 9 | **Rana Plaza, Savar, Bangladesh, 24 Apr 2013** | 1,134 | A nine-storey commercial building. Cracks were reported the day before; some tenants closed, but garment workers were ordered back the next morning. | **When there's no objective threshold, someone with an incentive decides.** Clear, rule-based escalation takes that decision out of individual hands. |

*Sources are in [section 19](#19-references). Death tolls are as stated in the cited Wikipedia articles; double-check them before the finals.*

### 1.3 The common thread

1. **Point-in-time inspection misses progression** (Sadaf Manzil, Kurla).
2. **Warning signs were visible but not measured or escalated** (Sampoong, Rana Plaza, Mahad, Surfside).
3. **Disputes over "is it repairable?" have no objective tiebreaker** (Kurla).
4. **Water and rain accelerate deterioration** (Surfside, Mahad, monsoon collapses in Mumbai).

**Darar targets the gap between audits.** It records objective, continuous, low-cost measurements of whether cracks are moving, linked to rainfall, and escalates them in a way that's hard to ignore. Engineers already rely on crack movement monitoring. What's missing is someone taking the readings, keeping the record and acting on it, inside an ordinary housing society.

### 1.4 Who it's for

| Person | Need | What Darar gives them |
|---|---|---|
| **Resident** of an old building | "Is this crack getting worse? Should I worry?" | A 20-second photo reading and a plain-language status in their language |
| **Housing society secretary or committee** | Decide when to call an engineer, and justify the cost to members | A movement history per crack and an escalation recommendation |
| **Structural engineer** | Remote data between site visits | Timestamped readings, photos and charts as a CSV or PDF |
| **Ward office / BMC / MHADA** | Prioritise inspections across many buildings | A ward dashboard ranked by movement rate rather than building age alone |

---

## 2. Prior work and how Darar is different

### 2.1 What already exists on GitHub

Searches run on 30 Nov 2026 against public GitHub repositories:

| Repo | What it does | Gap |
|---|---|---|
| `alexwcheng/crack-detection` and about 139 similar repos | CNN that says "crack / no crack" for one image | No measurement over time |
| `cilab-ufersa/crack_detection_app` (Crackit) | Outlines a crack in one image and measures between two points | Single image; no time series; no reference scale |
| `EPFL-IMOS/crack-explanations` | Research on crack segmentation and growth monitoring with explainable AI | Research code; controlled imagery |
| `RayyanFLodhi/vision-based-crack-growth-monitoring` | Crack length during lab load tests, validated against displacement sensors | Lab only, fixed camera |
| `lome-inegi/crack-monitor` | Automated fatigue-crack growth measurement with dedicated lighting | Lab only |
| `sundaresanv2004/StructSense`, ESP32 + MPU6050 repos | IoT tilt and settlement monitoring | Hardware-only; no resident workflow or escalation |
| `code4romania/seismic-risc` | Registry of buildings at seismic risk in Romania | A list, not monitoring |
| **"tell-tale crack gauge"** (repo and code search) | **No results** | The gap Darar targets |

### 2.2 What's already submitted to this hackathon

About 30 public repos are tagged for Campus to Cloud. The categories are crowded: scholarship and scheme checkers (9+), scam and document checkers (4), health (7), plus railway crowding, ration shops, gig earnings, groundwater, feature-phone SMS, exam-leak tracing and others. **None of them deal with physical structural safety.**

### 2.3 Darar's difference

| | Existing crack tools | Darar |
|---|---|---|
| Question answered | Is there a crack in this photo? | Is this crack **moving**, how fast, and is it **accelerating**? |
| Measurement | Model inference on uncontrolled photos | A **physical gauge** with a millimetre grid, so the camera only has to read a position |
| Accuracy | Changes with angle, lighting and distance | Fixed by the printed grid; target ±0.5 mm (MVP), ±0.25 mm (finals, with computer vision) |
| Who takes readings | Researchers and inspectors | **Any resident**, by scanning a QR code with no app install |
| Context | None | Monsoon rainfall, building age, observations such as doors jamming |
| Decision | A model label | **Deterministic, testable rules**; AI only reads and explains |
| Output | A crack outline or label | Risk trend, escalation and a **letter in Marathi, Hindi or English** for the society or ward |

**Pitch line for judges:** "We don't compete on crack detection. We use a ₹300 engineering instrument, the cloud and a vision model to turn an annual inspection into a weekly measurement that anyone can take."

### 2.4 Patterns borrowed from strong entries

- **Deterministic rules decide, the LLM extracts and explains.** ClaimKavach uses fixed IRDAI calculations with Bedrock Nova Lite; PRAMAAN uses six pure-Python rules with Nova Lite for extraction. Judges can check this kind of design.
- **One-click synthetic demo data, clearly labelled.** ClaimKavach ships synthetic cases so judges can try the app without any setup.
- **Mumbai region, serverless, Free Tier.** MissedCall Cloud and others emphasise ap-south-1 and low cost.

---

## 3. The solution

### 3.1 How it works

```mermaid
flowchart LR
  A[Society installs gauge<br/>across a crack] --> B[QR sticker links<br/>gauge to building]
  B --> C[Resident scans QR,<br/>photographs gauge]
  C --> D[Vision model reads<br/>crosshair position]
  D --> E[Resident confirms<br/>reading]
  E --> F[Risk engine:<br/>movement, rate, acceleration, rain]
  F --> G{Level}
  G -->|Green / Watch| H[Next reading reminder]
  G -->|Amber| I[Notify secretary:<br/>call structural engineer]
  G -->|Red| J[Urgent letter to<br/>society + ward office]
  K[Daily rainfall check] -->|heavy rain| C
```

### 3.2 User journeys

**A. Setup (society secretary, about 10 minutes per gauge)**
1. Create the building: name, address, approximate age, number of floors, map pin.
2. Print a gauge kit (PDF from the app), or use a commercial tell-tale gauge.
3. Fix the gauge across the crack with the crosshair at (0, 0).
4. Scan the gauge QR code, add the location ("Wing B, 2nd floor stairwell, column-beam joint") and take a baseline photo.

**B. Reading (any resident, about 20 seconds)**
1. Scan the QR code. The reading page opens in the browser with no login.
2. Take a photo. The app shows the previous photo as a faint overlay to help with framing.
3. The app shows "Read: x = +1.5 mm, y = +0.5 mm. Correct?" The resident taps Confirm or adjusts the value.
4. Optionally tick observations: new cracks nearby, door or window jamming, plaster falling, water seepage, visible rusted steel.
5. The resident sees the status: "Watch: moved 0.5 mm since last month. Next reading due in 7 days."

**C. Escalation (automatic)**
- **Amber:** the secretary gets an email or WhatsApp share link with a summary and a suggested message to a structural engineer.
- **Red:** a formal letter in the chosen language with the movement chart, photos and rainfall context, addressed to the society committee and the ward office. It includes audio read-aloud (Hindi or English).

**D. Ward view (official, finals stretch goal)**
- A map of monitored buildings coloured by level and sorted by movement rate.

### 3.3 Scope: what's in and out

| In scope | Out of scope (explicitly) |
|---|---|
| Recording, trending and escalating crack movement | Declaring a building safe or structurally sound |
| Rainfall context | Structural analysis or design calculations |
| Multilingual communication | Replacing the legally required structural audit |
| Triage for prioritising engineer visits | Automated evacuation orders |

---

## 4. The physical gauge

### 4.1 How a tell-tale gauge works

A tell-tale gauge has two overlapping plates fixed on opposite sides of a crack:

- **Plate A (grid plate):** a millimetre grid, fixed on one side of the crack.
- **Plate B (cursor plate):** transparent with a crosshair, fixed on the other side and overlapping Plate A.

When the crack opens, closes or shears, the crosshair moves across the grid. The reading is the crosshair's (x, y) position in millimetres. **x** is movement across the crack (opening or closing), **y** is movement along it (shear).

Commercial gauges are sold by construction-instrument suppliers for a few hundred rupees or more. For the hackathon and pilots, Darar includes a printable version.

### 4.2 Printable Darar gauge (DIY kit)

Print at 100% scale on **laser-printer OHP transparency film**. Check the scale with a ruler before installing.

**Plate A (grid), 90 × 50 mm:**
- A 1 mm grid with bold lines every 5 mm, numbered from −20 to +20 mm horizontally and −10 to +10 mm vertically.
- Four **ArUco markers** (OpenCV `DICT_4X4_50`, IDs 0–3, 8 mm square) at the corners. These let the computer-vision reader correct for perspective (used in the finals version).
- A **QR code** (15 mm) encoding `https://<your-domain>/g/<gaugeId>`.
- A human-readable gauge ID, e.g. `DRR-0007`.

**Plate B (cursor), 50 × 50 mm:**
- A fully transparent plate with a **red crosshair** (0.3 mm lines) and a small red circle at the centre.
- An "x →" arrow so the plates are installed the same way round every time.

**Installation:**
1. Clean the wall surface on both sides of the crack.
2. Fix Plate A on one side, with the grid's vertical axis parallel to the crack.
3. Fix Plate B on the other side, overlapping Plate A, with the crosshair at (0, 0).
4. Use **epoxy or strong mounting tape** on the outer edges only. **The plates must slide freely over each other.**
5. Take the baseline photo in the app immediately.

**Tamper and damage detection:** the app stores the installation photo. If a later photo shows the plates have been moved or replaced, the reading is flagged (see [section 5.4](#54-quality-checks)).

> **Limitation:** a DIY gauge is a prototype instrument. For a real pilot, use commercial gauges or have a structural engineer approve the DIY design and installation method.

---

## 5. Reading the gauge

### 5.1 Two readers

| | Reader 1: Vision model (MVP, tonight) | Reader 2: Deterministic CV (finals) |
|---|---|---|
| Method | Amazon Bedrock multimodal model (Nova Lite) reads the crosshair position from the photo and returns JSON | OpenCV: detect ArUco markers → correct perspective → find the red crosshair → compute its intersection in mm |
| Expected precision | ±0.5 mm (to be measured) | ±0.25 mm or better (to be measured) |
| Build time | 1–2 hours | 6–10 hours |
| Role in the final version | Fallback, plus explanations and image-quality checks | Primary measurement |

In both versions, **the resident confirms the reading** before it's saved. Storing the confirmed value, the machine value and the source makes the data auditable.

### 5.2 Vision-model prompt (Reader 1)

```text
You are reading a crack tell-tale gauge from a photo.

The gauge has:
- A grid plate with a 1 mm grid. Bold lines every 5 mm. Horizontal axis labelled -20 to +20 mm,
  vertical axis labelled -10 to +10 mm. Origin (0,0) is the labelled centre.
- A transparent cursor plate with a RED crosshair overlapping the grid.

Task: report the position of the RED crosshair centre on the grid, in millimetres,
to the nearest 0.5 mm. Positive x is to the right of 0, positive y is above 0.

Return ONLY a JSON object, no other text:
{
  "gauge_visible": true|false,
  "x_mm": number|null,
  "y_mm": number|null,
  "confidence": "high"|"medium"|"low",
  "image_issues": [ "glare" | "blur" | "partial" | "angle" | "dark" | "plates_damaged" | "not_a_gauge" ],
  "gauge_id_text": string|null
}
If the crosshair or grid is not clearly visible, set gauge_visible to false and x_mm/y_mm to null.
Do not guess.
```

Use `temperature: 0`. Validate the JSON on the server (types, ranges −20 to +20 and −10 to +10, rounded to 0.5). Anything invalid goes back to the resident as "Please retake: <issue>."

### 5.3 Deterministic CV pipeline (Reader 2)

1. **Detect ArUco markers** 0–3 with `cv2.aruco.ArucoDetector`. If any are missing, fall back to Reader 1.
2. **Homography:** map marker centres to their known positions in mm on Plate A, then warp to a top-down image at 20 px/mm.
3. **Isolate the red crosshair:** HSV threshold for red (two hue ranges around 0° and 180°), then a morphological open.
4. **Fit lines:** probabilistic Hough transform or `cv2.fitLine` on the horizontal and vertical red components.
5. **Intersection** of the two lines gives the crosshair centre in px; divide by 20 to get mm and subtract the grid origin.
6. **Sanity check:** compare with the previous reading and with Reader 1. If they differ by more than 1 mm, ask for a retake.

Package it as a **Lambda container image** (OpenCV makes the bundle too large for a zip deployment), or use the `opencv-python-headless` wheel in a Lambda layer built for `arm64` / Python 3.12.

### 5.4 Quality checks

| Check | Action |
|---|---|
| `gauge_visible = false` or `confidence = low` | Ask for a retake with a specific tip ("move closer", "avoid glare: tilt the phone slightly") |
| Jump of more than 3 mm since the last reading within 7 days | Flag "verify". Require a second reading by a different resident, or a secretary confirmation, before escalating. |
| Gauge ID text doesn't match the QR code | Reject: wrong gauge |
| `plates_damaged` | Alert the secretary: reinstall the gauge and set a new baseline |
| Duplicate photo (same S3 ETag or perceptual hash) | Reject |

---

## 6. The risk engine (deterministic rules)

> **Important:** the thresholds below are **illustrative defaults for the prototype**. They are not engineering acceptance criteria. Before any real-world use, a qualified structural engineer must review and calibrate them. Show this caveat in the app and in the pitch.

### 6.1 Inputs

- `readings[]`: confirmed (t, x, y) per gauge, with the baseline at t₀
- `rain[]`: daily rainfall in mm at the building's location (Open-Meteo)
- `observations[]`: resident checkboxes, timestamped
- `building`: age and floors (used only for context in the report, not in the score)

### 6.2 Derived metrics

| Metric | Definition |
|---|---|
| **Movement** `M` | `√((x−x₀)² + (y−y₀)²)` in mm, measured from the baseline |
| **Opening** `Δx` | `x − x₀` (positive means the crack is opening) |
| **Rate** `R` | Least-squares slope of movement against time over the last 28 days, in mm/week (needs at least 3 readings) |
| **Acceleration** `A` | Rate over the last 14 days divided by the rate over the prior 14–42 days (needs enough readings) |
| **Rain response** `ΔM_rain` | Change in movement between the last reading before and the first reading after a **heavy-rain day** |
| **Dead band** | Changes smaller than the reader's precision (0.5 mm for MVP) count as zero |

**Heavy rain:** IMD classifies 24-hour rainfall of **64.5–115.5 mm as heavy**, 115.6–204.4 mm as very heavy and **204.5 mm or more as extremely heavy**. Darar uses ≥ 64.5 mm/day as the trigger for a re-reading.

### 6.3 Levels (illustrative defaults)

| Level | Rule (any condition) | Action |
|---|---|---|
| **Stable** (green) | `M < 0.5` and (`R < 0.1` or not enough readings) | Monthly reading reminder |
| **Watch** (yellow) | `M ≥ 0.5` or `R ≥ 0.1` | Weekly reminder; secretary sees it on the dashboard |
| **Amber** (orange) | `M ≥ 1.0`, or `R ≥ 0.25`, or (`Watch` and `ΔM_rain ≥ 0.5`) | Notify the secretary; recommend a structural engineer's visit; reading every 3 days |
| **Red** (red) | `M ≥ 2.0`, or `R ≥ 0.5`, or `A ≥ 2` with `R ≥ 0.25`, or any **critical observation** | Urgent letter to the committee and ward office; recommend an immediate engineer inspection; daily readings |

**Critical observations** (each triggers Red on its own, after confirmation by a second resident or the secretary):
- Visible sagging or bulging of a beam, slab or wall
- Exposed, corroded steel in a **column**
- A new or widening diagonal crack at a beam–column joint
- Doors or windows that suddenly jam, together with new cracking
- Concrete falling from a slab or column (spalling)

**Debounce:** to avoid false alarms caused by reading noise, an escalation to Amber or Red from measurements alone needs **two consecutive readings** meeting the rule, unless it's a critical observation. De-escalation needs three consecutive readings below the threshold.

### 6.4 Separate crack-width check (optional)

If residents also record crack **width** with the printed width card, Darar shows the matching damage category from **BRE Digest 251** (UK Building Research Establishment), which engineers use widely:

| Category | Typical width | Description |
|---|---|---|
| 0 | up to 0.1 mm | Negligible |
| 1 | up to 1 mm | Very slight |
| 2 | up to 5 mm | Slight |
| 3 | 5–15 mm | Moderate |
| 4 | 15–25 mm | Severe |
| 5 | over 25 mm | Very severe |

This is shown **for context only**. It isn't used in the movement score, because width alone doesn't show whether a crack is active.

---

## 7. Escalation, reports and languages

### 7.1 Report contents

1. Building details, gauge location and installation date
2. Current level and the **exact rule that triggered it** (e.g. "Rate 0.31 mm/week over 28 days ≥ 0.25")
3. Movement chart with heavy-rain days marked
4. Baseline photo next to the latest photo
5. Reading table: date, x, y, who confirmed, source (vision model or CV)
6. Recommended next step (from a fixed template for each level)
7. **Disclaimer:** "This is a monitoring record, not a structural assessment. Consult a qualified structural engineer."

### 7.2 What the LLM does and doesn't do

| LLM (Bedrock) does | LLM does not |
|---|---|
| Read the gauge photo into JSON | Decide the risk level |
| Write the letter text in plain language from fixed facts | Invent numbers. All figures are filled in from the database after generation, or checked against it. |
| Adapt tone for residents or officials | Give structural advice beyond the fixed template |

**Implementation:** send Bedrock a JSON "facts" object and a template. Ask for prose only. Then **check that every number in the output appears in the facts object.** If any check fails, fall back to the plain template.

### 7.3 Languages

| Language | Text | Audio |
|---|---|---|
| English | Template + Bedrock | Polly, `en-IN` (e.g. Kajal, neural) |
| Hindi | Bedrock, or Amazon Translate (`hi`) | Polly, `hi-IN` (Kajal neural, or Aditi standard) |
| Marathi | Bedrock, or Amazon Translate (`mr`) | **Polly has no Marathi voice.** Offer the Hindi audio, or text only. |

Check the current Polly voice list for your region before the demo.

### 7.4 Legal and administrative context (verify before citing)

Have a teammate confirm these from primary sources (BMC or Maharashtra government websites) before the finals:
- The provision of the Mumbai Municipal Corporation Act that requires periodic structural audits of older buildings, and the age threshold.
- The BMC's danger categories for buildings (commonly reported as C1: dangerous, evacuate or demolish; C2-A and C2-B: major or minor repairs; C3: minor repairs).
- Which office receives reports of dangerous buildings (ward office building and factories department).

Darar's letters should name the right office for each ward. Keep this in a small config table, not in the LLM prompt.

---

## 8. System architecture

### 8.1 Diagram

```mermaid
flowchart TB
  subgraph Client
    W[React PWA<br/>S3 + CloudFront]
  end
  subgraph API["API layer (ap-south-1)"]
    G[API Gateway<br/>HTTP API]
    L[Lambda: api<br/>Python 3.12, arm64]
  end
  subgraph Data
    S3[(S3: photos<br/>+ reports)]
    D[(DynamoDB<br/>single table)]
  end
  subgraph AI
    B[Bedrock<br/>apac.amazon.nova-lite-v1:0]
    CV[Lambda: cv-reader<br/>container, OpenCV<br/>finals]
    T[Amazon Translate]
    P[Amazon Polly]
  end
  subgraph Jobs
    E[EventBridge Scheduler<br/>daily 09:00 IST]
    R[Lambda: rain-check]
    OM[(Open-Meteo API)]
    N[SNS topic<br/>email alerts]
  end
  W -- presigned PUT --> S3
  W <--> G --> L
  L --> D
  L --> S3
  L --> B
  L --> CV
  L --> T
  L --> P
  E --> R --> OM
  R --> D
  R --> N
  L --> N
```

### 8.2 Component responsibilities

| Component | Responsibility |
|---|---|
| **CloudFront + S3 (web)** | Serves the React PWA over HTTPS. HTTPS is needed for camera access on phones. |
| **API Gateway HTTP API** | Public REST endpoints with CORS. Cheaper and simpler than a REST API. |
| **Lambda `api`** | One router function for all routes. Faster to build tonight; split later if needed. |
| **S3 (photos)** | Private bucket. Uploads and downloads use presigned URLs. Lifecycle rule moves photos to infrequent access after 90 days. |
| **DynamoDB** | Buildings, gauges, readings, alerts and observations in one table with on-demand billing. |
| **Bedrock Nova Lite** | Reads gauges and writes letters. Called through the **APAC cross-region inference profile** from ap-south-1. |
| **Lambda `cv-reader`** (finals) | Deterministic OpenCV reader packaged as a container image. |
| **Translate / Polly** | Multilingual text and audio. |
| **EventBridge Scheduler + Lambda `rain-check`** | Daily rain fetch, reminders after heavy rain, overdue-reading nudges. |
| **SNS** | Email alerts. Real SMS in India requires DLT sender and template registration, so for the hackathon use email plus WhatsApp share links (`https://wa.me/?text=...`). |
| **CloudWatch** | Logs, a dashboard and an alarm on Lambda errors. |

### 8.3 Why these choices

- **Serverless and on-demand:** almost no cost when idle, which suits a social-impact pilot. AWS judges look for cost awareness.
- **Mumbai region:** low latency for Indian users and data stays in India.
- **One Lambda router:** fewer moving parts to deploy before tonight's deadline.
- **Fixed rules, not ML, for risk:** explainable, testable and defensible to an engineer judge.

---

## 9. Data model and API

### 9.1 DynamoDB single-table design

Table `darar`, partition key `pk` (S), sort key `sk` (S), on-demand billing.

| Entity | pk | sk | Key attributes |
|---|---|---|---|
| Building | `BLDG#<buildingId>` | `META` | name, address, lat, lon, ward, yearBuilt, floors, secretaryEmail, lang, createdAt |
| Gauge | `BLDG#<buildingId>` | `GAUGE#<gaugeId>` | location, element (wall / beam-column / slab), installedAt, baselineX, baselineY, baselinePhotoKey, status, level, lastReadingAt, nextDueAt |
| Gauge lookup | `GAUGE#<gaugeId>` | `META` | buildingId (so a QR scan can find the building) |
| Reading | `GAUGE#<gaugeId>` | `READ#<ISO timestamp>` | x, y, machineX, machineY, source (`bedrock`/`cv`/`manual`), confidence, photoKey, confirmedBy (anonymous device ID), flags[] |
| Observation | `GAUGE#<gaugeId>` | `OBS#<ISO timestamp>` | type, confirmedBy[], photoKey |
| Rain | `BLDG#<buildingId>` | `RAIN#<YYYY-MM-DD>` | mm, category |
| Alert | `BLDG#<buildingId>` | `ALERT#<ISO timestamp>` | gaugeId, fromLevel, toLevel, rule, notifiedAt, reportKey |

**Access patterns:**
- Building dashboard: `Query pk = BLDG#id` returns metadata, gauges, rain and alerts.
- Gauge history: `Query pk = GAUGE#id, sk begins_with READ#`.
- QR scan: `GetItem pk = GAUGE#id, sk = META`.
- Daily job: `Scan` filtered to gauges. Fine at hackathon scale. For production, add a GSI on `nextDueAt`.

### 9.2 REST API

| Method | Path | Body / query | Returns |
|---|---|---|---|
| `POST` | `/buildings` | name, address, lat, lon, yearBuilt, floors, secretaryEmail, lang | building |
| `GET` | `/buildings/{id}` | | building, gauges with levels, recent alerts, rain (last 30 days) |
| `POST` | `/buildings/{id}/gauges` | location, element | gauge with QR URL and printable kit link |
| `GET` | `/gauges/{id}` | | gauge, readings, metrics, level, the rule that triggered it |
| `POST` | `/uploads` | gaugeId, contentType | `{ key, url }` presigned PUT, expires in 5 min |
| `POST` | `/gauges/{id}/read` | photoKey | `{ proposal: {x, y, confidence, issues}, readingDraftId }` |
| `POST` | `/gauges/{id}/readings` | readingDraftId, x, y, deviceId | saved reading, new metrics and level, alert if any |
| `POST` | `/gauges/{id}/baseline` | photoKey, x, y | gauge (sets baseline) |
| `POST` | `/gauges/{id}/observations` | type, photoKey?, deviceId | observation |
| `POST` | `/buildings/{id}/report` | lang (`en`/`hi`/`mr`), audience (`committee`/`ward`) | `{ text, pdfUrl?, audioUrl? }` |
| `GET` | `/demo/seed` | | seeds a clearly labelled synthetic building (judges' one-click demo) |

**Auth for the MVP:** readings are open to anyone with the gauge QR URL. The QR is physically inside the building, so having it shows you were there. Setup and report endpoints use a building **admin token** returned at creation and stored on the secretary's device. For production, use **Amazon Cognito**.

---

## 10. AWS build guide, step by step

> Region everywhere: **`ap-south-1` (Mumbai)**. Shell examples use the AWS CLI v2 and the AWS SAM CLI.

### 10.1 Account hygiene (10 min)

1. Sign in. Turn on **MFA for the root user** and stop using root.
2. Create an IAM Identity Center user (or an IAM user for the hackathon) with `AdministratorAccess` for building. Use it for the CLI: `aws configure sso`, or `aws configure` with access keys.
3. **Create a budget alarm:** Billing → Budgets → Create → "Zero spend" or a $5 monthly budget with email alerts.
4. Set the default region:
   ```bash
   aws configure set region ap-south-1
   aws sts get-caller-identity
   ```

### 10.2 Bedrock model access (10 min, do this first)

1. Console → **Amazon Bedrock** → region **Asia Pacific (Mumbai)**.
2. Open the model catalog or Model access. Make sure **Amazon Nova Lite** is enabled; enable it if prompted. Anthropic models need a one-time use-case form.
3. From ap-south-1, call Nova through the **APAC cross-region inference profile**: `apac.amazon.nova-lite-v1:0`. AWS's own `aws-samples/serverless-patterns` repo maps `ap-south-1 → apac.amazon.nova-lite-v1:0`.
4. Smoke test with an image:
   ```bash
   python3 - <<'PY'
   import boto3
   brt = boto3.client("bedrock-runtime", region_name="ap-south-1")
   img = open("gauge.jpg","rb").read()
   r = brt.converse(
       modelId="apac.amazon.nova-lite-v1:0",
       messages=[{"role":"user","content":[
           {"image":{"format":"jpeg","source":{"bytes":img}}},
           {"text":"Describe the red crosshair position on the millimetre grid."}]}],
       inferenceConfig={"maxTokens":200,"temperature":0})
   print(r["output"]["message"]["content"][0]["text"])
   PY
   ```
5. **Alternatives** if Nova Lite misreads the gauge: `apac.amazon.nova-pro-v1:0` (stronger, slower), or an APAC Claude Sonnet inference profile, if enabled. Keep the model ID in an environment variable.
6. **Image limits:** resize to **at most 1600 px on the long edge**, JPEG quality around 85, **before upload** (in the browser). This keeps each request well within Bedrock image limits and cuts latency.

### 10.3 Project layout

```text
darar/
├── template.yaml            # AWS SAM infrastructure
├── backend/
│   ├── app.py               # Lambda router (api)
│   ├── reader_bedrock.py    # gauge reading via Bedrock
│   ├── risk.py              # deterministic risk engine
│   ├── report.py            # letters, translation, Polly
│   ├── rain.py              # Open-Meteo client + heavy-rain logic
│   ├── store.py             # DynamoDB access
│   └── requirements.txt     # (boto3 is in the Lambda runtime)
├── jobs/
│   └── rain_check.py        # scheduled job
├── cv_reader/               # finals: container image with OpenCV
│   ├── Dockerfile
│   └── handler.py
├── tests/
│   ├── test_risk.py
│   └── fixtures/            # gauge photos with known offsets
├── web/                     # React + Vite PWA
└── gauge-kit/
    └── darar-gauge-a4.pdf   # printable plates
```

### 10.4 Infrastructure as code (AWS SAM)

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31
Description: Darar - crack movement monitoring

Parameters:
  ModelId:
    Type: String
    Default: apac.amazon.nova-lite-v1:0
  AlertEmail:
    Type: String

Globals:
  Function:
    Runtime: python3.12
    Architectures: [arm64]
    Timeout: 30
    MemorySize: 512
    Environment:
      Variables:
        TABLE: !Ref Table
        BUCKET: !Ref PhotosBucket
        MODEL_ID: !Ref ModelId
        TOPIC_ARN: !Ref AlertTopic
  HttpApi:
    CorsConfiguration:
      AllowOrigins: ['*']          # tighten to your CloudFront domain after deploy
      AllowMethods: [GET, POST, OPTIONS]
      AllowHeaders: [content-type, x-admin-token]

Resources:
  Table:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - { AttributeName: pk, AttributeType: S }
        - { AttributeName: sk, AttributeType: S }
      KeySchema:
        - { AttributeName: pk, KeyType: HASH }
        - { AttributeName: sk, KeyType: RANGE }
      PointInTimeRecoverySpecification: { PointInTimeRecoveryEnabled: true }

  PhotosBucket:
    Type: AWS::S3::Bucket
    Properties:
      PublicAccessBlockConfiguration:
        BlockPublicAcls: true
        BlockPublicPolicy: true
        IgnorePublicAcls: true
        RestrictPublicBuckets: true
      CorsConfiguration:
        CorsRules:
          - AllowedMethods: [PUT, GET]
            AllowedOrigins: ['*']  # tighten after deploy
            AllowedHeaders: ['*']
            MaxAge: 3000
      LifecycleConfiguration:
        Rules:
          - Id: ia-after-90d
            Status: Enabled
            Transitions:
              - { StorageClass: STANDARD_IA, TransitionInDays: 90 }

  AlertTopic:
    Type: AWS::SNS::Topic
    Properties:
      Subscription:
        - { Protocol: email, Endpoint: !Ref AlertEmail }

  ApiFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: backend/
      Handler: app.handler
      Policies:
        - DynamoDBCrudPolicy: { TableName: !Ref Table }
        - S3CrudPolicy: { BucketName: !Ref PhotosBucket }
        - SNSPublishMessagePolicy: { TopicName: !GetAtt AlertTopic.TopicName }
        - Statement:
            - Effect: Allow
              Action: [bedrock:InvokeModel]
              Resource:
                - !Sub arn:aws:bedrock:${AWS::Region}:${AWS::AccountId}:inference-profile/${ModelId}
                - arn:aws:bedrock:*::foundation-model/amazon.nova-lite-v1:0
            - Effect: Allow
              Action: [polly:SynthesizeSpeech, translate:TranslateText]
              Resource: '*'
      Events:
        Api:
          Type: HttpApi
          Properties: { Path: /{proxy+}, Method: ANY }

  RainCheckFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: backend/
      Handler: rain_check.handler
      Timeout: 120
      Policies:
        - DynamoDBCrudPolicy: { TableName: !Ref Table }
        - SNSPublishMessagePolicy: { TopicName: !GetAtt AlertTopic.TopicName }
      Events:
        Daily:
          Type: ScheduleV2
          Properties:
            ScheduleExpression: cron(0 9 * * ? *)
            ScheduleExpressionTimezone: Asia/Kolkata

Outputs:
  ApiUrl:
    Value: !Sub https://${ServerlessHttpApi}.execute-api.${AWS::Region}.amazonaws.com
  PhotosBucketName:
    Value: !Ref PhotosBucket
```

Put `rain_check.py` in `backend/` (or point `CodeUri` at `jobs/`). If you use a different model, update the foundation-model ARN in the IAM policy.

**Deploy:**
```bash
sam build
sam deploy --guided --region ap-south-1 --stack-name darar \
  --parameter-overrides AlertEmail=you@example.com
# Confirm the SNS subscription email that arrives.
```

### 10.5 Frontend hosting (choose one)

**Option A, Amplify Hosting (fastest):** Console → AWS Amplify → Deploy without Git → drag the zipped `web/dist`. You get an HTTPS URL in about 2 minutes.

**Option B, S3 + CloudFront:**
```bash
cd web && npm run build
aws s3 mb s3://darar-web-<unique> --region ap-south-1
aws s3 sync dist/ s3://darar-web-<unique>/ --delete
# Console → CloudFront → Create distribution → origin = the bucket,
# Origin access = Origin Access Control (OAC), apply the suggested bucket policy,
# default root object = index.html, custom error 403/404 → /index.html (200) for SPA routing.
```

Set `VITE_API_URL` to the `ApiUrl` output before building. After deploy, restrict CORS on the HTTP API and the S3 bucket to the CloudFront or Amplify domain.

### 10.6 Polly and Translate quick checks

```bash
aws translate translate-text --source-language-code en --target-language-code mr \
  --text "The crack has widened by 1.2 mm in three weeks."
aws polly synthesize-speech --engine neural --voice-id Kajal --language-code hi-IN \
  --output-format mp3 --text "दरार तीन हफ्तों में 1.2 मिलीमीटर बढ़ गई है।" out.mp3
```

### 10.7 Observability

- CloudWatch Logs are on by default. Log one JSON line per request with `route`, `gaugeId`, `latencyMs` and `modelLatencyMs`.
- Create a CloudWatch alarm: `Errors > 0` for `ApiFunction` over 5 minutes, sent to the SNS topic.
- Optional: a CloudWatch dashboard with Lambda duration, Bedrock invocation count and DynamoDB consumed capacity. A screenshot of it is good material for the "well-architected" slide.

### 10.8 Cost estimate (pilot: 50 buildings, 4 gauges each, weekly readings)

| Service | Usage per month | Approx. cost |
|---|---|---|
| Bedrock Nova Lite | ~900 readings + ~50 reports; each roughly 1.5k input tokens (image) + 100 output tokens | well under $1 |
| Lambda | ~5k invocations | Free Tier |
| API Gateway HTTP API | ~10k requests | a few cents |
| DynamoDB on-demand | ~20k reads/writes, < 1 GB | Free Tier or cents |
| S3 | ~1 GB of photos | ~$0.03 |
| Polly / Translate | ~50 reports | Free Tier or cents |
| CloudFront | low traffic | Free Tier |
| **Total** | | **Under $2/month**, so roughly ₹3 per building per month |

Check current prices on the AWS pricing pages before quoting them. Nova Lite is listed at around $0.06 per million input tokens in public pricing tables.

### 10.9 Security checklist

- [ ] Photo bucket is private; access only through presigned URLs that expire in 5 minutes
- [ ] Least-privilege IAM, with Bedrock limited to the specific model or profile ARNs
- [ ] CORS restricted to your web domain after the first deploy
- [ ] Admin token checked for setup and report routes; tokens stored as SHA-256 hashes
- [ ] No personal data stored: device IDs are random UUIDs, and residents aren't asked for names
- [ ] API Gateway throttling (e.g. 20 requests/s burst) to prevent abuse
- [ ] Budget alarm active

### 10.10 Teardown after the hackathon

```bash
aws s3 rm s3://<photos-bucket> --recursive
sam delete --stack-name darar --region ap-south-1
```

---

## 11. Code skeletons

### 11.1 `backend/reader_bedrock.py`

```python
import json, os, re
import boto3

s3 = boto3.client("s3")
brt = boto3.client("bedrock-runtime")
MODEL_ID = os.environ.get("MODEL_ID", "apac.amazon.nova-lite-v1:0")
BUCKET = os.environ["BUCKET"]

PROMPT = open(os.path.join(os.path.dirname(__file__), "prompt_read.txt")).read()
ALLOWED_ISSUES = {"glare", "blur", "partial", "angle", "dark", "plates_damaged", "not_a_gauge"}


def _round_half(v):
    return round(float(v) * 2) / 2


def _extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("no JSON in model output")
    return json.loads(match.group(0))


def read_gauge(photo_key: str) -> dict:
    img = s3.get_object(Bucket=BUCKET, Key=photo_key)["Body"].read()
    resp = brt.converse(
        modelId=MODEL_ID,
        messages=[{
            "role": "user",
            "content": [
                {"image": {"format": "jpeg", "source": {"bytes": img}}},
                {"text": PROMPT},
            ],
        }],
        inferenceConfig={"maxTokens": 300, "temperature": 0},
    )
    raw = resp["output"]["message"]["content"][0]["text"]
    data = _extract_json(raw)

    visible = bool(data.get("gauge_visible"))
    x, y = data.get("x_mm"), data.get("y_mm")
    issues = [i for i in data.get("image_issues", []) if i in ALLOWED_ISSUES]
    confidence = data.get("confidence") if data.get("confidence") in {"high", "medium", "low"} else "low"

    if not visible or x is None or y is None:
        return {"ok": False, "issues": issues or ["partial"], "confidence": "low"}

    x, y = _round_half(x), _round_half(y)
    if not (-20 <= x <= 20 and -10 <= y <= 10):
        return {"ok": False, "issues": ["out_of_range"], "confidence": "low"}

    return {
        "ok": confidence != "low",
        "x": x, "y": y,
        "confidence": confidence,
        "issues": issues,
        "gaugeIdText": data.get("gauge_id_text"),
        "modelLatencyMs": resp.get("metrics", {}).get("latencyMs"),
    }
```

### 11.2 `backend/risk.py`

```python
"""Deterministic crack-movement risk engine.

Thresholds are illustrative prototype defaults. A structural engineer must
calibrate them before real-world use.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import hypot

DEAD_BAND_MM = 0.5
HEAVY_RAIN_MM = 64.5  # IMD "heavy rain" lower bound, 24 h

THRESHOLDS = {
    "watch": {"movement": 0.5, "rate": 0.10},
    "amber": {"movement": 1.0, "rate": 0.25, "rain_jump": 0.5},
    "red":   {"movement": 2.0, "rate": 0.50, "accel": 2.0, "accel_min_rate": 0.25},
}
LEVELS = ["stable", "watch", "amber", "red"]


@dataclass
class Reading:
    t: datetime
    x: float
    y: float


def movement(r: Reading, base: Reading) -> float:
    m = hypot(r.x - base.x, r.y - base.y)
    return 0.0 if m < DEAD_BAND_MM else m


def rate_mm_per_week(readings, base, now, days=28):
    pts = [(r.t, movement(r, base)) for r in readings if r.t >= now - timedelta(days=days)]
    if len(pts) < 3:
        return None
    t0 = pts[0][0]
    xs = [(t - t0).total_seconds() / 604800 for t, _ in pts]  # weeks
    ys = [m for _, m in pts]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def acceleration(readings, base, now):
    recent = rate_mm_per_week(readings, base, now, days=14)
    older_set = [r for r in readings if now - timedelta(days=42) <= r.t < now - timedelta(days=14)]
    older = rate_mm_per_week(older_set, base, now - timedelta(days=14), days=28) if older_set else None
    if recent is None or older is None or older <= 0:
        return None
    return recent / older


def rain_jump(readings, base, rain_by_day):
    """Largest movement change across any heavy-rain day."""
    best = 0.0
    heavy_days = [d for d, mm in rain_by_day.items() if mm >= HEAVY_RAIN_MM]
    for d in heavy_days:
        before = [r for r in readings if r.t.date() < d]
        after = [r for r in readings if r.t.date() > d]
        if before and after:
            best = max(best, movement(after[0], base) - movement(before[-1], base))
    return best


def evaluate(readings, base, now, rain_by_day=None, critical_observation=False):
    readings = sorted(readings, key=lambda r: r.t)
    latest = readings[-1] if readings else base
    m = movement(latest, base)
    r = rate_mm_per_week(readings, base, now)
    a = acceleration(readings, base, now)
    rj = rain_jump(readings, base, rain_by_day or {})

    level, rule = "stable", "Movement below 0.5 mm"
    T = THRESHOLDS
    if m >= T["watch"]["movement"] or (r or 0) >= T["watch"]["rate"]:
        level, rule = "watch", f"Movement {m:.1f} mm or rate {r or 0:.2f} mm/week"
    if m >= T["amber"]["movement"] or (r or 0) >= T["amber"]["rate"] or (level == "watch" and rj >= T["amber"]["rain_jump"]):
        level, rule = "amber", f"Movement {m:.1f} mm, rate {r or 0:.2f} mm/week, rain jump {rj:.1f} mm"
    if (m >= T["red"]["movement"] or (r or 0) >= T["red"]["rate"]
            or ((a or 0) >= T["red"]["accel"] and (r or 0) >= T["red"]["accel_min_rate"])):
        level, rule = "red", f"Movement {m:.1f} mm, rate {r or 0:.2f} mm/week, acceleration {a or 0:.1f}x"
    if critical_observation:
        level, rule = "red", "Critical observation confirmed"

    return {"level": level, "rule": rule, "movement": m, "rate": r, "acceleration": a, "rainJump": rj}


def debounced_level(previous_level, last_two_levels, critical_observation=False):
    """Escalate only if the last two evaluations agree, unless there's a critical observation."""
    if critical_observation:
        return "red"
    if len(last_two_levels) < 2:
        return previous_level
    lo = min(last_two_levels, key=LEVELS.index)
    return lo if LEVELS.index(lo) > LEVELS.index(previous_level) else previous_level
```

### 11.3 `tests/test_risk.py` (examples)

```python
from datetime import datetime, timedelta, date
from backend.risk import Reading, evaluate

NOW = datetime(2026, 11, 30, 12)
BASE = Reading(NOW - timedelta(days=42), 0.0, 0.0)

def series(points):
    return [Reading(NOW - timedelta(days=d), x, y) for d, x, y in points]

def test_stable_when_within_dead_band():
    out = evaluate(series([(28, 0, 0), (14, 0.5, 0), (0, 0, 0)]), BASE, NOW)
    assert out["level"] == "stable"

def test_amber_on_one_mm():
    out = evaluate(series([(21, 0.5, 0), (7, 1.0, 0), (0, 1.0, 0.5)]), BASE, NOW)
    assert out["level"] == "amber"

def test_red_on_fast_rate():
    out = evaluate(series([(21, 0.5, 0), (14, 1.0, 0), (7, 1.5, 0), (0, 2.5, 0)]), BASE, NOW)
    assert out["level"] == "red"

def test_rain_jump_escalates_watch_to_amber():
    rain = {(NOW - timedelta(days=10)).date(): 92.0}
    out = evaluate(series([(20, 0.5, 0), (12, 0.5, 0), (8, 1.0, 0)]), BASE, NOW, rain)
    assert out["level"] in {"amber", "red"}

def test_critical_observation_forces_red():
    out = evaluate(series([(0, 0, 0)]), BASE, NOW, critical_observation=True)
    assert out["level"] == "red"
```

### 11.4 `backend/rain.py`

```python
import json, urllib.request

def daily_rain(lat: float, lon: float, past_days: int = 7) -> dict:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}&daily=precipitation_sum"
        f"&past_days={past_days}&forecast_days=1&timezone=Asia%2FKolkata"
    )
    with urllib.request.urlopen(url, timeout=10) as r:
        d = json.load(r)["daily"]
    return {day: (mm or 0.0) for day, mm in zip(d["time"], d["precipitation_sum"])}

def imd_category(mm: float) -> str:
    if mm >= 204.5: return "extremely_heavy"
    if mm >= 115.6: return "very_heavy"
    if mm >= 64.5:  return "heavy"
    return "normal"
```

Open-Meteo needs no API key; the endpoint was checked from Mumbai coordinates on 30 Nov 2026. It's free for non-commercial use, so check its terms before a commercial pilot. For production, consider IMD station data as well.

### 11.5 Presigned upload (in `app.py`)

```python
import uuid, boto3, os
s3 = boto3.client("s3")

def create_upload(gauge_id: str) -> dict:
    key = f"gauges/{gauge_id}/{uuid.uuid4()}.jpg"
    url = s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": os.environ["BUCKET"], "Key": key, "ContentType": "image/jpeg"},
        ExpiresIn=300,
    )
    return {"key": key, "url": url}
```

The browser must send the same `Content-Type: image/jpeg` header with its `PUT`.

### 11.6 Letter generation with number check (in `report.py`)

```python
import json, re, boto3, os
brt = boto3.client("bedrock-runtime")

def write_letter(facts: dict, lang: str, audience: str) -> str:
    prompt = (
        f"Write a short, formal letter in {lang} to the {audience} of a housing society. "
        "Use ONLY these facts. Do not add any numbers, dates or claims that are not in the facts. "
        "Do not give structural engineering advice beyond 'consult a qualified structural engineer'.\n"
        f"FACTS: {json.dumps(facts, ensure_ascii=False)}"
    )
    r = brt.converse(modelId=os.environ["MODEL_ID"],
                     messages=[{"role": "user", "content": [{"text": prompt}]}],
                     inferenceConfig={"maxTokens": 700, "temperature": 0.2})
    text = r["output"]["message"]["content"][0]["text"]

    allowed = set(re.findall(r"\d+(?:\.\d+)?", json.dumps(facts)))
    used = set(re.findall(r"\d+(?:\.\d+)?", text))
    if not used <= allowed:
        return template_letter(facts, lang, audience)  # deterministic fallback
    return text
```

Devanagari digits (०–९) may appear in Hindi or Marathi output. Normalise them to ASCII before the check, or instruct the model to use ASCII digits.

---

## 12. Frontend

React + Vite + Tailwind PWA, mobile-first and usable outdoors (high contrast, large tap targets).

| Route | Screen | Key elements |
|---|---|---|
| `/` | Landing | Problem in one sentence, "Try the demo building" (one click), "Set up your building" |
| `/b/:id` | Building dashboard | Level summary, list of gauges with status chip and sparkline, recent alerts, rainfall strip (30 days), "Generate report" |
| `/b/:id/setup` | Add gauge | Location, element type, print kit, baseline capture |
| `/g/:id` | **Reading (QR target)** | Camera capture with ghost overlay of the previous photo, upload progress, proposed reading with ± steppers, Confirm, observations checklist, status after saving |
| `/g/:id/history` | Gauge detail | Movement chart (x, y and total) with heavy-rain markers, baseline vs latest photo, readings table, the rule behind the current level |
| `/b/:id/report` | Report | Language switch (EN / हिं / मराठी), audience switch, letter preview, audio player, PDF or print, WhatsApp share |
| `/ward` (finals) | Ward map | Buildings coloured by level, sorted by rate |

**Implementation notes:**
- Camera: `<input type="file" accept="image/*" capture="environment">` works on Android and iOS with no extra libraries.
- Resize before upload: draw to a `<canvas>` with the long edge at most 1600 px, then `canvas.toBlob(..., 'image/jpeg', 0.85)`.
- Ghost overlay: show the previous photo at 30% opacity over the live preview, or as a reference thumbnail if the live preview isn't available.
- Charts: Recharts, or a small hand-written SVG line chart.
- i18n: a JSON dictionary for UI strings in EN, HI and MR. Only the reports go through Translate or Bedrock.
- Offline: cache the app shell with a service worker. Queue readings with IndexedDB if the network drops (finals).

---

## 13. Implementation phases

### Phase 0: Round 1 submission tonight (~10 hours)

Times are IST on 30 Nov. Assumes a team of up to 4; roles in brackets: **BE** backend, **FE** frontend, **HW** gauge and demo, **PM** docs and video.

| Time | Task | Owner | Done when |
|---|---|---|---|
| 14:00–14:30 | Confirm registration and submission format on the portal. Create the AWS account guardrails (10.1) and enable Bedrock (10.2). | PM, BE | Smoke test returns text |
| 14:00–15:00 | Design and print the gauge (4.2) on OHP film. Install 2 gauges: one on a real hostel crack, one on a "test board" (two pieces of cardboard taped across a gap you can move). | HW | Plates slide freely; crosshair at 0,0 |
| 14:30–16:30 | `sam init`, `template.yaml`, DynamoDB, S3, `app.py` router: `/uploads`, `/gauges/{id}/read`, `/gauges/{id}/readings`, `/gauges/{id}`, `/buildings/{id}` | BE | `sam deploy` works; curl tests pass |
| 14:30–17:30 | Frontend: reading page (`/g/:id`), gauge history with chart, building dashboard | FE | Works locally against the deployed API |
| 15:00–16:00 | Shoot 30 test photos on the test board at known offsets (0, 0.5, 1, 1.5, 2, 3 mm) using a ruler | HW | Labelled fixtures folder |
| 16:30–17:30 | `risk.py` + tests; plug into the readings endpoint | BE | `pytest` green |
| 17:30–18:30 | Tune the Bedrock prompt on the fixtures; record mean absolute error | BE, HW | MAE number in the README |
| 18:30–19:30 | Reports: facts → Bedrock letter → number check → Translate (mr) → Polly (hi). SNS email on Amber/Red. | BE | Letter and MP3 for the demo building |
| 18:30–19:30 | `/demo/seed` synthetic building (6 weeks of readings plus a 92 mm rain day), clearly labelled "synthetic demo data" | FE, BE | One-click demo works |
| 19:30–20:30 | Deploy frontend (Amplify or CloudFront). End-to-end test on two phones. Fix CORS. | FE | Live URL works on mobile data |
| 19:30–20:30 | `rain_check` scheduled job (can be a manual trigger for the demo) | BE | Heavy-rain day triggers a reminder email |
| 20:30–22:00 | Record the demo video (script in 15.1); edit to under 3 minutes | PM, HW | MP4 exported |
| 20:30–22:30 | README: problem, case studies, architecture diagram, AWS services and why, accuracy result, limitations, how to run | PM | README pushed |
| 22:30–23:30 | Buffer: fix bugs, re-deploy, final mobile check | All | |
| **Before 23:30** | **Submit.** Don't wait until 23:59. | PM | Confirmation received |

**If you fall behind, cut in this order:** ward view, then rain job (seed rain data instead), then Polly audio, then Marathi (keep Hindi and English), then SNS (show the letter in the UI). **Never cut:** the live reading flow, the risk rules, the deployed URL or the video.

### Phase 1: Finals preparation, 1 to 16 December

| Week | Goals |
|---|---|
| **1–4 Dec** | **Accuracy study:** 200+ photos across 3 phones, lighting conditions and angles. Report MAE and 95th-percentile error for the Bedrock reader. Build the **OpenCV reader** (5.3) as a Lambda container and compare. |
| **5–8 Dec** | **Expert review:** show the rules to an IIT Bombay civil engineering professor or a practising structural engineer. Record their changes to the thresholds and get a quote you can use, with permission. Verify the legal context (7.4). |
| **5–10 Dec** | **Field pilot:** install gauges in 1–3 real old buildings (hostel, staff quarters, a willing housing society). Collect at least 10 days of real readings. Even "stable" is valuable data. |
| **9–12 Dec** | **Hardening:** Cognito for secretaries, offline queue, CloudWatch dashboard and alarms, throttling, CORS lockdown, cost dashboard. Optional ward map. |
| **13–16 Dec** | **Pitch:** 5-minute deck, live demo with a physical gauge on a test board, backup video, judge Q&A rehearsal (15.3). |

### Phase 2: After the hackathon (pilot to product)

- **Hardware option:** an ESP32 + displacement sensor (LVDT or linear potentiometer) streaming to **AWS IoT Core** for buildings in the Red category. Projects like `StructSense` show the sensing side; Darar adds the workflow.
- **Engineer portal:** engineers subscribe to buildings, annotate readings and sign off on de-escalation.
- **Ward integration:** CSV or API export into ward inspection planning. Pilot with one BMC ward.
- **Data:** with consent, an anonymised dataset of crack movement against rainfall in Indian buildings. That's useful research in its own right.

---

## 14. Testing and validation

### 14.1 Reader accuracy protocol

1. Build a **test board**: two rigid boards with a gap between them. Fix Plate A to one board and Plate B to the other. Use a steel ruler (or vernier calipers, if available) to set known offsets.
2. Set offsets: x ∈ {0, 0.5, 1, 1.5, 2, 3, 5} mm and y ∈ {0, 0.5, 1} mm.
3. For each offset, take photos with 3 phones × 3 lighting conditions (daylight, tube light, dim) × 2 angles (straight on, about 20° tilt).
4. Run both readers. Report:
   - **MAE** (mean absolute error) in mm, for x and y separately
   - **95th-percentile error**
   - **Retake rate** (share of photos rejected as low quality)
5. **Acceptance target:** MAE ≤ 0.5 mm for the MVP reader and ≤ 0.25 mm for the CV reader. If a target is missed, say so in the pitch and explain how the debounce rule and human confirmation make up for it.

### 14.2 Rule tests

- Unit tests for every threshold boundary (just below and just above)
- Debounce: a single spike doesn't escalate; two consecutive readings do
- Rain jump: a heavy-rain day with movement on either side
- Too few readings: no rate is computed and the rules still work

### 14.3 End-to-end tests

- QR scan → reading → confirm → level change → SNS email arrives
- Report in all three languages; the number check passes
- Mobile: Android Chrome and iOS Safari, on 4G
- Failure paths: blurred photo, wrong gauge, Bedrock timeout (show a manual entry fallback)

---

## 15. Demo video and finals pitch

### 15.1 Demo video script (2:45)

| Time | Visual | Voice-over |
|---|---|---|
| 0:00–0:20 | Headlines: Kurla 2022, Sadaf Manzil 2005 | "In 2022 a building in Kurla collapsed, killing 19. It had been on and off the dangerous list for years, with two audits that disagreed. In 2005, Sadaf Manzil passed an inspection three days before it fell. Inspections show one day. Nobody measures whether the cracks are moving." |
| 0:20–0:35 | Existing crack-detection repos | "There are hundreds of crack-detection models. But every old building already knows it has cracks. The question is whether they're moving." |
| 0:35–1:05 | Hands installing the gauge; close-up of grid and crosshair | "Darar uses a tell-tale gauge, an engineering instrument that costs a few hundred rupees, or our printable version. Any resident scans the QR code..." |
| 1:05–1:35 | Phone: photo → "x +1.5, y +0.5, Confirm" | "...takes a photo, and Amazon Bedrock reads the crosshair to half a millimetre. The resident confirms it, so no reading is saved unchecked." |
| 1:35–2:05 | Chart: six weeks, a 92 mm rain day, the jump, Amber → Red, with the triggering rule shown | "Fixed, testable rules (not AI) track movement, rate and acceleration, and link them to monsoon rainfall. Here the crack widened after heavy rain and is accelerating. Red." |
| 2:05–2:30 | Marathi letter, Hindi audio playing, email arriving | "Darar writes the evidence letter in Marathi, Hindi or English for the society and ward office, every number checked against the data." |
| 2:30–2:45 | Architecture diagram and cost | "Serverless in AWS Mumbai: Lambda, DynamoDB, S3, Bedrock, Polly and Translate, for under ₹3 per building per month. Darar. From annual inspections to weekly measurements." |

### 15.2 Finals deck outline (5 minutes)

1. **Hook:** a photo of the Kurla collapse and the line "Two audits disagreed. Nobody measured movement."
2. **The gap:** inspections are snapshots, cracks change over time, and nobody keeps the record.
3. **Insight:** don't detect cracks, measure their movement, with a cheap gauge.
4. **Live demo:** a physical gauge on a test board. A judge slides it 1 mm, and the reading and level update live.
5. **Accuracy:** the MAE results from 14.1.
6. **Architecture and cost:** the AWS diagram.
7. **Validation:** a quote from the structural engineer and the field pilot data.
8. **Scale:** housing societies → wards → MHADA cessed buildings → other cities.
9. **Ask:** pilot with one ward.

### 15.3 Judge Q&A preparation

| Likely question | Answer |
|---|---|
| "How is this different from crack-detection apps?" | They classify a single photo. We measure movement over time with a physical gauge, so accuracy comes from the instrument rather than the model. We found no public repo that does this. |
| "How accurate is it?" | Give the measured MAE and the 95th-percentile error. Errors are limited by the dead band, human confirmation and the two-reading debounce. |
| "Who decides the thresholds? Isn't that dangerous?" | They're prototype defaults reviewed by [engineer name]. The rules are in code with unit tests, and the app never declares a building safe. It only escalates to an engineer. |
| "What if residents don't take readings?" | Overdue nudges, rain-triggered reminders, a 20-second flow with no app install, and the secretary dashboard showing overdue gauges. |
| "What if someone fakes a reading?" | Photo evidence for every reading, duplicate-photo detection, a second confirmation before escalating on big jumps, and comparison with the installation photo. |
| "Liability?" | Darar is a monitoring record, like a logbook. A clear disclaimer appears on every screen and report. Decisions stay with qualified engineers and authorities. |
| "Why AWS? Why Bedrock?" | Serverless keeps idle cost near zero for an NGO-scale pilot. Bedrock gives multimodal reading plus Indian-language text without our own GPU. Mumbai region keeps data in India. |
| "Why not IoT sensors?" | They cost more per point, need power and connectivity, and can be stolen. Gauges cost little, and IoT is our upgrade path for Red buildings. |
| "Business model?" | See section 17. |

---

## 16. Risks, ethics and liability

| Risk | Mitigation |
|---|---|
| **False reassurance:** "Darar says stable, so it's safe" | Never use the word "safe". "Stable" means *no measured movement at this gauge*. Disclaimers appear on every screen and report. |
| **False alarm causes panic** | Debounce, two-person confirmation for critical observations, and wording that recommends an inspection, not an evacuation. Only engineers and authorities make evacuation decisions. |
| **Misread gauge** | Human confirmation, the dead band, retake prompts and the CV cross-check (finals) |
| **Gauge tampering, e.g. by an owner who opposes redevelopment** | Installation photo, a photo for every reading, and anomaly flags. The secretary is alerted to a damaged gauge. |
| **Thresholds not engineering-validated** | Clearly labelled; reviewed by an expert before the finals; configurable per building by an engineer |
| **Privacy** | No names collected; device IDs are random; photos show walls only (the app asks users not to photograph people); data stays in ap-south-1 |
| **Data could affect property values** | Building data is private to the society by default. Ward sharing happens only through the society's own escalation or with consent. |
| **Bedrock unavailable or slow** | Manual entry fallback, with the reading marked `source=manual` |

---

## 17. Impact and business model

**Impact metrics to track:** gauges installed, readings per gauge per month, median time from Amber to engineer visit, buildings escalated, and engineer-confirmed true positives.

**Models (pick one for the pitch):**
1. **Free for residents, paid kits:** gauge kits sold at cost (₹300–₹1,000), with the app free.
2. **Society subscription:** a small monthly fee per building for reports, engineer sharing and alerts. Cloud cost is about ₹3 per building per month.
3. **Government or institutional:** per-ward dashboards for municipal corporations, MHADA's repair boards, PWD hostels and staff quarters.
4. **Partners:** structural-audit firms use Darar data between their annual audits; insurers offer lower premiums to monitored buildings.

---

## 18. Submission checklist

- [ ] Team registration confirmed on Unstop or the Techfest portal
- [ ] **Live URL** (CloudFront or Amplify) works on mobile data, with no login needed for the demo building
- [ ] **Demo video under 3 minutes** (unlisted YouTube or Drive with public access)
- [ ] **AWS Builder Center alias** for each member, if required
- [ ] GitHub repo: README with problem, case studies, architecture diagram, list of AWS services and why each is used, accuracy results, limitations and run instructions
- [ ] Idea brief and build summary, if required (reuse sections 1, 3, 8 and 13 of this document)
- [ ] Synthetic demo data clearly labelled
- [ ] Disclaimers visible in the app
- [ ] Budget alarm on; nothing publicly exposed except the web app and API
- [ ] Submitted before 23:30 IST, and the confirmation screenshot saved

---

## 19. References

**Case studies (Wikipedia; check primary news sources before the finals)**
- 2022 Mumbai building collapse (Kurla): https://en.wikipedia.org/wiki/2022_Mumbai_building_collapse (includes NCRB 2018–2022 national figures)
- Sadaf Manzil (2005): https://en.wikipedia.org/wiki/Sadaf_Manzil
- 2013 Mumbai building collapse (Mazagaon): https://en.wikipedia.org/wiki/2013_Mumbai_building_collapse
- 2013 Thane building collapse (Mumbra): https://en.wikipedia.org/wiki/2013_Thane_building_collapse
- Tariq Garden collapse, Mahad (2020): https://en.wikipedia.org/wiki/Tariq_Garden_collapse
- 2021 Mumbai landslide (also notes the 2020 Bhiwandi collapse): https://en.wikipedia.org/wiki/2021_Mumbai_landslide
- Surfside condominium collapse (2021) and NIST findings: https://en.wikipedia.org/wiki/Surfside_condominium_collapse
- Sampoong Department Store collapse (1995): https://en.wikipedia.org/wiki/Sampoong_Department_Store_collapse
- Rana Plaza collapse (2013): https://en.wikipedia.org/wiki/Rana_Plaza_collapse

**Engineering references**
- BRE Digest 251, *Assessment of damage in low-rise buildings* (crack width damage categories)
- India Meteorological Department rainfall intensity categories (heavy ≥ 64.5 mm/24 h)
- OpenCV ArUco marker detection: https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html

**AWS**
- Bedrock Converse API: https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html
- Bedrock cross-region inference profiles: https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html
- `aws-samples/serverless-patterns`, ap-south-1 → `apac.amazon.nova-lite-v1:0` mapping: https://github.com/aws-samples/serverless-patterns
- AWS SAM `ScheduleV2` event: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-property-function-schedulev2.html
- Amazon Polly voices: https://docs.aws.amazon.com/polly/latest/dg/available-voices.html
- Amazon Translate languages: https://docs.aws.amazon.com/translate/latest/dg/what-is-languages.html

**Data**
- Open-Meteo forecast API (no key): https://open-meteo.com/en/docs

**Prior work reviewed (GitHub)**
- `alexwcheng/crack-detection`, `cilab-ufersa/crack_detection_app`, `EPFL-IMOS/crack-explanations`, `RayyanFLodhi/vision-based-crack-growth-monitoring`, `lome-inegi/crack-monitor`, `sundaresanv2004/StructSense`, `code4romania/seismic-risc`
- Campus to Cloud entries reviewed for patterns: `RohitSutar1823/claimkavach-irdai-auditor`, `EnnisSuganthan/adhikar` (PRAMAAN), `Anish1302D/GWDF` (WellCast), `manishraje28/MissedCall_Cloud`, `afreenorbit/kindred-aws-techfest`, `Gautam-0999/ghostprint`

---

*Darar is a monitoring and escalation tool. It does not provide structural assessments and never declares a building safe. Always consult a qualified structural engineer.*
