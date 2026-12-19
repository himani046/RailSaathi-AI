# RailSaathi — Accessible railway journey assistant

**Project:** AWS Winter Hacks 2026. RailSaathi focuses on the journey after booking: finding the right coach, hearing announcements in a preferred language, choosing a step-free boarding path and requesting passenger assistance.

## Working prototype features
- Coach-to-platform-zone mapping for a sample eight-coach train.
- Dijkstra shortest route planning on a small demonstration station graph; step-free mode excludes stairs.
- Journey registration with coach, seat, language and accessibility preference.
- English/Hindi grounded rule-based travel guidance, browser voice input where supported, browser speech output and sample translated announcements.
- Winter-fog delay and platform-change scenarios.
- Medical, mobility, lost passenger and general assistance request flow.
- Operator dashboard that acknowledges, arranges assistance and resolves demo requests.
- SQLite persistence, automated backend tests and CI build checks.
- Responsive mobile-first interface.

## Important limitations
All route distances, coach layouts, train numbers, platform assignments and delays are **illustrative**, not verified live railway data. The app has no IRCTC/NTES integration. The SOS workflow is **not connected to railway staff or medical responders**. For real railway assistance contact staff or call 139; for immediate emergency help in India call 112. Do not put real sensitive medical or passenger data into this prototype. There is no operator authentication.

The AI assistant is currently rule-based, **not** an LLM. AWS Bedrock, Transcribe, Translate, Polly, DynamoDB, S3 and SNS remain proposed integrations; do not claim these are deployed. Browser speech is used in this MVP.

## Run locally
Requires Python 3.10+ and Node 20+.

```bash
git clone https://github.com/himani046/RailSaathi-AI.git
cd RailSaathi-AI
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload --port 8000
```

In a second terminal:
```bash
cd frontend
npm install
npm run dev
```

Visit http://localhost:5173 (API docs at http://localhost:8000/docs).

## Demonstration
Register a B2 journey, toggle the accessible route, change the sample platform from 3 to 5, add a 60-minute fog delay, ask the assistant where to board, play a Hindi announcement, create a *fictional* medical incident and process it from the operator panel.

## Development diary
See [19 December 2026](docs/daily-reports/2026-12-19.md).

## Next steps
Validate real station layouts and coach data; add a source-backed provider; integrate AWS services with proper IAM access; implement operator authentication, consent, privacy and accessibility user testing before any pilot.
