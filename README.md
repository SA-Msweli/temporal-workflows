# Temporal Order Processing Workflow

A comprehensive demonstration of Temporal workflows for order processing with ZAR currency, showing integration between multiple systems with failure simulation and retry mechanisms.

## Quick Start

**1. Start Everything:**

```bash
docker-compose up -d
```

**2. Run Demo:**

```bash
python src/client.py
```

**That's it!** You should see order processing with ZAR currency and failure simulations.

## Project Structure

```
temporal-workflows/
├── src/
│   ├── workflows.py         # Main workflow definition
│   ├── activities.py        # Workflow activities (API calls)
│   ├── worker.py            # Temporal worker
│   ├── client.py            # Main client application
│   ├── models.py            # Pydantic data models
│   ├── system1_api.py       # Order management API
│   ├── system2_api.py       # Inventory management API
│   ├── http_client.py       # HTTP client utilities
│   └── config.py            # Configuration management
├── docker-compose.yml       # Multi-container orchestration
├── Dockerfile               # Container build configuration
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## Alternative Setup Methods

### Method 1: Full Docker (Recommended for Demos)

```bash
docker-compose up -d    # Starts everything
python src/client.py    # Run the demo
```

### Method 2: Local Development

```bash
# Start infrastructure only
docker-compose up temporal temporal-web postgresql system1-api system2-api -d

# Run worker locally (in one terminal)
python src/worker.py

# Run client (in another terminal)
python src/client.py
```

### Method 3: Step-by-Step Manual Setup

```bash
# 1. Start infrastructure
docker-compose up temporal postgresql -d

# 2. Start APIs
python src/system1_api.py &
python src/system2_api.py &

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start worker
python src/worker.py

# 5. Run demo
python src/client.py
```

## ZAR Currency System

All prices are in South African Rand (ZAR):

- Premium Widget: R499.99
- Magic Gadget: R1299.99
- Smart Device: R3999.99
- Sample Order Total: R6299.96

## Failure Simulation

The system demonstrates Temporal's retry mechanisms:

- **System 1**: Fails on first attempt, retries after 10 seconds
- **System 2**: Fails on first attempt, retries after 5 seconds
- **System 3**: Runs successfully without failures

## Health Checks

**Service Status:**

- Temporal Server: http://localhost:7233
- Temporal Web UI: http://localhost:8233
- System 1 API: http://localhost:8001/health
- System 2 API: http://localhost:8002/health

## Testing

**Run the client to see the complete workflow:**

```bash
python src/client.py
```

**Expected output includes:**

- Order creation with ZAR pricing
- System 1 failure simulation and retry
- Stock validation in System 2
- System 2 failure simulation and retry
- Inventory synchronization
- Complete workflow success with confirmation IDs

## Troubleshooting

**If services aren't ready:**

```bash
# Check all containers are running
docker-compose ps

# Check service health
curl http://localhost:8001/health
curl http://localhost:8002/health

# Restart if needed
docker-compose down && docker-compose up -d
```

**For development:**

```bash
# Install dependencies
pip install -r requirements.txt

# Run components separately
python src/worker.py     # In one terminal
python src/client.py     # In another terminal
```

## Key Features

- **Professional Temporal Workflows** - Complete 4-step order processing
- **ZAR Currency Support** - South African Rand formatting throughout
- **Failure Simulation** - Controlled failures with retry mechanisms
- **Multi-System Integration** - Order management + inventory systems
- **Comprehensive Monitoring** - Health checks and detailed logging
- **Docker Support** - Complete containerized setup
- **Pydantic v2 Compatible** - Modern data validation and serialization

## Temporal Web UI

Access the Temporal Web UI at: http://localhost:8233

View your workflow executions, retry attempts, and complete execution history.
