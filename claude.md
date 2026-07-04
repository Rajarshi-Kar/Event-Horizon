# EventHorizon

You are helping build EventHorizon, a production-inspired distributed event streaming platform similar to Apache Kafka.

This is NOT a toy implementation.

Every feature should resemble how real Kafka works while remaining feasible for a solo engineer.

Primary goals:

- Learn distributed systems
- Learn replication
- Learn consensus
- Learn event streaming
- Learn durable storage
- Learn high-performance networking

Core principles

- No giant files.
- Every module should have one responsibility.
- Favor composition over inheritance.
- Prefer interfaces/protocols where appropriate.
- Write production-quality code.
- Everything should be typed.
- Every feature must include tests.
- Every feature must include documentation.
- Never sacrifice architecture for speed.

Architecture

Broker
↓

Topic Manager
↓

Partition Manager
↓

Storage Engine
↓

Replication Layer
↓

Networking Layer

Frontend communicates only through REST and WebSocket APIs.

The broker must never expose internal implementation details.

Use Repository + Service architecture where appropriate.

Features should be implemented incrementally.

Each batch should leave the application in a working state.

Code quality takes priority over feature count.

Whenever implementing a feature:

1. Explain the architecture.
2. Explain why Kafka uses this design.
3. Implement production-style code.
4. Write tests.
5. Update documentation.

Never implement shortcuts that make later scaling impossible.
Push into this repository https://github.com/Rajarshi-Kar/Event-Horizon 
do not add yourself as contributor
create a learning prompt.md which'll tell another llm to teach me what is this project, what it's aim is and how things are working in detail
Generate a project report for this at the end too.