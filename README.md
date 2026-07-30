## Prerequisites
Before you begin, ensure you have the following installed on your machine:

- **Docker Desktop** (or any Docker runtime) – [Download here](https://www.docker.com/products/docker-desktop/)
- **Python 3.9 or higher** – [Download here](https://www.python.org/downloads/)
- **Git** (optional, if you are cloning this repository)

An API key for accesing FRED must be created. Last checked, the following website can be used for creating a free API key: [FRED API](https://fred.stlouisfed.org/docs/api/api_key.html)

---

## Quick Start Guide

### 1. Clone the Repository (or download the files)
```bash
git clone https://github.com/DanielHinnigan/Macro-Driven-Bond-Allocation-Framework.git
cd MarketRegimeSystematic
```

### 2. Set up a Python Virtual Environment & Install Python Dependencies
Virtual environment is set up using uv.
```bash
uv sync
``` 

### 3. Launch TimescaleDB Database
We use Docker to run the database. The command below maps the container to your local port 5433 to avoid conflicts with any existing local PostgreSQL installations.

Open a new terminal (or Command Prompt) and run:
```bash
docker run -d --name timescaledb -p 5433:5432 -e POSTGRES_PASSWORD=mysecretpassword timescale/timescaledb:latest-pg16
``` 
**Verification**: Run ```docker ps``` to verify