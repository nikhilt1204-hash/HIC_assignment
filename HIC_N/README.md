# OpenStack VM Lifecycle Management API

A proof-of-concept REST API for managing OpenStack virtual machine lifecycle operations, built with **FastAPI** and Python.

The API simulates a realistic OpenStack Nova backend with a state machine that governs VM transitions (create, start, stop, reboot, resize, snapshot, delete), pre-seeded flavors and images, and background provisioning.

## Quick Start

### Prerequisites

- Python 3.12+
- (Optional) Docker

### Local Setup

```bash
# Clone and enter the project
git clone <repo-url> && cd HIC_N

# Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Start the server
make run
```

The API is now available at **http://localhost:8000**.

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Docker

```bash
# Build and run
make docker-build
make docker-run

# Or with docker compose
docker compose up --build
```

## API Reference

### Health

```bash
curl http://localhost:8000/health
```

### Create a VM

```bash
curl -X POST http://localhost:8000/api/v1/vms \
  -H "Content-Type: application/json" \
  -d '{"name": "web-server", "flavor_id": "fl-2", "image_id": "img-1"}'
```

The VM starts in `BUILD` state and transitions to `ACTIVE` automatically after ~2 seconds.

### List VMs

```bash
# All VMs
curl http://localhost:8000/api/v1/vms

# Filter by status
curl "http://localhost:8000/api/v1/vms?status=ACTIVE"

# Paginate
curl "http://localhost:8000/api/v1/vms?limit=10&offset=0"
```

### Get VM Details

```bash
curl http://localhost:8000/api/v1/vms/{vm_id}
```

### Lifecycle Actions

```bash
# Stop a running VM
curl -X POST http://localhost:8000/api/v1/vms/{vm_id}/actions/stop

# Start a stopped VM
curl -X POST http://localhost:8000/api/v1/vms/{vm_id}/actions/start

# Reboot (soft or hard)
curl -X POST http://localhost:8000/api/v1/vms/{vm_id}/actions/reboot \
  -H "Content-Type: application/json" \
  -d '{"type": "HARD"}'

# Resize to a new flavor
curl -X POST http://localhost:8000/api/v1/vms/{vm_id}/actions/resize \
  -H "Content-Type: application/json" \
  -d '{"flavor_id": "fl-3"}'

# Confirm resize (after VM reaches VERIFY_RESIZE state)
curl -X POST http://localhost:8000/api/v1/vms/{vm_id}/actions/confirm_resize

# Take a snapshot
curl -X POST http://localhost:8000/api/v1/vms/{vm_id}/actions/snapshot \
  -H "Content-Type: application/json" \
  -d '{"name": "before-upgrade"}'
```

### Delete a VM

```bash
curl -X DELETE http://localhost:8000/api/v1/vms/{vm_id}
```

### Reference Data

```bash
# List flavors (m1.tiny, m1.small, m1.medium, m1.large)
curl http://localhost:8000/api/v1/flavors

# List images (Ubuntu, CentOS, Debian)
curl http://localhost:8000/api/v1/images

# List snapshots for a VM
curl http://localhost:8000/api/v1/vms/{vm_id}/snapshots
```

## Testing

```bash
# Run all tests
make test

# Lint
make lint

# Type check
make typecheck
```

The test suite includes 48 tests across three layers (store, service, endpoints) with **98% code coverage**.

## Tech Stack

| Component | Choice | Why |
|-----------|--------|-----|
| Framework | FastAPI | Auto-generated OpenAPI docs, native async, Pydantic validation, high performance |
| Validation | Pydantic v2 | Type-safe request/response models with automatic JSON schema generation |
| Testing | pytest + TestClient | Industry standard, fixtures for clean test isolation, built-in coverage |
| Linting | ruff | Fast, replaces flake8 + isort + black in a single tool |
| Typing | mypy | Static type checking for catching bugs before runtime |
| CI | GitHub Actions | Native GitHub integration, free for public repos |

## Project Structure

```
├── app/
│   ├── main.py                    # FastAPI application entry point
│   ├── config.py                  # Configuration via environment variables
│   ├── exceptions.py              # Custom exceptions and error handlers
│   ├── models/                    # Pydantic models
│   │   ├── vm.py                  # VM, state machine, request/response schemas
│   │   ├── flavor.py              # Flavor model + pre-seeded data
│   │   └── image.py               # Image model + pre-seeded data
│   ├── api/v1/                    # Versioned API endpoints
│   │   ├── router.py              # V1 router aggregation
│   │   ├── vms.py                 # VM CRUD + lifecycle action endpoints
│   │   ├── flavors.py             # Flavor listing endpoint
│   │   └── images.py              # Image listing endpoint
│   ├── services/                  # Business logic layer
│   │   ├── vm_service.py          # VM service orchestration
│   │   └── openstack_client.py    # Mock OpenStack Nova client
│   └── store/
│       └── memory_store.py        # Thread-safe in-memory data store
├── tests/                         # pytest test suite
├── Dockerfile                     # Multi-stage container build
├── docker-compose.yml             # Single-command local deployment
├── Makefile                       # Developer workflow shortcuts
├── ARCHITECTURE.md                # Design decisions and system architecture
└── ROADMAP.md                     # Future development backlog
```

## Documentation

- **[ARCHITECTURE.md](ARCHITECTURE.md)** -- System design, state machine, design trade-offs, production evolution path
- **[ROADMAP.md](ROADMAP.md)** -- Phased backlog for future development beyond this prototype
