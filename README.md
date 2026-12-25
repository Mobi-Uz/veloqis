# Veloqis

> Zero-dependency runtime rate limiting, quota enforcement, and throttling policy simulation engine for Python 3.12.

Veloqis is a high-performance, deterministic developer utility library designed to model, test, and enforce traffic throttling policies such as Token Bucket, Leaky Bucket, Sliding Window Log, and Quota Management. It operates entirely using standard library primitives with deterministic time injection for robust testing.

## Features

- **Token Bucket**: Burst-tolerant token bucket algorithm with configurable capacity and refill rate.
- **Leaky Bucket**: Smooth traffic shaping and outflow smoothing.
- **Sliding Window Log**: Precise request tracking over sliding time windows.
- **Quota Manager**: Time-bounded cumulative quotas (hourly, daily, monthly).
- **Deterministic Simulation**: Supports mock time generators for flawless unit testing without real delays.

## Installation

Standard local install via setuptools:

```bash
pip install .
```

## Running Tests

```bash
python -m unittest discover -v
```
