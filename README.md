#  Hotel Automation System

**An autonomous hotel operations manager built with Python**

A Python-based automation system designed to manage daily hotel operations through an API. It monitors hotel events, manages room assignments, handles guest requests, coordinates housekeeping and maintenance, and responds to operational notices.

## Project Overview

The system is designed to automate routine hotel operations while respecting guest preferences, room availability, operational constraints, and time-sensitive requirements.

The application continuously monitors hotel activity and makes decisions based on the latest available hotel data.

## Core Features

### 1. Intelligent Room Allocation
- Assigns suitable rooms to arriving guests.
- Considers room capacity and guest requirements.
- Prioritizes accessibility requirements and special requests.
- Avoids unnecessary room changes.
- Handles booking updates, cancellations, and guest departures.

### 2. Guest Request Management
- Analyses incoming guest messages.
- Identifies common request categories.
- Generates context-aware responses.
- Escalates safety and refund-related requests.

### 3. Housekeeping Automation
- Tracks rooms requiring cleaning.
- Coordinates cleaning tasks.
- Respects room occupancy and cleaner availability.
- Monitors cleaning progress.

### 4. Maintenance Management
- Identifies reported room problems.
- Coordinates repair tasks.
- Tracks repair progress and availability.

### 5. Operational Notice Management
- Reads operational notices and restrictions.
- Identifies affected rooms and deadlines.
- Coordinates guest relocation where required.
- Applies relevant restrictions to subsequent room allocations.

## Technical Architecture

| Component | Responsibility |
|---|---|
| `main.py` | Application entry point and execution |
| `manager.py` | Main hotel operations orchestration |
| `api_client.py` | API communication and request handling |
| `rooms.py` | Room suitability and allocation logic |
| `messages.py` | Guest message analysis and response generation |
| `notice.py` | Operational notice processing |
| `config.py` | Application configuration |
| `tests/` | Automated test cases |

### Execution Workflow

```text
Hotel API
    |
    v
API Client
    |
    v
Hotel Manager
    |
    +---- Event Monitoring
    |
    +---- Room Allocation
    |
    +---- Guest Communication
    |
    +---- Housekeeping
    |
    +---- Maintenance
    |
    +---- Operational Notices
    |
    v
Updated Hotel Operations
```

## Technology Stack

- **Language:** Python
- **API Integration:** REST API
- **HTTP Communication:** Python standard library
- **Data Processing:** JSON
- **Testing:** Python unittest
- **Development Environment:** Visual Studio Code

## Getting Started

### Prerequisites

- Python 3.10 or later
- Git
- Visual Studio Code (recommended)

### Installation

Clone the repository:

```bash
git clone https://github.com/vivekyadav3-45/Hotel-Automation.git
cd Hotel-Automation
```

### Configure API Access

Set your API key through an environment variable in Windows PowerShell:

```powershell
$env:HOTEL_API_KEY = Read-Host "Enter API key"
```

Never hardcode API credentials in source code or commit them to GitHub.

### Run Automated Tests

```powershell
py -m unittest discover -s tests -v
```

### Run the Application

Start the hotel day through the assessment interface first.

Then run:

```powershell
py main.py
```

For an authorized live session:

```powershell
py main.py --live
```

**Important:** Live mode can make actual changes through the hotel API. Use it only when the hotel day is active and you intend to execute the automation.

## Engineering Considerations

The implementation focuses on:

- Event-driven operational updates.
- Constraint-based room allocation.
- Guest preference handling.
- Time-sensitive task coordination.
- API request handling and error management.
- Modular code organization.
- Automated testing.

## Future Improvements

- More comprehensive message classification.
- Improved room-allocation optimization.
- Enhanced operational monitoring and reporting.
- More extensive API integration tests.
- Structured application logging.
- Improved recovery from unexpected API responses.

## Project Purpose

This project demonstrates practical Python development, API integration, automation logic, problem-solving, and the design of an autonomous operational workflow.

---

**Developed by Vivek Yadav**

GitHub: https://github.com/vivekyadav3-45

*This repository is a project implementation and assessment submission. It is not an official Azzurro Hotels product.*
