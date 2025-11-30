# ⚡ Distributed Flash-Sale Engine

A high-concurrency ticket reservation system designed to handle **10k+ requests/second** with **Zero Double-Bookings**.

---

## 🚀 The Engineering Challenge

In high-demand events (e.g., Taylor Swift concerts, Black Friday sales), thousands of users attempt to purchase the exact same inventory item simultaneously. Standard database transactions fail under this load due to **row-locking contention**, leading to slow response times and potential "overselling" (race conditions).

This project implements a **multi-layer locking strategy** to solve the **"Thundering Herd"** problem:

1. **Fail Fast**: Reject 99% of invalid traffic in <10ms using in-memory distributed locks (Redis).
2. **Strong Consistency**: Guarantee ACID compliance for the final 1% using Optimistic Concurrency Control (Postgres Versioning).

---

## 🏗️ System Architecture

The system uses a **Two-Phase Locking Mechanism** to protect the database from write-heavy traffic spikes.
```mermaid
graph TD
    User[User Swarm 15k RPS] -->|HTTP POST| LB[FastAPI Load Balancer]
    
    LB -->|1. Acquire Lock SET NX| Redis[Redis Cluster]
    Redis -->|409 Conflict| LB
    Redis -->|200 OK| LB
    
    LB -->|2. Commit Transaction| DB[(PostgreSQL)]
    DB -->|Optimistic Lock Check| DB
    
    style Redis fill:#ff9900,stroke:#333,stroke-width:2px
    style DB fill:#336791,stroke:#333,stroke-width:2px
```

### Key Design Decisions

| Component | Decision | Rationale |
|-----------|----------|-----------|
| **Locking Strategy** | Optimistic Locking | Pessimistic locking (`SELECT FOR UPDATE`) causes deadlocks at high scale. Versioning allows high read throughput without blocking. |
| **Distributed Lock** | Redis (`SET NX`) | Acts as a "gatekeeper" to offload the database. Reduced DB write attempts by **99.994%** during load tests. |
| **Isolation Level** | Read Committed | Sufficient for the Booking table since the Seat version check handles the consistency explicitly. |

---

## 💻 Visual Dashboard

I built a **real-time React dashboard** to visually demonstrate the concurrency logic.

- 🟢 **Green Seats**: Available.
- 🟠 **Orange Seats**: Locked in Redis (TTL 10 mins).
- 🔴 **Red Seats**: Permanently Booked in Postgres.

The dashboard polls the backend to merge the **Postgres Truth** with the **Redis Cache State**, giving a real-time view of the "Hold" status before it hits the database.

---

## 📊 Performance Metrics

Load tested using **Locust** with **1,000 concurrent users** contending for a single seat.

### The "Traffic Funnel"

The architecture successfully protected the database from the traffic spike.

- **Total Requests**: 16,766
- **Filtered by Redis**: 16,765 (409 Conflict)
- **Hit Database**: 1
- **Double Bookings**: 0 (100% Data Integrity)

| Metric | Result |
|--------|--------|
| **Throughput** | ~560 RPS (Single Node) |
| **P99 Latency** | 90ms |
| **Error Rate** | 0% (5xx Errors) |

---

## 🛠️ How to Run

### Prerequisites

- Docker & Docker Compose

### 1. Start the Backend
```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`.

### 2. Initialize the Database

Populate the database with dummy events and 100 seats.
```bash
docker-compose exec web python -m app.initial_data
```

### 3. Open the Dashboard

Simply double-click the `index.html` file in the root directory. No `node_modules` installation required.

### 4. Run the Stress Test

Simulate 1,000 users fighting for Seat #5.
```bash
docker-compose exec web locust -f scripts/locustfile.py --headless -u 1000 -r 50 --run-time 30s --host http://localhost:8000
```

---

## 📝 License

MIT License - Feel free to use this project for learning and production systems.

---

## 🤝 Contributing

Pull requests are welcome! For major changes, please open an issue first to discuss what you would like to change.