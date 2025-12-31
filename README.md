# Google ADK Fraud Detection Voice Agent

A multi-agent fraud detection system using Google ADK with Gemini Live API for real-time voice conversations.

## Features

- **Real-time Voice Conversations**: BiDi audio streaming with Gemini Live API
- **UK English Voice**: Natural British accent for all agent responses
- **Multi-Agent Architecture**:
  - Customer Verification Agent - Validates caller identity
  - Transaction Verification Agent - Determines if transaction is genuine or fraud
  - Scam Detection Agent - Checks for known scam patterns and merchants
- **Automated Actions**:
  - Unblock card (for genuine transactions)
  - Raise fraud case + cancel card + issue new card (for fraud)

## Setup

1. Create a virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:
```bash
pip install -e .
```

3. Set up Google Cloud authentication:
```bash
# Login to Google Cloud
gcloud auth login

# Set up Application Default Credentials
gcloud auth application-default login

# Set your project
gcloud config set project greyhounds-ai
```

4. Configure the environment:
```bash
cp .env.example .env
# Edit .env with your project details:
# GOOGLE_CLOUD_PROJECT=greyhounds-ai
# GOOGLE_CLOUD_LOCATION=us-central1
```

5. Run the application:
```bash
python -m uvicorn fraud_agent.main:app --reload --port 8080
```

6. Open the frontend:
```
http://localhost:8080
```

## Environment Variables

- `GOOGLE_CLOUD_PROJECT`: Your Google Cloud project ID (required)
- `GOOGLE_CLOUD_LOCATION`: Vertex AI location (default: us-central1)

## Project Structure

```
fraud_agent/
├── __init__.py
├── main.py                 # FastAPI app with WebSocket endpoints
├── agents/
│   ├── __init__.py
│   ├── root_agent.py       # Main orchestrator agent
│   ├── verification_agent.py
│   ├── transaction_agent.py
│   └── scam_detection_agent.py
├── tools/
│   ├── __init__.py
│   ├── card_actions.py     # Card management tools
│   └── mock_data.py        # Mock customer/transaction data
└── frontend/
    └── index.html          # Web UI for voice conversations
```

## Usage

1. Click "Start Call" to begin a voice conversation
2. The agent will greet you and begin the fraud verification process
3. Answer the agent's questions about:
   - Your identity (name, date of birth, security questions)
   - The flagged transaction details
   - Any suspicious circumstances
4. Based on your responses, the agent will either:
   - Unblock your card if the transaction is verified as genuine
   - Raise a fraud case and issue a new card if fraud is confirmed

